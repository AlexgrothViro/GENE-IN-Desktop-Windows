# SPDX-License-Identifier: GPL-3.0-or-later
"""Painel reaberto com --ready-file que já existe (achado C12, 10/12/2026).

Antes: anunciava "Painel ativo" com a URL e só então morria com FileExistsError
(traceback). Agora recusa antes de anunciar, com mensagem em português.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ReadyFileExistsTests(unittest.TestCase):
    def test_existing_ready_file_is_refused_before_announcing(self):
        with tempfile.TemporaryDirectory() as tmp:
            ready = Path(tmp) / "pronto.txt"
            ready.write_text("antigo\n", encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=f"{ROOT}{os.pathsep}{ROOT / 'src'}")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/ux_dashboard.py"), "--port", "8765", "--ready-file", str(ready)],
                capture_output=True, text=True, timeout=60, env=env, cwd=ROOT, stdin=subprocess.DEVNULL,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Painel ativo", result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn(str(ready), result.stderr)
            self.assertEqual(ready.read_text(encoding="utf-8"), "antigo\n")


if __name__ == "__main__":
    unittest.main()
