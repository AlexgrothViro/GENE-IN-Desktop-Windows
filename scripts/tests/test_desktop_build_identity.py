"""The installed source identifies both the desktop candidate and engine snapshot."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))

from genein.identity import build_identity, desktop_build_identity, source_commit
import write_provenance
from write_execution_receipt import build_receipt


DESKTOP_COMMIT = "0123456789abcdef0123456789abcdef01234567"
UPSTREAM_COMMIT = "abcdef0123456789abcdef0123456789abcdef01"


class DesktopBuildIdentityTests(unittest.TestCase):
    def test_packaged_tree_separates_exact_snapshot_from_upstream_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SOURCE_COMMIT").write_text(DESKTOP_COMMIT + "\n", encoding="utf-8")
            (root / "DESKTOP_BUILD.json").write_text(json.dumps({
                "desktop_commit": DESKTOP_COMMIT,
                "desktop_version": "0.1.7",
                "upstream_commit": UPSTREAM_COMMIT,
            }), encoding="utf-8")
            (root / "pyproject.toml").write_text(
                '[project]\nname="genein"\nversion="2.0.2"\n', encoding="utf-8",
            )

            self.assertEqual(source_commit(root), DESKTOP_COMMIT)
            self.assertEqual(build_identity(root), {
                "desktop": {"version": "0.1.7", "commit": DESKTOP_COMMIT},
                "engine": {
                    "version": "2.0.2",
                    "commit": DESKTOP_COMMIT,
                    "upstream_base_commit": UPSTREAM_COMMIT,
                },
            })

    def test_checkout_uses_current_desktop_commit_and_package_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / "desktop").mkdir()
            (root / "desktop" / "package.json").write_text(
                json.dumps({"version": "0.1.7"}), encoding="utf-8",
            )
            (root / "desktop" / "BASE.json").write_text(
                json.dumps({"commit": UPSTREAM_COMMIT}), encoding="utf-8",
            )
            completed = subprocess.CompletedProcess(
                ["git"], 0, DESKTOP_COMMIT + "\n", "",
            )
            with patch("genein.identity.subprocess.run", return_value=completed):
                self.assertEqual(desktop_build_identity(root), {
                    "version": "0.1.7",
                    "commit": DESKTOP_COMMIT,
                    "upstream_base_commit": UPSTREAM_COMMIT,
                })

    def test_missing_or_malformed_desktop_build_is_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "DESKTOP_BUILD.json").write_text(
                '{"desktop_version": 7, "desktop_commit": "bad"}', encoding="utf-8",
            )
            self.assertEqual(desktop_build_identity(root), {
                "version": "unavailable",
                "commit": "unavailable",
                "upstream_base_commit": "unavailable",
            })

    def test_public_provenance_and_execution_receipts_include_build_identity(self):
        expected = build_identity(ROOT)
        provenance = write_provenance.distribution_identity(ROOT)
        receipt = build_receipt(
            sample="identity-check", status="completed", exit_code=0,
            technical_state="COMPLETED",
        )
        self.assertEqual(provenance["build_identity"], expected)
        self.assertEqual(receipt["build_identity"], expected)
        self.assertEqual(provenance["source_commit"], expected["engine"]["commit"])
        self.assertEqual(receipt["software_version"], expected["engine"]["version"])


if __name__ == "__main__":
    unittest.main()
