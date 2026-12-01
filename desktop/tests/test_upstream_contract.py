# SPDX-License-Identifier: GPL-3.0-or-later
"""The desktop adapter replaces panel internals at run time; this pins what it relies on.

A failure here means the panel changed and desktop/linux/server.py must be reviewed.
"""
import inspect
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
sys.path.insert(0, str(ROOT/'scripts/lib'))
sys.path.insert(0, str(ROOT/'src'))
from dashboard import config, handler, jobs, server  # noqa: E402


class UpstreamContractTests(unittest.TestCase):
    def test_only_get_and_post_exist_so_the_session_guard_covers_every_request(self):
        methods = sorted(name for name in dir(handler.DashboardHandler) if name.startswith('do_'))
        self.assertEqual(methods, ['do_GET', 'do_POST'])

    def test_patched_functions_are_reached_through_their_module_globals(self):
        # server.py assigns handler.serve_file and jobs.launch_claimed_job; a direct
        # import of either name inside the panel would silently bypass the replacement.
        handler_source = inspect.getsource(handler)
        self.assertIn('return serve_file(', handler_source)
        self.assertNotIn('import serve_file', handler_source)
        self.assertIs(handler.serve_file.__module__, handler.__name__)
        self.assertIn('launch_claimed_job(job_id, cmd, env)', inspect.getsource(jobs))
        self.assertNotIn('launch_claimed_job', handler_source)

    def test_signatures_used_by_the_adapter(self):
        def parameters(function):
            return list(inspect.signature(function).parameters)
        self.assertEqual(parameters(handler.serve_file), ['handler', 'filepath', 'content_type', 'download'])
        self.assertEqual(parameters(handler.json_response), ['handler', 'status', 'payload'])
        self.assertEqual(parameters(jobs.launch_claimed_job), ['job_id', 'command', 'env'])
        self.assertEqual(parameters(handler.DashboardHandler.start_job), ['self', 'action', 'params'])
        self.assertEqual(parameters(jobs.force_evidence_state_terminal)[:4], ['run_id', 'status', 'message', 'failure_type'])
        self.assertEqual(parameters(jobs.terminate_process_group)[0], 'process')

    def test_names_imported_by_the_adapter_exist(self):
        for module, names in ((handler, ('DashboardHandler', 'json_response', 'ensure_dashboard_logging')),
                              (server, ('_ensure_config_env', '_windows_listener_ports')),
                              (jobs, ('jobs', 'jobs_lock', 'ACTIVE_JOB_STATES', 'request_job_cancellation')),
                              (config, ('get_preflight_status',))):
            for name in names:
                self.assertTrue(hasattr(module, name), f'{module.__name__}.{name}')
        self.assertTrue({'queued', 'starting', 'running', 'cancelling'} <= set(jobs.ACTIVE_JOB_STATES))


if __name__ == '__main__':
    unittest.main()
