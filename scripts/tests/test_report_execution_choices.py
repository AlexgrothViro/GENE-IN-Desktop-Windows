# SPDX-License-Identifier: GPL-3.0-or-later
"""The report shows the recorded assembler and decoy setting with the comparison's wording."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

from scripts.evidence.export_evidence import execution_choices, render  # noqa: E402

FIXTURE = ROOT / "scripts" / "tests" / "fixtures" / "legacy_0694ec6_e4canonR_sample_evidence.json"


def with_provenance(pipeline=None, evidence=None):
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    parameters = {}
    if pipeline is not None:
        parameters["pipeline"] = pipeline
    if evidence is not None:
        parameters["evidence"] = evidence
    data["provenance"] = {"effective_parameters": parameters}
    return data


def rows(data):
    return [line for line in render(copy.deepcopy(data), validated=True).splitlines()
            if line.startswith(("| Montador selecionado", "| Banco competitivo (decoy) na execução"))]


class ExecutionChoicesTests(unittest.TestCase):
    def test_recorded_decoy_states_match_the_comparison(self):
        cases = (
            ({"assembler": "velvet", "evidence": {"composite_db": "/ficticio/banco-decoy"}}, ("velvet", "Configurado")),
            ({"assembler": "velvet", "evidence": {"composite_db": ""}}, ("velvet", "Sem banco configurado")),
            ({"assembler": "consensus"}, ("MULTI — SPAdes, metaSPAdes e Velvet", "Não registrado")),
        )
        for pipeline, expected in cases:
            with self.subTest(expected=expected):
                data = with_provenance(pipeline)
                self.assertEqual(execution_choices(data), expected)
                self.assertEqual(rows(data), [f"| Montador selecionado | {expected[0]} |",
                                              f"| Banco competitivo (decoy) na execução | {expected[1]} |"])

    def test_builder_is_named_in_the_report_but_recorded_raw(self):
        # Achado #22: the report shows the readable name; the JSON keeps ASSEMBLER=builder.
        data = with_provenance({"assembler": "builder", "evidence": {"composite_db": ""}})
        self.assertEqual(execution_choices(data)[0], "Gene-In Builder")
        self.assertEqual(rows(data)[0], "| Montador selecionado | Gene-In Builder |")
        self.assertEqual(data["provenance"]["effective_parameters"]["pipeline"]["assembler"], "builder")

    def test_imported_assembly_is_not_reported_as_the_configured_assembler(self):
        # Paridade com o Motor: --contigs (e --builder-dir no Motor) keep the default ASSEMBLER in the
        # configuration, but no assembler of the pipeline ran: the report says where the sequences came from.
        cases = (
            ({"assembler": "velvet", "input_mode": "BUILDER"}, "Gene-In Builder (saída importada)"),
            ({"assembler": "velvet", "input_mode": "CONTIGS"}, "Nenhum (contigs fornecidos)"),
            ({"assembler": "velvet", "input_mode": "READS"}, "velvet"),
        )
        for pipeline, expected in cases:
            with self.subTest(mode=pipeline["input_mode"]):
                data = with_provenance(pipeline)
                self.assertEqual(execution_choices(data)[0], expected)
                self.assertEqual(rows(data)[0], f"| Montador selecionado | {expected} |")

    def test_contigs_run_records_the_input_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            config, manifest = tmp / "resolved_config.json", tmp / "a1_search_profile.json"
            subprocess.run([sys.executable, str(ROOT / "scripts/pipeline/resolve_config.py"), "pipeline",
                            "--repo-root", str(tmp), "--sample-name", "a1",
                            "--analysis-profiles-config", str(ROOT / "config/analysis_profiles.json"),
                            "--out", str(config), "--cli", f"CONTIGS={tmp / 'contigs.fa'}"],
                           check=True, capture_output=True)
            subprocess.run([sys.executable, str(ROOT / "scripts/pipeline/search_profile_manifest.py"),
                            "--config", str(config), "--sample", "a1", "--out", str(manifest)],
                           check=True, capture_output=True)
            pipeline = json.loads(manifest.read_text(encoding="utf-8"))["effective_parameters"]
            self.assertEqual((pipeline["assembler"], pipeline.get("input_mode")), ("velvet", "CONTIGS"))
            data = with_provenance(pipeline)
            self.assertEqual(execution_choices(data)[0], "Nenhum (contigs fornecidos)")

    def test_records_without_provenance_say_so(self):
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(execution_choices(data), ("Não registrado", "Não registrado"))

    def test_assembler_text_cannot_break_the_table(self):
        data = with_provenance({"assembler": "a|b\nc", "evidence": {"composite_db": "x"}})
        self.assertEqual(execution_choices(data)[0], r"a\|b c")


if __name__ == "__main__":
    unittest.main()
