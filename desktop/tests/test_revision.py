import gzip
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import signal
import sys
import tempfile
import time
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'linux'))
from import_job import import_sample, recover_imports
from registry import Registry
spec = importlib.util.spec_from_file_location('server_revision', HERE/'linux/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class RevisionTests(unittest.TestCase):
    def test_recovery_notice_is_acknowledged_and_unchanged_records_are_not_rewritten(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Registry(directory)
            registry.records['old'] = {'token': 'nonexistent-test-token', 'status': 'running'}
            registry.save()
            self.assertEqual(len(registry.reconcile()), 1)
            registry.acknowledge()
            self.assertEqual(registry.reconcile(), [])
            stamp = registry.file.stat().st_mtime_ns
            registry.completed({})
            self.assertEqual(stamp, registry.file.stat().st_mtime_ns)

    def test_partial_pair_is_recovered_without_touching_other_samples(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root/'data/raw'
            stage = raw/'.desktop-import-test'
            stage.mkdir(parents=True)
            (stage/'.transaction.json').write_text(json.dumps({'sample_id': 'partial', 'transaction_id': 'test'}))
            (stage/'partial_R1.fastq.gz').write_bytes(b'partial')
            os.link(stage/'partial_R1.fastq.gz', raw/'partial_R1.fastq.gz')
            (raw/'other_R1.fastq.gz').write_bytes(b'preserve')
            recovered = recover_imports(root)
            self.assertTrue(recovered)
            self.assertFalse((raw/'partial_R1.fastq.gz').exists())
            self.assertEqual((raw/'other_R1.fastq.gz').read_bytes(), b'preserve')
            self.assertFalse(stage.exists())

    def test_committed_import_is_preserved_during_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root/'data/raw'
            stage = raw/'.desktop-import-test'
            stage.mkdir(parents=True)
            record = {'sample_id': 'done', 'transaction_id': 'test'}
            (stage/'.transaction.json').write_text(json.dumps(record))
            (stage/'done.fastq.gz').write_bytes(b'complete')
            os.link(stage/'done.fastq.gz', raw/'done.fastq.gz')
            (raw/'done.desktop-import.json').write_text(json.dumps(record))
            recover_imports(root)
            self.assertEqual((raw/'done.fastq.gz').read_bytes(), b'complete')
            self.assertFalse(stage.exists())

    def test_stdin_liveness_does_not_require_powershell(self):
        class Backend:
            owner_eof = threading.Event()
        with patch.object(server.subprocess, 'run', side_effect=AssertionError('PowerShell must not be queried')):
            backend = Backend()
            self.assertTrue(server.owner_alive(backend))
            backend.owner_eof.set()
            self.assertFalse(server.owner_alive(backend))

    def test_sigkill_import_staging_is_reaped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'scripts/lib').mkdir(parents=True)
            (root/'scripts/lib/input_validation.py').symlink_to(HERE.parent/'scripts/lib/input_validation.py')
            source = root/'large.fastq'
            record = b'@artificial\n'+b'A'*1000+b'\n+\n'+b'I'*1000+b'\n'
            with source.open('wb') as writer:
                for _ in range(32000):
                    writer.write(record)
            with subprocess.Popen([sys.executable, str(HERE/'linux/import_job.py'), str(root), 'killed', str(source)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
                while True:
                    line = child.stdout.readline()
                    if line.startswith('R1:'):
                        child.kill()
                        break
                    if not line:
                        self.fail('Worker ended before copy progress')
                child.communicate(timeout=10)
            self.assertTrue(recover_imports(root))
            self.assertFalse(list((root/'data/raw').glob('.desktop-import-*')))
            self.assertFalse((root/'data/raw/killed.fastq.gz').exists())

    def test_non_ascii_secret_is_rejected(self):
        self.assertFalse(server.authorized({'X-GeneIn-Session': 'é'*64}, 'a'*64, 'http://127.0.0.1:1'))

    def test_persistent_results_alias_and_symlink_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            root, work = Path(directory)/'app', Path(directory)/'work'
            (root/'results/run').mkdir(parents=True)
            (work/'results/run').mkdir(parents=True)
            self.assertEqual(server.results_directory(work/'results/run', root, work), root/'results/run')
            outside = Path(directory)/'outside'
            outside.mkdir()
            (work/'results/escape').symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                server.results_directory(work/'results/escape', root, work)

    def test_import_is_verified_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Reuse the original format validator; there is no biological search.
            (root/'scripts/lib').mkdir(parents=True)
            (root/'scripts/lib/input_validation.py').symlink_to(HERE.parent/'scripts/lib/input_validation.py')
            read = root/'input.fastq'
            read.write_bytes(b'@artificial\nACGTACGTACGT\n+\nIIIIIIIIIIII\n')
            import_sample(root, 'sample', [read])
            target = root/'data/raw/sample.fastq.gz'
            original = target.read_bytes()
            self.assertEqual(gzip.decompress(original), read.read_bytes())
            with self.assertRaises(FileExistsError):
                import_sample(root, 'sample', [read])
            self.assertEqual(target.read_bytes(), original)
            self.assertFalse(list((root/'data/raw').glob('.desktop-import-*')))
            manifest = json.loads((root/'data/raw/sample.desktop-import.json').read_text())
            self.assertEqual(manifest['files'][0]['output_sha256'], hashlib.sha256(original).hexdigest())

    def test_paired_import_rejects_same_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root/'x.fq'
            source.write_text('artificial')
            with self.assertRaises(ValueError):
                import_sample(root, 'sample', [source, source])
            self.assertFalse(list((root/'data/raw').glob('*.gz')))

    def test_recovery_targets_only_the_registered_process_group(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Registry(directory)
            token = 'test-owned-'+str(os.getpid())
            own = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], env={**os.environ, 'GENEIN_DESKTOP_JOB_ID': token}, start_new_session=True)
            unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], start_new_session=True)
            try:
                registry.records['test'] = {'token': token, 'status': 'running', 'pid': own.pid}
                registry.save()
                recovered = Registry(directory).reconcile()
                own.wait(timeout=5)
                self.assertEqual(recovered[0]['status'], 'interrupted')
                self.assertIsNone(unrelated.poll())
            finally:
                if own.poll() is None:
                    own.kill()
                unrelated.terminate()
                unrelated.wait()

    def test_recovery_terminates_grandchildren_and_preserves_an_unrelated_group(self):
        with tempfile.TemporaryDirectory() as directory:
            pid_file = Path(directory)/'grandchild.pid'
            token = 'owned-grandchild-test-'+str(os.getpid())
            code = "import subprocess,sys,time; from pathlib import Path; child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); Path(sys.argv[1]).write_text(str(child.pid)); time.sleep(60)"
            parent = subprocess.Popen([sys.executable, '-c', code, str(pid_file)], env={**os.environ, 'GENEIN_DESKTOP_JOB_ID': token}, start_new_session=True)
            other = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], start_new_session=True)
            try:
                deadline = time.monotonic()+5
                while not pid_file.exists() and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertTrue(pid_file.exists())
                grandchild = int(pid_file.read_text())
                registry = Registry(Path(directory)/'registry')
                registry.records['parent'] = {'token': token, 'status': 'running', 'pid': parent.pid}
                registry.save()
                registry.reconcile()
                parent.wait(timeout=5)
                stat = Path(f'/proc/{grandchild}/stat')
                self.assertTrue(not stat.exists() or stat.read_text().split(') ', 1)[1].startswith('Z'))
                self.assertIsNone(other.poll())
            finally:
                if parent.poll() is None:
                    os.killpg(parent.pid, signal.SIGKILL)
                    parent.wait()
                other.terminate()
                other.wait()

    def test_network_gap_does_not_cancel_a_living_owner(self):
        class Stop:
            def __init__(self): self.calls = 0
            def wait(self, seconds):
                self.calls += 1
                return self.calls > 1
        class Backend: last_seen = 0
        with patch.object(server, 'owner_alive', return_value=True), patch.object(server, 'stop_jobs') as cancel:
            server.watch_session(Backend(), Stop())
            cancel.assert_not_called()

if __name__ == '__main__':
    unittest.main()
