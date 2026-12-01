# SPDX-License-Identifier: GPL-3.0-or-later
"""Opt-in software integration with an installed Builder; no biological reference."""
import importlib.util
import json
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("builder_adapter_real", ROOT / "scripts/pipeline/assemblers/builder_adapter.py")
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


COLLECT_SPEC = importlib.util.spec_from_file_location(
    "collect_candidate_queries_real",
    ROOT / "scripts/pipeline/collect_candidate_queries.py",
)
collector = importlib.util.module_from_spec(COLLECT_SPEC)
COLLECT_SPEC.loader.exec_module(collector)


@unittest.skipUnless(os.environ.get("GENEIN_BUILDER_REAL_BIN"), "optional real Builder not requested")
class InstalledBuilderTest(unittest.TestCase):
    def test_real_interface_and_original_outputs(self):
        # Arbitrary deterministic paired-end reads for the end-to-end verification.
        rng = random.Random(17)
        text = "".join(rng.choice("ACGT") for _ in range(400))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            reads1 = root / "input_R1.fastq"
            reads2 = root / "input_R2.fastq"
            records1 = [text[i:i + 100] for i in range(0, 301, 10)]
            records2 = [text[i + 50:i + 150] if i + 150 <= len(text) else text[:100] for i in range(0, 301, 10)]
            reads1.write_text("".join(f"@record{i}/1\n{read}\n+\n{'I' * len(read)}\n" for i, read in enumerate(records1)))
            reads2.write_text("".join(f"@record{i}/2\n{read}\n+\n{'I' * len(read)}\n" for i, read in enumerate(records2)))
            output = root / "output"
            with patch.dict(os.environ, {"GENEIN_BUILDER_BIN": os.environ["GENEIN_BUILDER_REAL_BIN"]}):
                self.assertEqual(adapter.main(["check"]), 0)
                code = adapter.run_builder(outdir=output, read1=reads1, read2=reads2)
            self.assertEqual(code, 0)
            raw = output / "builder_raw"
            manifest_path = raw / "manifesto_execucao.json"
            manifest = json.loads(manifest_path.read_text())
            self.assertEqual(manifest["genein_builder"], adapter.EXPECTED_VERSION)
            self.assertEqual(manifest["status"], "ok")
            table = (raw / "fragmentos/fragmentos.tsv").read_text()
            self.assertIn("cobertura_kmers", table)
            self.assertIn("faixa", table)
            self.assertTrue((raw / "RESUMO.txt").is_file())
            published = (output / "contigs.fasta").read_text()
            self.assertGreater(published.count(">"), 0)
            self.assertIn(f'BUILDER_VERSION="{adapter.EXPECTED_VERSION}"', (output / "builder_provenance.env").read_text())
            self.assertIn('BUILDER_MOTOR="megahit"', (output / "builder_provenance.env").read_text())
            # The published FASTA is what the standard collector consumes through --contigs.
            sequences, query_manifest = collector.collect(contigs=output / "contigs.fasta")
            self.assertGreater(len(sequences), 0)
            self.assertEqual(len(query_manifest["queries"]), len(sequences))
            for name in query_manifest["queries"]:
                self.assertIn("contig", query_manifest["queries"][name]["source_counts"])

    def test_router_publishes_the_builder_arm_with_threads(self):
        """assembly_router.sh -> builder.sh -> adapter, with the real Builder."""
        import subprocess
        rng = random.Random(29)
        genome = "".join(rng.choice("ACGT") for _ in range(900))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            reads1 = root / "ROUTER_R1.fastq"
            reads2 = root / "ROUTER_R2.fastq"
            starts = range(0, len(genome) - 200, 7)
            complement = str.maketrans("ACGT", "TGCA")
            pairs = [(genome[i:i + 100], genome[i + 100:i + 200].translate(complement)[::-1]) for i in starts]
            reads1.write_text("".join(f"@pair{i}/1\n{a}\n+\n{'I' * len(a)}\n" for i, (a, _) in enumerate(pairs)))
            reads2.write_text("".join(f"@pair{i}/2\n{b}\n+\n{'I' * len(b)}\n" for i, (_, b) in enumerate(pairs)))
            builder_bin = Path(os.environ["GENEIN_BUILDER_REAL_BIN"]).resolve()
            env = {
                **os.environ,
                "PATH": f"{builder_bin.parent}:{os.environ.get('PATH', '')}",
                "GENEIN_BUILDER_BIN": str(builder_bin),
                "PIPELINE_CONFIG_LOADED": "1",
                "ASSEMBLY_DIR": str(root / "assemblies"),
                "ASSEMBLER": "builder",
                "R1": str(reads1),
                "R2": str(reads2),
                "THREADS": "2",
            }
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/pipeline/assemblers/builder.sh"), "ROUTER", "2"],
                cwd=str(ROOT), env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            # The 1.0.0 engine is MEGAHIT, so the Gene-In thread count must reach it.
            self.assertIn("motor=megahit (-t 2)", result.stdout)
            outdir = root / "assemblies/ROUTER_builder"
            manifest = json.loads((outdir / "builder_raw/manifesto_execucao.json").read_text())
            self.assertEqual(manifest["genein_builder"], adapter.EXPECTED_VERSION)
            self.assertEqual(manifest["comando"].split()[:2], ["genein-builder", "run"])
            self.assertIn("-t 2", manifest["comando"])
            provenance = (outdir / "builder_provenance.env").read_text(encoding="utf-8")
            self.assertIn(f'BUILDER_VERSION="{adapter.EXPECTED_VERSION}"', provenance)
            self.assertIn('BUILDER_STATUS="OK"', provenance)
            published = (outdir / "contigs.fasta").read_text(encoding="utf-8")
            self.assertIn("|tool=genein-builder", published)
            self.assertGreater(published.count(">"), 0)


if __name__ == "__main__":
    unittest.main()
