# SPDX-License-Identifier: GPL-3.0-or-later
"""Portable contract tests. No WSL, apt, compiler or scientific tool is started."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('desktop_preflight', ROOT/'desktop/linux/preflight.py')
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source, self.bundle = self.root/'source', self.root/'bundle'
        self.binary = self.bundle/'env/bin'
        self.binary.mkdir(parents=True)
        for name in set(preflight.SYSTEM_TOOLS + preflight.PREFIX_TOOLS + ('iqtree2',)):
            tool = self.binary/name
            tool.write_text('fixture only; never executed')
            tool.chmod(0o755)
        for relative in ('scripts/ops/check_env.sh', 'scripts/pipeline/run.sh', 'desktop/linux/server.py'):
            target = self.source/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('fixture only')

    def run_check(self, missing=(), failure=None):
        def which(name, path):
            return None if name in missing else str(self.binary/name)
        with patch.object(preflight.shutil, 'which', side_effect=which), patch.object(
                preflight.subprocess, 'run', side_effect=failure,
                return_value=subprocess.CompletedProcess([], 0, 'fixture version', '')) as execute:
            result = preflight.check(self.source, self.bundle)
        return result, execute

    def test_success_has_explicit_scope_and_runs_version_checks(self):
        result, execute = self.run_check()
        self.assertTrue(result['ready'])
        self.assertEqual(result['scope'], 'desktop-dependencies')
        self.assertEqual(execute.call_count, 2)
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_missing_gcc_git_cannot_be_ready(self):
        result, execute = self.run_check(('gcc', 'git'))
        self.assertFalse(result['ready'])
        self.assertTrue(any('gcc' in error for error in result['errors']))
        self.assertTrue(any('git' in error for error in result['errors']))
        execute.assert_not_called()

    def test_broken_binary_and_timeout_cannot_be_ready(self):
        for error in (OSError('broken'), subprocess.CalledProcessError(1, ['gcc']),
                      subprocess.TimeoutExpired(['git'], 10)):
            with self.subTest(error=error):
                result, _ = self.run_check(failure=error)
                self.assertFalse(result['ready'])

    def test_prefix_tools_must_exist_in_selected_prefix(self):
        (self.binary/'blastn').unlink()
        result, _ = self.run_check()
        self.assertFalse(result['ready'])
        self.assertTrue(any('blastn' in error for error in result['errors']))

    def test_source_files_are_required(self):
        (self.source/'scripts/pipeline/run.sh').unlink()
        result, _ = self.run_check()
        self.assertFalse(result['ready'])

    def test_mandatory_system_contract_matches_upstream(self):
        script = (ROOT/'scripts/ops/check_env.sh').read_text(encoding='utf8')
        tools = re.search(r'^SYSTEM_UTILS=\(([^)]+)\)', script, re.M).group(1).split()
        self.assertEqual(set(tools), set(preflight.SYSTEM_TOOLS))
        prepare = (ROOT/'desktop/linux/prepare.sh').read_text(encoding='utf8')
        install = re.search(r'apt-get install -y ([^\n]+)', prepare).group(1).split()
        self.assertIn('gcc', install)
        self.assertIn('git', install)

    def test_dashboard_cannot_promote_upstream_ok_when_desktop_dependencies_fail(self):
        report, _ = self.run_check(('gcc', 'git'))
        result = preflight.dashboard_status({'ok': True, 'tools': [], 'required_missing': []}, report)
        self.assertFalse(result['ok'])
        self.assertIn('gcc', result['required_missing'])
        self.assertIn('git', result['required_missing'])
        self.assertIn('Prepare/Repare', result['summary'])

    def test_desktop_check_does_not_hide_upstream_failure(self):
        report, _ = self.run_check()
        result = preflight.dashboard_status({'ok': False, 'summary': 'upstream missing',
                                            'tools': [], 'required_missing': ['other']}, report)
        self.assertFalse(result['ok'])
        self.assertIn('other', result['required_missing'])
        self.assertEqual(result['summary'], 'upstream missing')


if __name__ == '__main__':
    unittest.main()
