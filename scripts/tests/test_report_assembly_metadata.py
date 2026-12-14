# SPDX-License-Identifier: GPL-3.0-or-later
"""Com --contigs, o laudo nomeia a montagem externa em vez de "desconhecido".

Os contigs fornecidos ficam fora da pasta canônica da montagem, então o metadado
(`assembly_metadata.env`) não está ao lado deles. O chamador informa o caminho com
`--assembly-metadata`; sem isso o laudo dizia "Montador utilizado: desconhecido".
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


def _render(tmp: Path, extra: list[str]) -> str:
    contigs, blast, out = tmp / "externo" / "contigs.fa", tmp / "hits.tsv", tmp / "summary.md"
    contigs.parent.mkdir(parents=True, exist_ok=True)
    contigs.write_text(">c1\n" + "ACGT" * 60 + "\n", encoding="utf-8")
    blast.write_text("", encoding="utf-8")
    subprocess.run(
        ["bash", str(ROOT / "scripts/pipeline/report_minimal.sh"), "--sample", "s1",
         "--contigs", str(contigs), "--blast", str(blast), "--out", str(out), *extra],
        check=True, capture_output=True,
    )
    return out.read_text(encoding="utf-8")


class ReportAssemblyMetadataTest(unittest.TestCase):
    def test_provided_contigs_are_named_as_external_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            metadata = tmp / "canonica" / "assembly_metadata.env"
            metadata.parent.mkdir(parents=True, exist_ok=True)
            metadata.write_text(
                'ASSEMBLER_REQUESTED="provided"\nASSEMBLER_USED="provided"\n'
                'ASSEMBLY_FALLBACK=0\nASSEMBLY_FAILURE_TYPE="NONE"\nINPUT_MODE="CONTIGS"\n',
                encoding="utf-8",
            )
            report = _render(tmp, ["--assembly-metadata", str(metadata)])
            self.assertIn("- Montador requisitado: contigs fornecidos (--contigs)", report)
            self.assertIn("- Montador utilizado: montagem externa, feita fora do Gene-In", report)
            self.assertNotIn("Montador utilizado: desconhecido", report)

    def test_metadata_beside_the_contigs_is_still_read(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            (tmp / "externo").mkdir(parents=True, exist_ok=True)
            (tmp / "externo" / "assembly_metadata.env").write_text(
                'ASSEMBLER_REQUESTED="spades"\nASSEMBLER_USED="spades"\n', encoding="utf-8")
            report = _render(tmp, [])
            self.assertIn("- Montador utilizado: spades", report)

    def test_builder_import_is_named_with_its_version(self):
        """O laudo nomeia o Builder como o log, em vez do rótulo cru `builder:<versão>`."""
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            (tmp / "externo").mkdir(parents=True, exist_ok=True)
            (tmp / "externo" / "assembly_metadata.env").write_text(
                'ASSEMBLER_REQUESTED="builder"\nASSEMBLER_USED="builder:1.1.2"\n', encoding="utf-8")
            report = _render(tmp, [])
            self.assertIn("- Montador requisitado: Gene-In Builder (saída importada)", report)
            self.assertIn("- Montador utilizado: Gene-In Builder 1.1.2 (saída importada)", report)
            self.assertNotIn("builder:1.1.2", report)


if __name__ == "__main__":
    unittest.main()
