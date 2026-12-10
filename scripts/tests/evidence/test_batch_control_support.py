# SPDX-License-Identifier: GPL-3.0-or-later
"""Target support that batch controls compare (comparação Desktop × Motor, 09/12/2026).

Cases reproduced in the differential run of docs/desenvolvimento/desktop/comparacao-motor:
a positive control declared for a virus without support, a sample whose support was never
measured, and a clean negative control that used to block every batch comparison.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))

from collect_batch_metrics import collect  # noqa: E402
from evaluate_controls import evaluate  # noqa: E402

TARGET = "ref-target"


def locus(reference: str, status: str = "SUPPORT_AVAILABLE", templates=None) -> dict:
    return {"reference_id": reference, "taxon": reference,
            "support": {"status": status, "unique_templates": templates}}


def evidence(candidates=(), exploratory=(), search_complete=True) -> dict:
    return {
        "candidates": list(candidates), "exploratory_candidates": list(exploratory),
        "provenance": {"parameters": {"blast_search_complete": "true" if search_complete else "false"}},
        "evidence_level": "REVIEW", "analysis_outcome": "CANDIDATES_FOR_REVIEW", "promotion_gates": [],
    }


class BatchControlSupportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.documents = {}
        self.run_ids = {}

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, sample: str, document: dict, remapping: str = "done") -> None:
        run_id = f"run-{sample}"
        run_dir = self.root / "evidence" / "runs" / run_id
        run_dir.mkdir(parents=True)
        (run_dir / "SUCCESS.json").write_text("{}", encoding="utf-8")
        (run_dir / "sample_evidence.json").write_text(json.dumps({"sample_id": sample}), encoding="utf-8")
        (run_dir / "run_state.json").write_text(json.dumps(
            {"stages": [{"id": "read_remapping", "status": remapping}]}), encoding="utf-8")
        qc = self.root / "results" / "qc"
        qc.mkdir(parents=True, exist_ok=True)
        (qc / f"{sample}_fastp.json").write_text(
            json.dumps({"summary": {"after_filtering": {"total_reads": 1_000_000}}}), encoding="utf-8")
        self.documents[sample] = document
        self.run_ids[sample] = run_id

    def collect(self, manifest):
        documents = iter([self.documents[row["sample_id"]] for row in manifest])
        with patch("collect_batch_metrics.validate_document", side_effect=lambda _raw: next(documents)):
            return {row["sample_id"]: row for row in collect(manifest, self.root, self.root / "evidence", self.run_ids)}

    @staticmethod
    def row(sample: str, role: str, target: str = "") -> dict:
        return {"batch_id": "L1", "sample_id": sample, "role": role, "library_mode": "shotgun",
                "umi_mode": "none", "r1": "r1", "r2": "r2", "expected_target": target}

    def test_positive_control_counts_only_the_declared_target(self):
        self.add("POS", evidence([locus("other-virus", templates=58)]))
        rows = self.collect([self.row("POS", "positive", TARGET)])
        self.assertEqual(rows["POS"]["rpm_post_qc"], "NA")
        self.assertEqual(rows["POS"]["positive_control_qualification"], "NOT_QUALIFIED")

    def test_unmeasured_sample_support_is_not_a_zero(self):
        self.add("POS", evidence([locus(TARGET, templates=58)]))
        self.add("NEG", evidence())
        self.add("AMO", evidence([locus(TARGET, status="NOT_EVALUATED", templates=0)]), remapping="warning")
        manifest = [self.row("POS", "positive", TARGET), self.row("NEG", "negative_extraction"),
                    self.row("AMO", "sample")]
        metrics = self.collect(manifest)
        self.assertEqual(metrics["AMO"]["rpm_post_qc"], "NA")
        status = next(row for row in evaluate(manifest, list(metrics.values()), 10.0) if row["sample_id"] == "AMO")
        self.assertEqual(status["control_status"], "NOT_EVALUATED")
        self.assertEqual(status["assessment_reason"], "MISSING_NORMALIZED_READ_SUPPORT")

    def test_clean_negative_with_complete_search_and_remapping_is_a_measured_zero(self):
        self.add("POS", evidence([locus(TARGET, templates=58)]))
        self.add("NEG", evidence())
        self.add("AMO", evidence([locus(TARGET, templates=58)]))
        manifest = [self.row("POS", "positive", TARGET), self.row("NEG", "negative_extraction"),
                    self.row("AMO", "sample")]
        metrics = self.collect(manifest)
        self.assertEqual(metrics["NEG"]["rpm_post_qc"], "0.00000000")
        status = next(row for row in evaluate(manifest, list(metrics.values()), 10.0) if row["sample_id"] == "AMO")
        self.assertEqual(status["control_status"], "CONTROL_NOT_DETECTED")
        self.assertEqual(status["sample_rpm"], "58.00000000")

    def test_clean_sample_in_the_batch_does_not_block_the_other_samples(self):
        # F-6 (Fase A do protocolo de validação, 10/12/2026): uma amostra analítica limpa (NA)
        # bloqueava a comparação de TODAS as amostras do lote com o controle negativo.
        self.add("POS", evidence([locus(TARGET, templates=58)]))
        self.add("NEG", evidence())
        self.add("AMO", evidence([locus(TARGET, templates=58)]))
        self.add("LIMPA", evidence())
        manifest = [self.row("POS", "positive", TARGET), self.row("NEG", "negative_extraction"),
                    self.row("AMO", "sample"), self.row("LIMPA", "sample")]
        metrics = self.collect(manifest)
        self.assertEqual(metrics["LIMPA"]["rpm_post_qc"], "NA")
        statuses = {row["sample_id"]: row for row in evaluate(manifest, list(metrics.values()), 10.0)}
        self.assertEqual(statuses["AMO"]["control_status"], "CONTROL_NOT_DETECTED")
        self.assertEqual(statuses["AMO"]["sample_rpm"], "58.00000000")
        # A amostra sem medida própria continua sem comparação, como antes.
        self.assertEqual(statuses["LIMPA"]["control_status"], "NOT_EVALUATED")

    def test_unmeasured_sample_sharing_target_sequence_still_withholds(self):
        # Uma possível doadora (index hopping) sem medida continua retendo a comparação.
        self.add("POS", evidence([locus(TARGET, templates=58)]))
        self.add("NEG", evidence())
        self.add("AMO", evidence([locus(TARGET, templates=58)]))
        self.add("OUTRA", evidence())
        manifest = [self.row("POS", "positive", TARGET), self.row("NEG", "negative_extraction"),
                    self.row("AMO", "sample"), self.row("OUTRA", "sample")]
        metrics = self.collect(manifest)
        metrics["AMO"]["sequence_hashes"] = "h-alvo"
        metrics["OUTRA"]["sequence_hashes"] = "h-alvo"
        statuses = {row["sample_id"]: row for row in evaluate(manifest, list(metrics.values()), 10.0)}
        self.assertEqual(statuses["AMO"]["control_status"], "NOT_EVALUATED")

    def test_unmeasured_negative_still_withholds_the_comparison(self):
        self.add("POS", evidence([locus(TARGET, templates=58)]))
        self.add("NEG", evidence(), remapping="warning")
        self.add("AMO", evidence([locus(TARGET, templates=58)]))
        manifest = [self.row("POS", "positive", TARGET), self.row("NEG", "negative_extraction"),
                    self.row("AMO", "sample")]
        metrics = self.collect(manifest)
        status = next(row for row in evaluate(manifest, list(metrics.values()), 10.0) if row["sample_id"] == "AMO")
        self.assertEqual(status["control_status"], "NOT_EVALUATED")

    def test_clean_negative_stays_unmeasured_without_remapping_or_complete_search(self):
        for name, document, remapping in (
            ("NEG1", evidence(), "warning"),
            ("NEG2", evidence(search_complete=False), "done"),
        ):
            self.add(name, document, remapping)
        rows = self.collect([self.row("NEG1", "negative_library", TARGET), self.row("NEG2", "negative_library", TARGET)])
        self.assertEqual(rows["NEG1"]["rpm_post_qc"], "NA")
        self.assertEqual(rows["NEG2"]["rpm_post_qc"], "NA")

    def test_negative_counts_measured_exploratory_target_loci(self):
        self.add("NEG", evidence(exploratory=[locus(TARGET, templates=3), locus("host", templates=900)]))
        self.add("NEGU", evidence(exploratory=[locus(TARGET, status="NOT_EVALUATED", templates=0)]))
        rows = self.collect([self.row("NEG", "negative_extraction", TARGET),
                             self.row("NEGU", "negative_extraction", TARGET)])
        self.assertEqual(rows["NEG"]["rpm_post_qc"], "3.00000000")
        # A target locus whose reads were not counted is not turned into zero.
        self.assertEqual(rows["NEGU"]["rpm_post_qc"], "NA")

    def test_sample_numerator_keeps_to_candidate_loci(self):
        self.add("AMO", evidence(exploratory=[locus(TARGET, templates=3)]))
        rows = self.collect([self.row("AMO", "sample", TARGET)])
        self.assertEqual(rows["AMO"]["rpm_post_qc"], "NA")


if __name__ == "__main__":
    unittest.main()
