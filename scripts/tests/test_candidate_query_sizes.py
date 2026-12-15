# SPDX-License-Identifier: GPL-3.0-or-later
"""Boundary, provenance, Builder manifest and no-inflation regression tests."""
import gzip
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/pipeline/collect_candidate_queries.py"
spec = importlib.util.spec_from_file_location("candidate_sizes", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
from blast_router import profiles_for_length, profile_parameters
from query_accounting import render_collection_summary
from scripts.evidence.graded_evidence import LEVELS, grade


def fastq(path, records):
    text = "".join(f"@{name}\n{seq}\n+\n{'I' * len(seq)}\n" for name, seq in records)
    if path.suffix == ".gz":
        with gzip.open(path, "wt") as handle:
            handle.write(text)
    else:
        path.write_text(text)


def builder_run(base: Path, status="ok", version="1.0.1", unassembled=(("pair", "AC" * 75),)):
    """A completed Builder output directory with the files the collector reads."""
    (base / "fragmentos").mkdir(parents=True, exist_ok=True)
    (base / "fragmentos/fragmentos_restritos.fasta").write_text(">restricted\n" + "CAGT" * 8 + "\n")
    for mate in (1, 2):
        fastq(base / f"nao_montadas_R{mate}.fq.gz", [(f"{name}/{mate}", seq) for name, seq in unassembled])
    manifest_path = base / "manifesto_execucao.json"
    manifest_path.write_text(json.dumps({"genein_builder": version, "estado": "concluido", "status": status}))
    return manifest_path


class AllSizeQueryTests(unittest.TestCase):
    def test_sample_reads_keep_the_20_100_rule_and_longer_ones_are_counted(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "empty.fa"
            contigs.touch()
            reads = base / "reads.fq"
            rng = random.Random(11)
            records = [(f"r{n}", "".join(rng.choice("ACGT") for _ in range(n)))
                       for n in (19, 20, 100, 101, 150)]
            fastq(reads, records)
            sequences, manifest = module.collect(contigs, fastqs=[reads])
            self.assertEqual(set(sequences.values()), {records[1][1], records[2][1]})
            balance = manifest["routing_summary"]
            self.assertEqual(balance["accepted_occurrences"], {
                "short_20_100": 2, "long_above_100": 0, "legacy_fasta_below_20": 0})
            discarded = balance["discarded_occurrences"]
            self.assertEqual(discarded["fastq_below_20_legacy_exclusion"], 1)
            # Represented by the assembly, not silently dropped.
            self.assertEqual(discarded["sample_fastq_above_100_not_taken_from_sample"], 2)
            summary = render_collection_summary(manifest)
            self.assertIn("sample_fastq_above_100_not_taken_from_sample | 2", summary)

    def test_unassembled_reads_enter_whole_at_any_length_from_20(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "empty.fa"
            contigs.touch()
            reads = base / "nao_montadas.fq"
            rng = random.Random(11)
            records = [(f"r{n}", "".join(rng.choice("ACGT") for _ in range(n)))
                       for n in (19, 20, 100, 101, 150)]
            fastq(reads, records)
            sequences, manifest = module.collect(contigs, unassembled_fastqs=[reads])
            self.assertEqual(set(sequences.values()), {seq for _, seq in records[1:]})
            balance = manifest["routing_summary"]
            self.assertEqual(balance["accepted_occurrences"], {
                "short_20_100": 2, "long_above_100": 2, "legacy_fasta_below_20": 0})
            self.assertEqual(balance["discarded_occurrences"]["fastq_below_20_legacy_exclusion"], 1)
            for entry in manifest["queries"].values():
                self.assertEqual(entry["source_counts"], {"unassembled_read": 1})
            config = {"blast": {"short_max_bp": 29, "dual_mode_min_bp": 30,
                                 "dual_mode_max_bp": 49, "explicit_dust": False, "soft_masking": False}}
            for n in (101, 150, 1770):
                self.assertEqual(profiles_for_length(n, config, True), ("conventional",))
            self.assertEqual(profile_parameters(config)["conventional"]["word_size"], 11)

    def test_unassembled_reads_above_the_limit_are_skipped_with_a_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "contigs.fa"
            contigs.write_text(">c1\n" + "ACGT" * 60 + "\n")
            reads = base / "nao_montadas.fq"
            rng = random.Random(3)
            fastq(reads, [(f"r{i}", "".join(rng.choice("ACGT") for _ in range(150))) for i in range(5)])
            sequences, manifest = module.collect(contigs, unassembled_fastqs=[reads], unassembled_max_reads=4)
            self.assertEqual(list(sequences), ["c1"])
            balance = manifest["routing_summary"]
            self.assertEqual(balance["discarded_occurrences"]["unassembled_reads_above_limit_not_collected"], 5)
            self.assertTrue(any("UNASSEMBLED_READS_ABOVE_LIMIT" in w for w in balance["warnings"]))
            self.assertIn("UNASSEMBLED_READS_ABOVE_LIMIT", render_collection_summary(manifest))
            sequences, _ = module.collect(contigs, unassembled_fastqs=[reads], unassembled_max_reads=5)
            self.assertEqual(len(sequences), 6)

    def test_duplicate_long_mates_are_provenance_not_new_templates(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "contigs.fa"
            seq = "ACGT" * 37 + "AC"
            contigs.write_text(f">original_contig\n{seq}\n")
            paths = [base / "R1.fq.gz", base / "R2.fq.gz"]
            for mate, path in enumerate(paths, 1):
                fastq(path, [(f"pair/{mate}", seq), (f"pair/{mate}", seq)])
            sequences, manifest = module.collect(contigs, unassembled_fastqs=paths)
            self.assertEqual(sequences, {"original_contig": seq})
            entry = manifest["queries"]["original_contig"]
            self.assertEqual(entry["source_counts"], {"contig": 1, "unassembled_read": 4})
            self.assertEqual({s["pair_id"] for s in entry["sources"] if "pair_id" in s}, {"pair"})
            self.assertEqual({s["mate"] for s in entry["sources"] if "mate" in s}, {1, 2})
            self.assertEqual(len(entry["sources"]), 3)
            self.assertEqual(
                {s["mate"]: s["occurrences"] for s in entry["sources"] if "mate" in s},
                {1: 2, 2: 2},
            )
            self.assertNotIn("unique_templates", entry)
            self.assertEqual(manifest["routing_summary"]["merged_occurrences"], 4)
            self.assertEqual(manifest["routing_summary"]["resource_precheck"]["status"], "PASSED")
            with self.assertRaisesRegex(RuntimeError, "disco insuficiente"):
                module.precheck_collection_resources(paths, base, free_disk_bytes=1024)
            with self.assertRaisesRegex(RuntimeError, "Memória RAM insuficiente"):
                module.precheck_collection_resources(paths, base, available_ram_bytes=1024)

    def test_streamed_sample_fastqs_do_not_count_against_memory_or_disk(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "contigs.fa"
            contigs.write_text(">c\n" + "ACGT" * 30 + "\n")
            sample = base / "R1.fq"
            fastq(sample, [(f"r{i}", "ACGT" * 37 + "AC") for i in range(50)])
            unassembled = base / "nao_montadas.fq"
            fastq(unassembled, [("u1", "ACGT" * 40)])
            seen = []
            real = module.precheck_collection_resources
            def capture(paths, target_dir=None, **kwargs):
                seen.extend(Path(path) for path in paths)
                return real(paths, target_dir=target_dir, **kwargs)
            from unittest.mock import patch
            with patch.object(module, "precheck_collection_resources", capture):
                module.collect(contigs, fastqs=[sample], unassembled_fastqs=[unassembled])
            self.assertIn(contigs, seen)
            self.assertIn(unassembled, seen)
            self.assertNotIn(sample, seen)

    def test_an_isolated_long_pair_cannot_reach_read_supported_grade(self):
        # The graded report needs >=2 templates and >=2 starts from remapping;
        # one pair, however long or repeated, is 1 template and 2 starts.
        candidate = {"specificity_status": "TARGET_SPECIFIC", "taxonomic_status": "PANEL_TAXON_PREFERRED",
                     "reference_id": "ref", "support": {"status": "SUPPORT_AVAILABLE",
                                                        "unique_templates": 1, "distinct_starts": 2}}
        self.assertEqual(grade(candidate)["level"], LEVELS[1])
        candidate["support"]["unique_templates"] = 2
        self.assertEqual(grade(candidate)["level"], LEVELS[2])

    def test_complete_genome_and_legacy_sub20_fasta_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            rng = random.Random(1770)
            genome = "".join(rng.choice("ACGT") for _ in range(1770))
            contigs = base / "genome.fa"
            contigs.write_text(f">synthetic_complete_genome\n{genome}\n>legacy_tiny\nACGT\n")
            sequences, manifest = module.collect(contigs)
            self.assertEqual(sequences["synthetic_complete_genome"], genome)
            self.assertEqual(manifest["routing_summary"]["accepted_occurrences"]["legacy_fasta_below_20"], 1)

    def test_builder_manifest_adds_unassembled_reads_and_restriction(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            manifest_path = builder_run(base / "raw")
            # The adapter-published FASTA already carries the restricted fragment as a contig.
            published = base / "contigs.fasta"
            published.write_text(">builder|class=contig|source_id=contig\n" + "ACGT" * 60 + "\n"
                                 ">builder|class=fragment|source_id=restricted\n" + "CAGT" * 8 + "\n")
            with mock.patch.dict(os.environ, {module.INCLUDE_RESTRICTED_ENV: "1"}):
                extra = module.builder_inputs(manifest_path)
            self.assertEqual(set(extra), {"restricted_fasta", "unassembled_fastqs", "warnings"})
            sequences, manifest = module.collect(
                published, restricted_fasta=extra["restricted_fasta"],
                unassembled_fastqs=extra["unassembled_fastqs"])
            # contig + restricted fragment (merged with its contig entry) + one unassembled pair sequence
            self.assertEqual(len(sequences), 3)
            restricted = [entry for entry in manifest["queries"].values() if "restrictions" in entry]
            self.assertEqual(len(restricted), 1)
            self.assertEqual(restricted[0]["restrictions"], ["ESPECIFICIDADE_NAO_VALIDADA"])
            # The restricted fragment is one record published once: marked, not counted twice.
            self.assertEqual(restricted[0]["source_counts"], {"contig": 1})
            self.assertEqual(restricted[0]["restricted_sources"][0]["kind"], "assembled_restricted")
            balance = manifest["routing_summary"]
            self.assertEqual(sum(balance["accepted_occurrences"].values()), 4)  # 2 published + 2 unassembled mates
            self.assertEqual(balance["restricted_occurrences"], 1)
            self.assertEqual(balance["unique_queries"], 3)
            self.assertEqual(balance["merged_occurrences"], 1)  # the two mates share one sequence
            long_reads = [entry for entry in manifest["queries"].values() if "unassembled_read" in entry["source_counts"]]
            self.assertEqual(long_reads[0]["length_bp"], 150)

    def test_builder_manifest_leaves_restricted_out_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = builder_run(Path(directory) / "raw")
            with mock.patch.dict(os.environ, {module.INCLUDE_RESTRICTED_ENV: ""}):
                extra = module.builder_inputs(manifest_path)
            self.assertIsNone(extra["restricted_fasta"])
            self.assertEqual(len(extra["unassembled_fastqs"]), 2)

    def test_builder_manifest_versions_statuses_and_unfinished_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for version in ("1.1.2", "1.1.1", "1.1.0", "1.0.2", "1.0.1", "1.0.0", "3.0.0b1"):
                module.builder_inputs(builder_run(base / version, version=version))
            # 0.4.0, still accepted by the adapter, has no unassembled reads: no extras, a warning.
            legacy = base / "old" / "manifesto_execucao.json"
            legacy.parent.mkdir()
            legacy.write_text(json.dumps({"genein_builder": "0.4.0", "status": "ok", "commit": "a" * 40}))
            extra = module.builder_inputs(legacy)
            self.assertEqual((extra["restricted_fasta"], extra["unassembled_fastqs"]), (None, []))
            self.assertTrue(any("BUILDER_LEGACY_0_4_0" in w for w in extra["warnings"]))
            with self.assertRaisesRegex(ValueError, "não aceita"):
                module.builder_inputs(builder_run(base / "future", version="9.9.9"))
            manifest_path = builder_run(base / "sem", status="sem_registros")
            warnings = module.builder_inputs(manifest_path)["warnings"]
            self.assertTrue(any("BUILDER_SEM_REGISTROS" in w for w in warnings))
            data = json.loads(manifest_path.read_text())
            data["estado"] = "falhou"
            manifest_path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "concluído"):
                module.builder_inputs(manifest_path)
            with self.assertRaisesRegex(ValueError, "status inesperado"):
                module.builder_inputs(builder_run(base / "odd", status="sem_kmer_valido"))

    def test_overflow_sources_above_64_preserve_full_provenance_and_occurrences(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "contigs.fa"
            seq = "ACGT" * 20
            contigs.write_text(f">c1\n{seq}\n")
            reads = base / "reads.fq"
            records = [(f"read_{i}/1", seq) for i in range(70)]
            records.append(("read_69/1", seq))
            fastq(reads, records)
            _, manifest = module.collect(contigs, fastqs=[reads])
            entry = manifest["queries"]["c1"]
            self.assertEqual(len(entry["sources"]), 64)
            self.assertEqual(entry["omitted_sources"], 7)
            self.assertEqual(len(entry["overflow_sources"]), 7)
            self.assertEqual(entry["overflow_sources"][-1]["id"], "read_69/1")
            self.assertEqual(entry["overflow_sources"][-1]["occurrences"], 2)
            self.assertEqual(manifest["routing_summary"]["queries_with_overflow_sources"], ["c1"])
            self.assertIn("PROVENANCE_OVERFLOW_RECORDED", render_collection_summary(manifest))

    def test_builder_manifest_rejects_escape_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            manifest = builder_run(base)
            restricted = base / "fragmentos/fragmentos_restritos.fasta"
            restricted.unlink()
            restricted.symlink_to(ROOT / "README.md")
            # The restricted FASTA is only read when its ingestion is on; then the escape is refused.
            with mock.patch.dict(os.environ, {module.INCLUDE_RESTRICTED_ENV: "1"}), \
                 self.assertRaisesRegex(ValueError, "fora da pasta"):
                module.builder_inputs(manifest)
            for mate in (1, 2):
                unassembled = base / f"nao_montadas_R{mate}.fq.gz"
                unassembled.unlink()
                unassembled.symlink_to(ROOT / "README.md")
            with mock.patch.dict(os.environ, {module.INCLUDE_RESTRICTED_ENV: ""}), \
                 self.assertRaisesRegex(ValueError, "fora da pasta"):
                module.builder_inputs(manifest)

    def test_cli_requires_contigs_and_keeps_builder_extras_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            out = ["--out", str(base / "q.fa"), "--manifest", str(base / "q.json")]
            result = subprocess.run([sys.executable, str(SCRIPT), *out], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--contigs", result.stderr)
            contigs = base / "contigs.fa"
            contigs.write_text(">c\n" + "ACGT" * 30 + "\n")
            manifest_path = builder_run(base / "raw")
            result = subprocess.run([sys.executable, str(SCRIPT), "--contigs", str(contigs),
                                     "--builder-manifest", str(manifest_path),
                                     "--restricted-fasta", str(contigs), *out], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("já fornece", result.stderr)
            for include, expected in (("", False), ("1", True)):
                env = {**os.environ, module.INCLUDE_RESTRICTED_ENV: include}
                result = subprocess.run([sys.executable, str(SCRIPT), "--contigs", str(contigs),
                                         "--builder-manifest", str(manifest_path), *out],
                                        capture_output=True, text=True, env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
                kinds = {entry["kind"] for entry in json.loads((base / "q.json").read_text())["inputs"]}
                self.assertTrue({"contig", "unassembled_read", "builder_manifest"} <= kinds)
                self.assertEqual("assembled_restricted" in kinds, expected)


if __name__ == "__main__":
    unittest.main()
