# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-index prefix typed as a Windows path reaches validation and the run as /mnt/<drive>/..."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from dashboard import config, handler, jobs

COMPONENTS = ("1", "2", "3", "4", "rev.1", "rev.2")


class HostIndexWindowsPathTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # A temporary folder stands in for /mnt, so D:\ maps to <tmp>/d.
        self.mount = Path(tmp.name)
        self.wsl_prefix = self.mount / "d" / "indices" / "galinha"
        self.wsl_prefix.parent.mkdir(parents=True)
        for part in COMPONENTS:
            Path(f"{self.wsl_prefix}.{part}.bt2").write_bytes(b"component")
        self.windows_prefix = r"D:\indices\galinha"
        self.inspected = []
        for name, value in (("WSL_MOUNT_ROOT", str(self.mount)), ("run", self.inspect)):
            patcher = patch.object(config, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def inspect(self, command, **_):
        self.inspected.append(command[-1])
        return subprocess.CompletedProcess(command, 0, "", "")

    def test_conversion_matches_the_competitive_panel_and_fastq_rules(self):
        with patch.object(config, "WSL_MOUNT_ROOT", "/mnt"):
            self.assertEqual(config.windows_to_wsl_path(r"D:\indices\galinha"), "/mnt/d/indices/galinha")
            self.assertEqual(config.windows_to_wsl_path("d:/indices/galinha"), "/mnt/d/indices/galinha")
            self.assertEqual(config.host_index_prefix(' "C:\\Dados\\idx" '), "/mnt/c/Dados/idx")
            for unchanged in ("/mnt/d/indices/galinha", "ref/host/x", r"\\servidor\share\x", "D:idx"):
                self.assertEqual(config.windows_to_wsl_path(unchanged), unchanged)

    def test_windows_and_mnt_paths_validate_the_same_index(self):
        from_windows = config.validate_host_index(self.windows_prefix)
        from_mnt = config.validate_host_index(str(self.wsl_prefix))
        self.assertTrue(from_windows["valid"], from_windows)
        self.assertEqual(from_windows, from_mnt)
        self.assertEqual(self.inspected, [str(self.wsl_prefix)] * 2)

    def test_incomplete_windows_index_reports_both_forms(self):
        result = config.validate_host_index(r"D:\indices\ausente")
        self.assertFalse(result["valid"])
        self.assertIn(f"{self.mount}/d/indices/ausente (convertido de D:\\indices\\ausente)", result["reason"])

    def test_http_validation_endpoint_accepts_windows_path(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler.DashboardHandler)
        server.dashboard_token = "c" * 64
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/api/host-index/validate"
        answers = []
        for prefix in (self.windows_prefix, str(self.wsl_prefix)):
            request = urllib.request.Request(
                url, data=json.dumps({"prefix": prefix}).encode(),
                headers={"Content-Type": "application/json", "Cookie": f"genein_session={server.dashboard_token}"},
            )
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    answers.append((response.status, json.load(response)))
            except urllib.error.HTTPError as error:
                self.fail(error.read().decode())
        self.assertEqual(answers[0], answers[1])
        self.assertEqual(answers[0][0], 200)
        self.assertTrue(answers[0][1]["valid"])

    def test_run_receives_the_wsl_prefix(self):
        env = config.host_env_from_params({"host_reference": self.windows_prefix})
        self.assertEqual(env["HOST_REF"], str(self.wsl_prefix))
        self.assertEqual(env["GENEIN_HOST_REF"], str(self.wsl_prefix))
        for mode, extra in (("custom", {"host_name": "Gallus gallus"}), ("sus_scrofa", {})):
            with self.subTest(mode=mode):
                _, environment = jobs.build_command("pipeline", {
                    "sample": "safe", "assembler": "spades", "db": "fixture-bank",
                    "host_filter_mode": mode, "host_index_prefix": self.windows_prefix, **extra,
                })
                self.assertEqual(environment["HOST_INDEX_PREFIX"], str(self.wsl_prefix))
                self.assertTrue(config.validate_host_index(environment["HOST_INDEX_PREFIX"])["valid"])


if __name__ == "__main__":
    unittest.main()
