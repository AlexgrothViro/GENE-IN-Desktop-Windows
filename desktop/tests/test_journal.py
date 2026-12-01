# SPDX-License-Identifier: GPL-3.0-or-later
"""The job journal must outlive write failures and report them once."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'linux'))
spec = importlib.util.spec_from_file_location('server_journal', HERE/'linux/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class JournalTests(unittest.TestCase):
    def run_journal(self, directory, rounds, failing_rounds=()):
        """Run a fixed number of rounds; selected rounds fail to write."""
        stop, reports, state = threading.Event(), [], {'round': 0}
        original = server.journal_once

        def once(target):
            state['round'] += 1
            current = state['round']
            if current >= rounds:
                stop.set()
            if current in failing_rounds:
                raise OSError(28, 'No space left on device')
            return original(target)

        with patch.object(server, 'journal_once', once), patch.object(server, 'REGISTRY', None):
            server.journal(stop, Path(directory), interval=0, report=reports.append)
        return reports, state['round']

    def test_write_failure_is_reported_once_and_the_journal_recovers(self):
        with tempfile.TemporaryDirectory() as directory:
            reports, rounds = self.run_journal(directory, rounds=6, failing_rounds={2, 3, 4})
            self.assertEqual(rounds, 6)
            self.assertEqual(len(reports), 2, reports)
            self.assertIn('gravação falhou', reports[0])
            self.assertIn('No space left', reports[0])
            self.assertIn('restabelecida', reports[1])
            self.assertTrue((Path(directory)/'jobs.json').is_file())

    def test_two_separate_failure_periods_are_each_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            reports, _ = self.run_journal(directory, rounds=6, failing_rounds={1, 4})
            self.assertEqual([('falhou' in text) for text in reports], [True, False, True, False])

    def test_unreadable_or_malformed_previous_journal_is_set_aside_not_fatal(self):
        for content in ('{broken', '[1, 2]', '{"job": "not an object"}'):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as directory:
                (Path(directory)/'jobs.json').write_text(content)
                reports, rounds = self.run_journal(directory, rounds=1)
                self.assertEqual((reports, rounds), ([], 1))
                self.assertEqual(len(list(Path(directory).glob('jobs-corrupt-*.json'))), 1)
                self.assertEqual(json.loads((Path(directory)/'jobs.json').read_text()), {})

    def test_previous_active_jobs_are_kept_as_interrupted_records(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory)/'jobs.json').write_text(json.dumps({'a': {'status': 'running'}, 'b': {'status': 'done'}}))
            self.run_journal(directory, rounds=1)
            records = list(Path(directory).glob('interrupted-*.json'))
            self.assertEqual(len(records), 1)
            self.assertEqual(json.loads(records[0].read_text()), {'a': {'status': 'interrupted'}, 'b': {'status': 'done'}})

    def test_failure_to_preserve_the_previous_journal_does_not_end_the_thread(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory)/'jobs.json').write_text(json.dumps({'a': {'status': 'running'}}))
            with patch.object(server, 'journal_previous', side_effect=PermissionError(13, 'denied')):
                reports, rounds = self.run_journal(directory, rounds=2)
            self.assertEqual(rounds, 2)
            self.assertEqual(len(reports), 1)
            self.assertIn('registro anterior', reports[0])


if __name__ == '__main__':
    unittest.main()
