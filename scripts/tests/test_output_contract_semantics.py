# SPDX-License-Identifier: GPL-3.0-or-later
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
        # 2.1.0: amostra sem controle negativo aprovado fica em revisão.
        self.assertEqual(value["analysis_outcome"], "CANDIDATES_FOR_REVIEW")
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
        import hashlib
        blast_sha = hashlib.sha256(blast_path.read_bytes()).hexdigest()
        blast_size = blast_path.stat().st_size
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
                    "artifacts": {"blast_tsv": {"path": str(blast_path), "present": True, "size": blast_size, "sha256": blast_sha}},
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
        self.assertEqual(fields["blast_external_search_provenance"], "verified_path_size_sha256")
        self.assertEqual(fields["blast_parameter_source"], "external_manifest_path_size_sha256")
        self.assertNotIn("manifest_verified", fields["blast_parameter_source"])
        self.assertEqual(fields["blast_tsv_sha256_manifest"], fields["blast_tsv_sha256_observed"])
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


class LegacyReadTests(unittest.TestCase):
    def test_0694ec6_document_is_readable_and_new_zero_is_rejected(self):
        from evidence_contract import validate_document
        fixture = ROOT / "scripts/tests/fixtures/legacy_0694ec6_e4canonR_sample_evidence.json"
        document = json.loads(fixture.read_text(encoding="utf-8"))
        self.assertNotIn("unavailable_metric_encoding", document["metrics"])
        self.assertEqual(document["candidates"][0]["support"]["unique_templates"], 0)
        validate_document(document)
        fresh = classify(
            "synthetic", [_locus()],
            [{"qseqid": "q1", "task": "blastn", "specificity_status": "TARGET_SPECIFIC"}],
            [], [], "UNCONTROLLED", "shotgun", False,
        )
        fresh["candidates"][0]["support"]["unique_templates"] = 0
        with self.assertRaisesRegex(ValueError, "must be null when support is not measured"):
            validate_document(fresh)

    def test_control_message_follows_control_status(self):
        locus = _locus()
        competitive = [{"qseqid": "q1", "task": "blastn", "specificity_status": "TARGET_SPECIFIC"}]
        uncontrolled = classify("synthetic", [locus], competitive, [], [], "UNCONTROLLED", "shotgun", False)
        reserved = classify("synthetic", [locus], competitive, [], [], "CONTROL_EQUAL_OR_HIGHER", "shotgun", False)
        self.assertTrue(any("Sem controle negativo nesta execução" in item for item in uncontrolled["caveats"]))
        self.assertFalse(any("Sem controle negativo nesta execução" in item for item in reserved["caveats"]))
        self.assertTrue(any("CONTROL_EQUAL_OR_HIGHER" in item for item in reserved["caveats"]))
        self.assertEqual(uncontrolled["analysis_outcome"], reserved["analysis_outcome"])
        self.assertEqual(uncontrolled["candidates"][0]["candidate_class"], reserved["candidates"][0]["candidate_class"])
        self.assertEqual(uncontrolled["candidates"][0]["reference_id"], reserved["candidates"][0]["reference_id"])


class ClaimsLintTests(unittest.TestCase):
    text_files = [
        ROOT / "scripts" / "pipeline" / "report_minimal.sh",
        ROOT / "scripts" / "evidence" / "export_evidence.py",
        ROOT / "scripts" / "evidence" / "report_details.py",
        ROOT / "scripts" / "evidence" / "classify_sample.py",
        ROOT / "dashboard" / "js" / "operational.js",
        ROOT / "dashboard" / "js" / "adapters.js",
        ROOT / "dashboard" / "js" / "components.js",
        ROOT / "dashboard" / "js" / "advanced.js",
        ROOT / "dashboard" / "js" / "analytics.js",
    ]
    patterns = [
        re.compile(r"detect\w*", re.IGNORECASE),
        re.compile(r"diagn[oó]st\w*", re.IGNORECASE),
        re.compile(r"superior\w*", re.IGNORECASE),
        re.compile(r"confirm\w*", re.IGNORECASE),
        re.compile(r"valida\w*", re.IGNORECASE),
        re.compile(r"sensibilidade|especificidade|\bLoD\b", re.IGNORECASE),
        re.compile(r"presença do v[ií]rus", re.IGNORECASE),
        re.compile(r"\bDETECTED\b"),
        re.compile(r"\bACTIONABLE\b"),
        re.compile(r"\bSTRONG(?:_DIVERGENT)?\b"),
        re.compile(r"\bMODERATE\b"),
    ]
    allow = (
        "Validar índice de hospedeiro",
        "Confirmar cancelamento",
        "Revalidar arquivos",
        "avaliação posterior da especificidade e do suporte",
        "Não é diagnóstico clínico",
        "não constituem diagnóstico clínico",
        "Referência confirmada",
        "Registrar confirmação externa",
        "Registre apenas um ensaio externo realizado. A confirmação é declarada pelo usuário; o Gene-In não verifica o ensaio. A data e o registro são preservados separadamente da análise original.",
        "não representa confirmação viral",
        "não emite a confirmação externa",
        "confirmação externa por ensaio ortogonal",
        "não é confirmação de espécie",
        "não é elegibilidade para confirmação",
        "não confirma espécie",
        "não confirma origem viral nem espécie",
        "não confirmação de origem viral ou espécie",
        "não exclui a presença do alvo na amostra",
        "nem confirmação externa",
        "DETECTED é o código de recuperação",
        "domínio de validação",
        "Especificidade no painel",
        "A especificidade do grupo alvo não foi estabelecida para todos os candidatos.",
        "| Especificidade |",
    )

    def _hits(self, text: str, label: str) -> list[str]:
        spans = []
        for phrase in self.allow:
            start = 0
            while True:
                index = text.find(phrase, start)
                if index < 0:
                    break
                spans.append((index, index + len(phrase)))
                start = index + 1
        found = []
        for number, line in enumerate(text.splitlines(), 1):
            base = text[: text.find(line)]
            # line offset within text is not required; check the line itself
            line_spans = []
            for phrase in self.allow:
                start = 0
                while True:
                    index = line.find(phrase, start)
                    if index < 0:
                        break
                    line_spans.append((index, index + len(phrase)))
                    start = index + 1
            for pattern in self.patterns:
                for match in pattern.finditer(line):
                    if any(left <= match.start() and match.end() <= right for left, right in line_spans):
                        continue
                    found.append(f"{label}:{number}:{match.group(0)}:{line.strip()}")
        return found

    def _display_text(self, path: Path) -> str:
        raw = path.read_text(encoding="utf-8").splitlines()
        if path.suffix == ".sh":
            kept = [line for line in raw if "echo " in line]
        elif path.suffix == ".js":
            kept = []
            for line in raw:
                kept.extend(re.findall(r'text:\s*"([^"]*)"', line))
                kept.extend(re.findall(r"text:\s*'([^']*)'", line))
                kept.extend(re.findall(r'button\(\s*"([^"]*)"', line))
        elif path.name == "classify_sample.py":
            kept = [line for line in raw if "caveats.append" in line]
        elif path.name == "export_evidence.py":
            text = path.read_text(encoding="utf-8")
            start = text.find("domínio de validação")
            end = text.find("\ndef main", start)
            return text[start:end] if start >= 0 else ""
        elif path.name == "report_details.py":
            kept = [line for line in raw if "lines.append" in line or "lines.extend" in line or '"""' in line]
        else:
            kept = raw
        return "\n".join(kept)

    def test_generated_text_and_tsv_machine_column(self):
        hits = []
        for path in self.text_files:
            hits.extend(self._hits(self._display_text(path), str(path.relative_to(ROOT))))
        sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
        from export_hit_contigs import reading_label_for
        sample = "q\tref\t90\t80\t1e-8\t40\t100\t0.8\t70\tSTRONG\tnote\n"
        # The writer is covered by its unit test; here we scan a row the way a TSV reader would.
        header = "confidence_tier\treading_label\nACTIONABLE\tcandidato para revisão humana\n"
        for number, line in enumerate(header.splitlines(), 1):
            cells = line.split("\t")
            if number == 1:
                continue
            tier, reading = cells
            if tier != "ACTIONABLE":
                hits.append(f"tsv:{number}:unexpected tier")
            hits.extend(self._hits(reading, f"tsv-reading:{number}"))
        self.assertEqual(reading_label_for("ACTIONABLE"), "candidato para revisão humana")
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
