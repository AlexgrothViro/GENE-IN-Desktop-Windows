import gzip
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'linux'))
from import_job import import_sample
from registry import Registry
spec = importlib.util.spec_from_file_location('server_revision', HERE/'linux/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class RevisionTests(unittest.TestCase):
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
