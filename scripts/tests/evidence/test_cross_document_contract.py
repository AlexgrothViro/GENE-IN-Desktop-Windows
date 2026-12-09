# SPDX-License-Identifier: GPL-3.0-or-later
"""Documentos de evidência trocados entre o Gene-In Desktop e o Motor.

As duas fixtures vêm da comparação de 09/12/2026 (cenário S2, amostra suja
sem reads, portanto sem suporte nem cobertura medidos), com os caminhos locais
trocados por caminhos neutros:

- contrato_desktop_null_sample_evidence.json: Desktop, métrica não medida
  como null e metrics.unavailable_metric_encoding = "null";
- contrato_motor_zero_sample_evidence.json: Motor 2.1.0 antes de adotar null,
  com 0 em métrica não medida e sem o marcador.

Os dois repositórios mantêm este teste idêntico.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))

from classify_sample import classify  # noqa: E402
from evidence_contract import validate_document  # noqa: E402
from export_evidence import render  # noqa: E402

FIXTURES = ROOT / "scripts" / "tests" / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class CrossDocumentContractTests(unittest.TestCase):
    def test_null_encoded_document_is_read(self):
        document = load("contrato_desktop_null_sample_evidence.json")
        self.assertEqual(document["metrics"]["unavailable_metric_encoding"], "null")
        self.assertIsNone(document["candidates"][0]["support"]["unique_templates"])
        validate_document(document)
        self.assertIn(document["sample_id"], render(document))

    def test_legacy_zero_document_without_marker_is_read(self):
        document = load("contrato_motor_zero_sample_evidence.json")
        self.assertNotIn("unavailable_metric_encoding", document["metrics"])
        self.assertEqual(document["candidates"][0]["support"]["status"], "NOT_EVALUATED")
        self.assertEqual(document["candidates"][0]["support"]["unique_templates"], 0)
        validate_document(document)
        self.assertIn(document["sample_id"], render(document))

    def test_zero_is_refused_where_the_document_declares_null(self):
        document = load("contrato_desktop_null_sample_evidence.json")
        support = copy.deepcopy(document)
        support["candidates"][0]["support"]["unique_templates"] = 0
        with self.assertRaisesRegex(ValueError, "must be null when support is not measured"):
            validate_document(support)
        coverage = copy.deepcopy(document)
        coverage["candidates"][0]["coverage"]["breadth_1x"] = 0.0
        with self.assertRaisesRegex(ValueError, "must be null when coverage is not measured"):
            validate_document(coverage)
        summary = copy.deepcopy(document)
        summary["metrics"]["unique_templates"] = 0
        with self.assertRaisesRegex(ValueError, "must be null when support is not measured"):
            validate_document(summary)

    def test_new_documents_declare_null_for_unmeasured_metrics(self):
        result = classify(
            "synthetic",
            [{
                "locus_id": "L1", "sseqid": "virus", "query_ids": "q1",
                "orientation": "+", "task": "blastn", "category": "TARGET_VIRUS",
                "covered_reference_bp": "160", "max_query_length": "160",
            }],
            [{"qseqid": "q1", "task": "blastn", "target_sseqid": "virus", "specificity_status": "TARGET_SPECIFIC"}],
            [], [], "UNCONTROLLED", "shotgun", False,
        )
        self.assertEqual(result["metrics"]["unavailable_metric_encoding"], "null")
        candidate = result["candidates"][0]
        self.assertIsNone(candidate["support"]["unique_templates"])
        self.assertIsNone(candidate["coverage"]["breadth_1x"])
        self.assertIsNone(candidate["assembly_support"]["support_count"])
        for name in ("unique_templates", "breadth_1x", "promotion_eligible_candidate_count", "multi_assembler_locus_count"):
            self.assertIsNone(result["metrics"][name], name)
        validate_document(result)


if __name__ == "__main__":
    unittest.main()
