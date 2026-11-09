"""Contrato de leitura: métrica indisponível, proveniência, braço curto e texto."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))

from classify_sample import classify
from evidence_contract import validate_document
from reconcile_search_provenance import UNVERIFIED, reconcile


def _locus():
    return {
        "locus_id": "L1", "sseqid": "virus", "query_ids": "q1", "orientation": "+",
        "task": "blastn", "category": "TARGET_VIRUS", "covered_reference_bp": "40",
        "max_query_length": "40", "reference_intervals": "1-40", "reference_length": "100",
        "max_query_covered_bp": "40",
    }


class UnavailableMetricTests(unittest.TestCase):
    def test_unmeasured_support_is_null_and_measured_zero_stays_zero(self):
        value = classify(
            "synthetic", [_locus()],
            [{"qseqid": "q1", "task": "blastn", "specificity_status": "TARGET_SPECIFIC"}],
            [], [], "UNCONTROLLED", "shotgun", False,
        )
        validate_document(value)
        self.assertIsNone(value["candidates"][0]["support"]["unique_templates"])
        self.assertIsNone(value["metrics"]["unique_templates"])
        self.assertIsNone(value["metrics"]["promotion_eligible_candidate_count"])
        self.assertEqual(value["validation_domain"], "PENDENTE DE DECISÃO DO AUTOR")
        self.assertEqual(value["analysis_outcome"], "EVIDENCE_RECOVERED")
        self.assertEqual(value["candidates"][0]["candidate_class"], "EXPLORATORY_FRAGMENT")
        self.assertEqual(value["candidates"][0]["reference_id"], "virus")
        measured = classify(
            "synthetic", [_locus()],
            [{"qseqid": "q1", "task": "blastn", "specificity_status": "TARGET_SPECIFIC"}],
            [{
                "reference_id": "virus", "category": "TARGET_VIRUS", "locus_id": "L1",
                "unique_templates": "0", "distinct_starts": "0", "proper_pair_templates": "0",
                "support_status": "SUPPORT_AVAILABLE",
            }],
            [], "UNCONTROLLED", "shotgun", False,
        )
        self.assertEqual(measured["candidates"][0]["support"]["unique_templates"], 0)
        self.assertEqual(measured["metrics"]["unique_templates"], 0)

    def test_no_candidate_wording_avoids_biological_absence(self):
        value = classify("synthetic", [], [], [], [], "UNCONTROLLED", "shotgun", False)
        text = " ".join(value["caveats"])
        self.assertIn("Nenhum candidato acima do limiar nas condições desta análise", text)
        self.assertNotIn("ausência do vírus", text.lower())
        self.assertNotIn("negativo para vírus", text.lower())


class ProvenanceTests(unittest.TestCase):
    def _manifest(self, path: Path, blast_path: Path, db_manifest: Path, *, c_active=False, short_size=0):
        db_manifest.write_text(json.dumps({
            "generation_id": "gen-1",
            "source_fasta": {"sha256": "abc"},
        }), encoding="utf-8")
        blast_path.write_text("hit\n", encoding="utf-8")
        short = path.parent / "short.tsv"
        if short_size:
            short.write_text("x" * short_size, encoding="utf-8")
        document = {
            "schema_version": "1.0",
            "profiles": {
                "A": {
                    "active": True,
                    "search": {"task": "blastn", "word_size": 11, "evalue": "1e-5"},
                    "database": {
                        "blast_db": str(path.parent / "db"),
                        "manifest": {"path": str(db_manifest), "present": True},
                    },
                    "artifacts": {"blast_tsv": {"path": str(blast_path), "present": True, "size": 4}},
                },
                "C": {
                    "active": c_active,
                    "search": {"task": "blastn-short", "word_size": 7, "evalue": "1000"},
                    "artifacts": {
                        "query_fasta": {"path": "", "present": False, "size": 0},
                        "blast_tsv": {
                            "path": str(short) if c_active else "",
                            "present": bool(short_size),
                            "size": short_size,
                        },
                    },
                },
            },
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return document

    def test_linked_manifest_does_not_invent_defaults_or_chooser(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            blast = folder / "contigs.tsv"
            db = folder / "db.db-manifest.json"
            manifest = folder / "search_profile.json"
            self._manifest(manifest, blast, db)
            fields = reconcile(
                manifest_path=str(manifest),
                database_manifest_path=str(db),
                blast_specs=[("blastn", str(blast))],
                observed={
                    "short_fragment_mode": "false",
                    "short_fragment_blast": "false",
                    "rescue_requested": "false",
                    "rescue_executed": "false",
                    "rescue_reason": "não solicitado",
                },
            )
        self.assertEqual(fields["blastn_word_size"], "11")
        self.assertEqual(fields["blast_evalue"], "1e-5")
        self.assertEqual(fields["blast_external_search_provenance"], "verified")
        self.assertEqual(fields["blastn_word_size_origin_code"], "EXTERNAL_UNVERIFIED")
        self.assertEqual(fields["blastn_short_word_size"], UNVERIFIED)
        self.assertNotEqual(fields["blastn_short_word_size"], "7")
        self.assertEqual(fields["short_fragment_mode_executed"], "false")
        self.assertEqual(fields["short_fragment_mode_state"], "skipped")
        self.assertEqual(fields["short_arm_executed"], "false")
        self.assertNotIn("ADVISOR_RECOMMENDED", fields.values())
        self.assertIn("false", fields["blast_search_complete_meaning"])
        self.assertIn("roteador interno", fields["blast_search_complete_meaning"])

    def test_unlinked_parameters_stay_unverified(self):
        fields = reconcile(manifest_path="", database_manifest_path="", blast_specs=[], observed={})
        for key in ("blastn_word_size", "blast_evalue", "blast_database", "blastn_short_word_size"):
            self.assertEqual(fields[key], UNVERIFIED, key)
            self.assertEqual(fields[f"{key}_origin_code"], "EXTERNAL_UNVERIFIED")
        self.assertNotIn("11", fields["blastn_word_size"])
        self.assertNotIn("1e-5", fields["blast_evalue"])
        self.assertEqual(fields["short_fragment_mode_requested"], UNVERIFIED)
        self.assertEqual(fields["read_rescue_executed"], UNVERIFIED)

    def test_short_arm_content_is_not_implied_by_policy_name(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            blast = folder / "contigs.tsv"
            db = folder / "db.db-manifest.json"
            manifest = folder / "search_profile.json"
            self._manifest(manifest, blast, db, c_active=True, short_size=3)
            fields = reconcile(
                manifest_path=str(manifest),
                database_manifest_path=str(db),
                blast_specs=[("blastn", str(blast))],
                observed={"short_fragment_mode": "true", "short_fragment_blast": "true"},
            )
        self.assertEqual(fields["short_fragment_blast_executed"], "true")
        self.assertEqual(fields["blastn_short_word_size"], "7")
        self.assertIn("política declarada", fields["candidate_recovery_policy_note"])


class ClaimsLintTests(unittest.TestCase):
    files = [
        ROOT / "README.md",
        ROOT / "docs" / "validacao.md",
        ROOT / "docs" / "uso-e-bancos.md",
        ROOT / "docs" / "HOSPEDEIRO_BETA.md",
        ROOT / "docs" / "CONTRATO_SAIDAS.md",
        ROOT / "scripts" / "pipeline" / "report_minimal.sh",
        ROOT / "scripts" / "evidence" / "export_evidence.py",
        ROOT / "dashboard" / "js" / "operational.js",
        ROOT / "dashboard" / "js" / "adapters.js",
    ]
    forbidden = re.compile(
        r"\b(detecta\w*|diagn[oó]stic\w*|superior(?:idade)?|Hit Viral|alega[cç][aã]o can[oô]nica|negativo para v[ií]rus)\b",
        re.IGNORECASE,
    )
    negation = re.compile(r"\b(não|nao|nem|sem|jamais|proibid|não é|reservado)\b", re.IGNORECASE)

    def test_user_facing_text_has_no_positive_forbidden_claim(self):
        hits = []
        for path in self.files:
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if "claims-lint:allow" in line:
                    continue
                if not self.forbidden.search(line):
                    continue
                if self.negation.search(line):
                    continue
                hits.append(f"{path.relative_to(ROOT)}:{number}:{line.strip()}")
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
