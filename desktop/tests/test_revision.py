# SPDX-License-Identifier: GPL-3.0-or-later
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
import tarfile
import time
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'linux'))
from import_job import import_sample, recover_imports, acknowledge_import_reviews
from registry import Registry
spec = importlib.util.spec_from_file_location('server_revision', HERE/'linux/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class RevisionTests(unittest.TestCase):
    def test_cleanup_failure_warns_and_does_not_stop_other_recoveries(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'data/raw'
            for name in ['bad','good']:
                (raw/('.desktop-import-'+name)).mkdir(parents=True)
            original=__import__('shutil').rmtree
            def fail_one(path,*args,**kwargs):
                if Path(path).name=='.desktop-import-bad': raise PermissionError('artificial access denied')
                return original(path,*args,**kwargs)
            with patch('import_job.shutil.rmtree',fail_one):
                records=recover_imports(root)
            self.assertTrue(any(value.get('warning') for value in records))
            self.assertTrue((raw/'.desktop-import-bad').exists())
            self.assertFalse((raw/'.desktop-import-good').exists())
        with patch.object(server,'recover_imports',side_effect=PermissionError('access denied')):
            self.assertIn('warning',server.import_recovery_records('/unused')[0])

    def test_hidden_orphan_is_recovered_but_a_live_creator_is_preserved(self):
        from import_job import creation_lock
        import fcntl
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'data/raw';raw.mkdir(parents=True)
            hidden=raw/'.new-desktop-import-orphan';hidden.mkdir()
            with creation_lock(raw) as creator:
                fcntl.flock(creator,fcntl.LOCK_EX)
                self.assertEqual(recover_imports(root),[])
                self.assertTrue(hidden.exists())
            self.assertTrue(recover_imports(root))
            self.assertFalse(hidden.exists())

    def test_backup_keeps_previous_partial_and_cleans_only_its_failed_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'work';(root/'data').mkdir(parents=True)
            (root/'data/input').write_bytes(b'artificial')
            output=Path(directory)/'backup.tar';partial=Path(str(output)+'.partial')
            command=['bash',str(HERE/'linux/backup.sh'),'create',str(root),str(output),'data']
            partial.write_bytes(b'preserve old partial')
            first=subprocess.run(command,capture_output=True)
            self.assertNotEqual(first.returncode,0);self.assertEqual(partial.read_bytes(),b'preserve old partial')
            partial.unlink()
            fake=Path(directory)/'bin';fake.mkdir()
            (fake/'tar').write_text('#!/bin/sh\nprintf interrupted > "$3"\nexit 2\n')
            (fake/'tar').chmod(0o755)
            failed=subprocess.run(command,capture_output=True,env={**os.environ,'PATH':str(fake)+':'+os.environ['PATH']})
            self.assertNotEqual(failed.returncode,0);self.assertFalse(partial.exists())
            (root/'data/cycle').symlink_to(root/'data',target_is_directory=True)
            cycle=subprocess.run(command,capture_output=True)
            self.assertNotEqual(cycle.returncode,0);self.assertFalse(partial.exists())

    def test_private_session_pipe_leaves_eof_for_tools_and_still_detects_owner_eof(self):
        code = """
import importlib.util, os, subprocess, sys, threading
spec=importlib.util.spec_from_file_location('adapter',sys.argv[1]); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
descriptor=module.isolate_session_input()
assert not os.get_inheritable(descriptor)
child=subprocess.run([sys.executable,'-c','import sys; assert sys.stdin.read()==\"\"'],timeout=3)
assert child.returncode==0
eof=threading.Event(); thread=threading.Thread(target=module.watch_owner_pipe,args=(descriptor,eof)); thread.start()
print('TOOL_EOF',flush=True)
assert eof.wait(5); thread.join(); print('OWNER_EOF',flush=True)
"""
        with subprocess.Popen([sys.executable, '-c', code, str(HERE/'linux/server.py')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
            self.assertEqual(child.stdout.readline().strip(), 'TOOL_EOF')
            child.stdin.close()
            child.wait(timeout=8)
            self.assertEqual(child.returncode, 0, child.stderr.read())
            self.assertEqual(child.stdout.read().strip(), 'OWNER_EOF')

    def test_eof_with_recent_heartbeat_preserves_jobs_then_expires_without_a_heartbeat(self):
        class Stop:
            def __init__(self): self.calls = 0
            def wait(self, seconds):
                self.calls += 1
                return self.calls > 1
        class Backend:
            last_seen = 100
            owner_eof = threading.Event()
            def shutdown(self): pass
        backend = Backend()
        backend.owner_eof.set()
        with patch.object(server.time, 'monotonic', return_value=110), patch.object(server, 'stop_jobs') as cancel, patch.object(backend, 'shutdown') as shutdown:
            server.watch_session(backend, Stop())
            cancel.assert_not_called(); shutdown.assert_not_called()
        with patch.object(server.time, 'monotonic', return_value=131), patch.object(server, 'stop_jobs') as cancel, patch.object(backend, 'shutdown') as shutdown:
            server.watch_session(backend, Stop())
            cancel.assert_called_once(); shutdown.assert_called_once()

    def test_truncated_manifest_and_legacy_stage_are_preserved_and_acknowledged_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root/'data/raw'
            for name in ['corrupt', 'legacy']:
                stage = raw/('.desktop-import-'+name)
                stage.mkdir(parents=True)
                (stage/(name+'.fastq.gz')).write_bytes(b'preserve')
                os.link(stage/(name+'.fastq.gz'), raw/(name+'.fastq.gz'))
                if name == 'corrupt':
                    (stage/'.transaction.json').write_text(json.dumps({'sample_id': name, 'transaction_id': name}))
                    (raw/(name+'.desktop-import.json')).write_text('{')
            notices = recover_imports(root)
            self.assertEqual({notice['status'] for notice in notices}, {'manifest-needs-review','legacy-staging-needs-review'})
            self.assertEqual(len(acknowledge_import_reviews(root)['review_directories']), 2)
            self.assertEqual(recover_imports(root), [])
            self.assertEqual((raw/'corrupt.fastq.gz').read_bytes(), b'preserve')
            self.assertEqual((raw/'legacy.fastq.gz').read_bytes(), b'preserve')
            self.assertEqual(len(list((root/'data/import-review').iterdir())), 2)

    def test_ack_continues_after_one_failed_stage_and_reports_already_moved_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'data/raw'
            for name in ['good','bad','later']:
                stage=raw/('.desktop-import-'+name);stage.mkdir(parents=True)
                (stage/'artificial.fastq.gz').write_bytes(name.encode())
            hidden=raw/'.new-desktop-import-content';hidden.mkdir();(hidden/'unknown.txt').write_bytes(b'preserve unknown')
            original=Path.rename
            def fail_one(path,target):
                if path.name=='.desktop-import-bad': raise PermissionError('artificial denied')
                return original(path,target)
            with patch.object(Path,'rename',fail_one):
                report=acknowledge_import_reviews(root)
            self.assertEqual(len(report['review_directories']),3)
            self.assertEqual(len(report['warnings']),1)
            self.assertEqual((raw/'.desktop-import-bad/artificial.fastq.gz').read_bytes(),b'bad')
            self.assertFalse(hidden.exists())
            self.assertEqual(len(list((root/'data/import-review').glob('*/unknown.txt'))),1)

    def test_ack_keeps_move_receipt_if_directory_flush_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);stage=root/'data/raw/.desktop-import-legacy';stage.mkdir(parents=True)
            (stage/'artificial.fastq.gz').write_bytes(b'preserve')
            with patch('import_job.sync_directory',side_effect=OSError('artificial fsync failure')):
                report=acknowledge_import_reviews(root)
            self.assertEqual(len(report['review_directories']),1)
            self.assertEqual(len(report['warnings']),1)
            self.assertTrue(Path(report['review_directories'][0]).is_dir())

    def test_manifest_collision_fails_before_format_validation_or_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root/'data/raw'
            raw.mkdir(parents=True)
            (raw/'exists.desktop-import.json').write_text('{}')
            with patch('import_job.subprocess.run', side_effect=AssertionError('Must fail before validation')):
                with self.assertRaises(FileExistsError):
                    import_sample(root, 'exists', [root/'absent.fastq'])

    def test_stage_is_locked_before_becoming_visible_to_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'scripts/lib').mkdir(parents=True)
            (root/'scripts/lib/input_validation.py').symlink_to(HERE.parent/'scripts/lib/input_validation.py')
            source = root/'input.fastq'
            source.write_bytes(b'@artificial\nACGT\n+\nIIII\n')
            original = Path.rename
            def race(path, target):
                result = original(path, target)
                if path.name.startswith('.new-desktop-import-'):
                    self.assertEqual(recover_imports(root), [])
                    self.assertTrue(Path(target).is_dir())
                return result
            with patch.object(Path, 'rename', race):
                import_sample(root, 'race', [source])
            self.assertTrue((root/'data/raw/race.desktop-import.json').exists())

    def test_sync_failure_after_manifest_link_preserves_outputs_but_is_not_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'scripts/lib').mkdir(parents=True)
            (root/'scripts/lib/input_validation.py').symlink_to(HERE.parent/'scripts/lib/input_validation.py')
            source = root/'input.fastq'
            source.write_bytes(b'@artificial\nACGT\n+\nIIII\n')
            from import_job import sync_directory
            def fail_after_commit(path):
                if (root/'data/raw/sync.desktop-import.json').exists():
                    raise OSError('artificial fsync failure')
                sync_directory(path)
            with patch('import_job.sync_directory', fail_after_commit):
                with self.assertRaisesRegex(OSError, 'fsync failure'):
                    import_sample(root, 'sync', [source])
            self.assertTrue((root/'data/raw/sync.fastq.gz').exists())

    def test_backup_contains_symlink_target_bytes_and_rejects_broken_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)/'work'
            (root/'data/raw').mkdir(parents=True)
            source = Path(directory)/'external.fastq'
            source.write_bytes(b'artificial external file')
            (root/'data/raw/link.fastq').symlink_to(source)
            output = Path(directory)/'backup.tar'
            command = ['bash', str(HERE/'linux/backup.sh'), 'create', str(root), str(output), 'data']
            subprocess.run(command, check=True, capture_output=True)
            with tarfile.open(str(output)+'.partial') as archive:
                member = archive.getmember('data/raw/link.fastq')
                self.assertTrue(member.isfile())
                with archive.extractfile(member) as reader:
                    self.assertEqual(reader.read(), source.read_bytes())
            (root/'data/raw/broken.fastq').symlink_to(Path(directory)/'missing')
            failed = subprocess.run(command[:4]+[str(Path(directory)/'broken.tar'), 'data'], capture_output=True)
            self.assertNotEqual(failed.returncode, 0)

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

    def test_completed_archives_old_terminal_records_but_keeps_unacknowledged_interruptions(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Registry(directory)
            registry.records = {str(index): {'status':'done'} for index in range(105)}
            registry.records['pending-notice'] = {'status':'interrupted', 'acknowledged':False}
            registry.completed({})
            self.assertEqual(len(registry.records), 101)
            self.assertIn('pending-notice', registry.records)
            archived = (Path(directory)/'processes-archive.jsonl').read_text().splitlines()
            self.assertEqual(len(archived), 5)
            self.assertEqual(json.loads(archived[0])['id'], '0')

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
                def _grandchild_stopped():
                    try:
                        return stat.read_text().split(') ', 1)[1].startswith('Z')
                    except FileNotFoundError:
                        return True
                stop_deadline = time.monotonic() + 2
                while not _grandchild_stopped() and time.monotonic() < stop_deadline:
                    time.sleep(0.02)
                self.assertTrue(_grandchild_stopped())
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
