# SPDX-License-Identifier: GPL-3.0-or-later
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
from export_evidence import render_provenance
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

    def test_run_provenance_carries_database_hashes_and_parameter_origin_into_markdown(self):
        identity = {"build_identity": build_identity(ROOT)}
        search_profile = {
            "build_identity": identity["build_identity"],
            "database_identity": {
                "blast_db": "/work/blastdb/custom",
                "generation_id": "generation-1",
                "manifest_sha256": "a" * 64,
                "index_set_sha256": "b" * 64,
                "index_files": {"custom.00.nhr": {"size": 10, "sha256": "c" * 64}},
            },
            "database_identities": {
                "primary": {
                    "blast_db": "/work/blastdb/custom",
                    "generation_id": "generation-1",
                    "manifest_sha256": "a" * 64,
                    "index_set_sha256": "b" * 64,
                    "index_files": {"custom.00.nhr": {"size": 10, "sha256": "c" * 64}},
                },
                "composite": {
                    "blast_db": "/work/blastdb/panel",
                    "generation_id": "panel-generation",
                    "manifest_sha256": "e" * 64,
                    "index_set_sha256": "f" * 64,
                    "index_files": {"panel.00.nhr": {"size": 20, "sha256": "1" * 64}},
                },
            },
            "resolved_config_sha256": "2" * 64,
            "effective_parameters": {"threads": 4},
            "parameter_origins": {"database": "user_config", "threads": "default"},
        }
        metadata = write_provenance.run_identity_metadata(
            search_profile, {"blast_parameter_source": "external_input_unverified"}, identity,
        )
        report = render_provenance(metadata)
        self.assertIn(identity["build_identity"]["desktop"]["commit"], report)
        self.assertIn(identity["build_identity"]["engine"]["version"], report)
        self.assertIn("SHA-256 do conjunto de índices", report)
        self.assertIn("custom.00.nhr", report)
        self.assertIn("Banco competitivo", report)
        self.assertIn("panel.00.nhr", report)
        self.assertIn("2" * 64, report)
        self.assertIn("alterado pelo usuário (configuração)", report)
        self.assertIn("threads", report)


if __name__ == "__main__":
    unittest.main()
