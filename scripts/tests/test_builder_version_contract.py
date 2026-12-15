# SPDX-License-Identifier: GPL-3.0-or-later
"""Versões do Gene-In Builder aceitas: uma fonte só, adaptador e coletor de consultas.

Regressão do bloqueador #1 do parecer de 10/12/2026: o coletor mantinha a
própria lista ({1.0.1, 1.0.0, 3.0.0b1}) e recusava o manifesto do Builder
embutido (1.1.0) depois do BLAST, em toda análise --evidence-v2 com o Builder.
"""
import gzip
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
COLLECTOR = ROOT / "scripts/pipeline/collect_candidate_queries.py"
ADAPTER = ROOT / "scripts/pipeline/assemblers/builder_adapter.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


collector = _load("collector_versions", COLLECTOR)
adapter = _load("adapter_versions", ADAPTER)

ACCEPTED = ("1.0.0", "1.0.1", "1.0.2", "1.1.0", "1.1.1", "1.1.2", "3.0.0b1")


def builder_run(base: Path, version: str, *, restricted: bool = True) -> Path:
    """Saída concluída do Builder com o que o coletor lê (contrato 1.x)."""
    (base / "fragmentos").mkdir(parents=True, exist_ok=True)
    if restricted:
        (base / "fragmentos/fragmentos_restritos.fasta").write_text(">r\n" + "CAGT" * 8 + "\n")
    for mate in (1, 2):
        with gzip.open(base / f"nao_montadas_R{mate}.fq.gz", "wt") as handle:
            handle.write(f"@pair/{mate}\n{'AC' * 75}\n+\n{'I' * 150}\n")
    manifest = base / "manifesto_execucao.json"
    manifest.write_text(json.dumps({"genein_builder": version, "estado": "concluido", "status": "ok"}))
    return manifest


class BuilderVersionContractTests(unittest.TestCase):
    def test_collector_accepts_every_version_the_adapter_accepts(self):
        with tempfile.TemporaryDirectory() as directory:
            for version in ("1.1.0", "1.0.2", "1.1.1", "1.1.2", *ACCEPTED):
                with self.subTest(version=version):
                    extra = collector.builder_inputs(builder_run(Path(directory) / version, version))
                    self.assertEqual(len(extra["unassembled_fastqs"]), 2)

    def test_one_source_of_truth_for_accepted_versions(self):
        self.assertEqual(set(adapter.MODERN_VERSIONS), set(ACCEPTED))
        self.assertEqual(set(collector.BUILDER_VERSIONS), set(adapter.MODERN_VERSIONS))
        # The collector must not keep its own literal list again.
        source = COLLECTOR.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r'"\d+\.\d+\.\d+(?:b\d+)?"', source),
                          "collect_candidate_queries.py voltou a ter versões do Builder escritas à mão")

    def test_expected_version_is_the_vendored_builder(self):
        init = (ROOT / "third_party/genein-builder/src/genein_builder/__init__.py").read_text(encoding="utf-8")
        vendored = re.search(r'__version__\s*=\s*"([^"]+)"', init).group(1)
        self.assertEqual(adapter.EXPECTED_VERSION, vendored)
        self.assertIn(vendored, adapter.MODERN_VERSIONS)

    def test_unknown_version_is_refused_with_a_clear_message(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = builder_run(Path(directory), "9.9.9")
            with self.assertRaises(ValueError) as caught:
                collector.builder_inputs(manifest)
            message = str(caught.exception)
            self.assertIn("9.9.9", message)
            self.assertIn("Gene-In Builder", message)
            for version in ACCEPTED:
                self.assertIn(version, message)

    def test_cli_with_the_vendored_builder_manifest_succeeds(self):
        """Reproduz a chamada de sample_steps.sh (--builder-manifest) que falhava com exit=1."""
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            contigs = base / "contigs.fasta"
            contigs.write_text(">builder|class=contig|source_id=c\n" + "ACGT" * 60 + "\n")
            for version in ("1.1.0", "1.0.2", "1.1.1", "1.1.2"):
                with self.subTest(version=version):
                    manifest = builder_run(base / version, version)
                    result = subprocess.run(
                        [sys.executable, str(COLLECTOR), "--contigs", str(contigs),
                         "--builder-manifest", str(manifest),
                         "--out", str(base / f"{version}.fa"), "--manifest", str(base / f"{version}.json")],
                        capture_output=True, text=True, env={**os.environ, collector.INCLUDE_RESTRICTED_ENV: ""},
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def test_restricted_fasta_only_required_when_ingestion_is_on(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = builder_run(Path(directory), "1.1.0", restricted=False)
            with mock.patch.dict(os.environ, {collector.INCLUDE_RESTRICTED_ENV: ""}):
                extra = collector.builder_inputs(manifest)
            self.assertIsNone(extra["restricted_fasta"])
            with mock.patch.dict(os.environ, {collector.INCLUDE_RESTRICTED_ENV: "1"}):
                with self.assertRaisesRegex(ValueError, "fragmentos_restritos"):
                    collector.builder_inputs(manifest)


if __name__ == "__main__":
    unittest.main()
