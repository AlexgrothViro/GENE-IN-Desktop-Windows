# SPDX-License-Identifier: GPL-3.0-or-later
"""Builder selection and isolated optional environment; no sequence analysis."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.dashboard.jobs import assembly_command_args
from scripts.dashboard.config import validate_config_updates

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("builder_selection_adapter", ROOT / "scripts/pipeline/assemblers/builder_adapter.py")
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


class BuilderSelectionTests(unittest.TestCase):
    def test_dashboard_uses_default_profile_and_explicit_builder(self):
        args = assembly_command_args({"assembler": "builder"})
        self.assertIn("builder", args)
        self.assertIn("default", args)
        validate_config_updates({"ASSEMBLER": "builder"})

    def test_consensus_rejects_override(self):
        with self.assertRaises(ValueError):
            assembly_command_args({"assembler": "builder", "analysis_profile": "assembly-consensus"})

    def test_isolated_environment_and_explicit_override(self):
        with TemporaryDirectory() as tmp:
            binary = Path(tmp) / "builder-env/bin/genein-builder"
            binary.parent.mkdir(parents=True)
            binary.write_text("#!/bin/sh\nexit 0\n")
            binary.chmod(0o755)
            with patch.dict(os.environ, {"GENEIN_BUNDLE_DIR": tmp, "GENEIN_BUILDER_BIN": ""}):
                self.assertEqual(adapter.locate_builder(), [str(binary)])
            other = Path(tmp) / "explicit"
            other.write_text("#!/bin/sh\nexit 0\n")
            other.chmod(0o755)
            with patch.dict(os.environ, {"GENEIN_BUNDLE_DIR": tmp, "GENEIN_BUILDER_BIN": str(other)}):
                self.assertEqual(adapter.locate_builder(), [str(other)])

    def test_check_rejects_old_version_without_execution(self):
        with patch.object(adapter, "locate_builder", return_value=["mock"]), \
             patch.object(adapter, "query_builder_version", return_value="0.2.1"), \
             contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(adapter.main(["check"]), 2)
        self.assertIn("0.4.0", error.getvalue())


if __name__ == "__main__":
    unittest.main()


class BuilderEnvironmentTests(unittest.TestCase):
    """The isolated Builder environment carries its own minimap2 and megahit."""

    def test_path_leads_with_the_isolated_bin_when_the_tools_live_there(self):
        with TemporaryDirectory() as tmp:
            isolated = Path(tmp) / "builder-env" / "bin"
            isolated.mkdir(parents=True)
            for name in ("genein-builder", "minimap2", "megahit"):
                (isolated / name).write_text("#!/bin/sh\n")
            environment = adapter.builder_environment([str(isolated / "genein-builder")])
            self.assertEqual(environment["PATH"].split(os.pathsep)[0], str(isolated))

    def test_path_is_untouched_for_a_builder_without_neighbouring_tools(self):
        with TemporaryDirectory() as tmp:
            elsewhere = Path(tmp) / "bin"
            elsewhere.mkdir(parents=True)
            (elsewhere / "genein-builder").write_text("#!/bin/sh\n")
            environment = adapter.builder_environment([str(elsewhere / "genein-builder")])
            self.assertEqual(environment["PATH"], os.environ.get("PATH", ""))


class PackagedCommitTests(unittest.TestCase):
    """A Builder installed from the package is not a git clone; the package records its commit."""

    def test_packaged_commit_matches_the_pin_of_the_adapter(self):
        self.assertEqual(adapter.packaged_commit(), adapter.PINNED_BUILDER_COMMIT)

    def test_sem_git_is_reported_as_the_packaged_commit_without_a_warning(self):
        reported = adapter.manifest_commit({"commit": "sem git"})
        self.assertEqual(reported, adapter.PINNED_BUILDER_COMMIT + "+empacotado")
        with contextlib.redirect_stderr(io.StringIO()) as captured:
            adapter._warn_commit(reported)
        self.assertEqual(captured.getvalue(), "")

    def test_a_different_commit_still_warns(self):
        with contextlib.redirect_stderr(io.StringIO()) as captured:
            adapter._warn_commit("b" * 40)
        self.assertIn("difere do fixado", captured.getvalue())

    def test_without_the_record_the_absence_of_git_stays_visible(self):
        with patch.object(adapter, "packaged_commit", return_value=""):
            self.assertEqual(adapter.manifest_commit({"commit": "sem git"}), "sem_git")


class SingleEndRefusalTests(unittest.TestCase):
    """1.0.0 assembles paired reads only; a single-end sample must not crash the arm."""

    def _fake_builder(self, directory: Path) -> Path:
        executable = directory / "genein-builder"
        executable.write_text('#!/bin/sh\nprintf "genein-builder 1.0.0\\n"\n')
        executable.chmod(0o755)
        return executable

    def test_single_end_is_an_explicit_error_with_a_provenance_record(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            executable = self._fake_builder(root)
            outdir = root / "out"
            with patch.dict(os.environ, {"GENEIN_BUILDER_BIN": str(executable)}), \
                 contextlib.redirect_stderr(io.StringIO()) as captured:
                code = adapter.run_builder(outdir=outdir, read1=root / "R1.fastq.gz", read2=None)
            self.assertEqual(code, 2)
            self.assertIn("exige leituras pareadas", captured.getvalue())
            self.assertIn("nenhum outro montador", captured.getvalue())
            provenance = (outdir / "builder_provenance.env").read_text(encoding="utf-8")
            self.assertIn('BUILDER_STATUS="FAILED"', provenance)
            self.assertIn('BUILDER_VERSION="1.0.0"', provenance)
            self.assertFalse((outdir / "contigs.fasta").exists())
