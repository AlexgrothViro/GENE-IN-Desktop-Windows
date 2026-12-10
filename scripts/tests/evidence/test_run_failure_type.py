# SPDX-License-Identifier: GPL-3.0-or-later
"""Achado #22 (parecer de 10/12/2026): banco composto sem --subject-labels é entrada inválida.

O run.sh real recusava a execução, mas o estado gravava failure_type UNKNOWN
e failed_command "false" (o comando interno do bloco), em vez de
INPUT_INVALID e a causa. O Desktop b4baf1c já grava as duas coisas.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


@unittest.skipUnless(all(shutil.which(tool) for tool in ("blastn", "makeblastdb", "blastdbcmd")), "BLAST+ ausente")
class CompositeWithoutLabelsTests(unittest.TestCase):
    def test_failure_is_recorded_as_invalid_input_with_its_cause(self):
        tmp = Path(tempfile.mkdtemp(prefix="genein_failure_type_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        sequence = "ACGTCAGTGCATGACCTGACTAGCATCGTACGATGCTAGCTGACGTACGTCAGTGCATG"
        (tmp / "query.fa").write_text(f">q1\n{sequence}\n", encoding="utf-8")
        (tmp / "panel.fa").write_text(f">target_ref\n{sequence}TGCATCGATCGT\n", encoding="utf-8")
        subprocess.run(["makeblastdb", "-in", str(tmp / "panel.fa"), "-dbtype", "nucl", "-parse_seqids",
                        "-out", str(tmp / "panel")], check=True, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "scripts/tests/write_blast_fixture_manifest.py"), str(tmp / "panel")],
                       check=True, capture_output=True)
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/evidence/run.sh"), "--sample", "semrotulos", "--queries", str(tmp / "query.fa"),
             "--profiles", str(ROOT / "config/evidence_profiles.json"), "--evidence-root", str(tmp / "evidence"),
             "--run-id", "failure-type-0001", "--composite-db", str(tmp / "panel"), "--threads", "1"],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("composite DB requires --subject-labels", result.stderr)
        state = json.loads((tmp / "evidence/state/failure-type-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state.get("failure_type"), "INPUT_INVALID", state)
        self.assertIn("subject-labels", state.get("failed_command", ""), state)


if __name__ == "__main__":
    unittest.main()
