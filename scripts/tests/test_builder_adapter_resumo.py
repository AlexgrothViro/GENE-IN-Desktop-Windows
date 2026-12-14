# SPDX-License-Identifier: GPL-3.0-or-later
"""resumo.json do Gene-In Builder 1.x: ausente, corrompido ou incoerente é recusado.

Regressão do achado #5 do parecer de 10/12/2026: o adaptador publicava a saída
(rc=0) com resumo.json ausente ou corrompido, enquanto o importador do Motor
(import_builder_output.py) a recusava.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ADAPTER = ROOT / "scripts/pipeline/assemblers/builder_adapter.py"
SPEC = importlib.util.spec_from_file_location("builder_adapter_resumo", ADAPTER)
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)

# Builder 1.x simulado: -1/-2/-o, manifesto concluído e resumo.json conforme MOCK_RESUMO.
MOCK = """#!{python}
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
version = os.environ.get("MOCK_VERSION", "1.1.0")
if args == ["--version"]:
    print("genein-builder " + version)
    raise SystemExit(0)
saida = Path(args[args.index("-o") + 1])
saida.mkdir(parents=True)
frag = saida / "fragmentos"
frag.mkdir()
head = "fragmento\\tcomprimento\\tcobertura_kmers\\tfaixa"
(saida / "contigs.fasta").write_text(">contig_1\\n" + "A" * 240 + "\\n")
(frag / "fragmentos.fasta").write_text(">contig_1\\n" + "A" * 240 + "\\n>contig_2\\n" + "T" * 60 + "\\n")
(frag / "fragmentos.tsv").write_text(head + "\\ncontig_1\\t240\\t6\\t>=200\\ncontig_2\\t60\\t4\\t50-199\\n")
(frag / "fragmentos_restritos.fasta").write_text(">restrito_1\\n" + "C" * 36 + "\\n")
(frag / "fragmentos_restritos.tsv").write_text(
    head + "\\trestricao\\nrestrito_1\\t36\\t2\\t31-49\\tESPECIFICIDADE_NAO_VALIDADA\\n")
(saida / "manifesto_execucao.json").write_text(json.dumps(
    {{"genein_builder": version, "estado": "concluido", "status": "ok", "commit": "sem git"}}))
resumo = {{"versao": version, "status": "ok",
          "contigs": {{"total": 1}}, "fragmentos": {{"total": 2}}, "contigs_restritos": {{"total": 1}},
          "leituras": {{"pares_nao_montados": 0}}}}
mode = os.environ.get("MOCK_RESUMO", "ok")
if mode == "missing":
    raise SystemExit(0)
if mode == "corrupt":
    (saida / "resumo.json").write_text('{{"versao": "1.1')
    raise SystemExit(0)
if mode == "list":
    resumo = [resumo]
elif mode == "version":
    resumo["versao"] = "1.0.2"
elif mode == "status":
    resumo["status"] = "so_fragmentos"
elif mode == "contigs":
    resumo["contigs"]["total"] = 7
elif mode == "fragmentos":
    resumo["fragmentos"]["total"] = 9
elif mode == "restritos":
    resumo["contigs_restritos"]["total"] = 0
elif mode == "sem_leituras":
    del resumo["leituras"]
elif mode == "leituras_texto":
    resumo["leituras"]["pares_nao_montados"] = "0"
elif mode == "nao_montadas":
    resumo["leituras"]["pares_nao_montados"] = 3
(saida / "resumo.json").write_text(json.dumps(resumo))
"""


class BuilderResumoTests(unittest.TestCase):
    def run_mock(self, root: Path, mode: str, version: str = "1.1.0"):
        mock = root / "genein-builder"
        mock.write_text(MOCK.format(python=sys.executable), encoding="utf-8")
        mock.chmod(mock.stat().st_mode | stat.S_IEXEC)
        outdir = root / "published"
        env = {"GENEIN_BUILDER_BIN": str(mock), "MOCK_RESUMO": mode, "MOCK_VERSION": version,
               adapter.INCLUDE_RESTRICTED_ENV: ""}
        with patch.dict(os.environ, env), contextlib.redirect_stderr(io.StringIO()) as err, \
                contextlib.redirect_stdout(io.StringIO()):
            code = adapter.run_builder(outdir=outdir, read1=root / "R1.fq.gz", read2=root / "R2.fq.gz")
        return code, outdir, err.getvalue()

    def test_coherent_resumo_is_published(self):
        for version in ("1.1.0", "1.0.2", "1.1.1", "1.1.2"):
            with self.subTest(version=version), TemporaryDirectory() as tmp:
                code, outdir, stderr = self.run_mock(Path(tmp), "ok", version)
                self.assertEqual(code, 0, stderr)
                provenance = (outdir / "builder_provenance.env").read_text(encoding="utf-8")
                self.assertIn('BUILDER_STATUS="OK"', provenance)
                self.assertIn(f'BUILDER_VERSION="{version}"', provenance)

    def test_missing_corrupt_or_incoherent_resumo_is_refused(self):
        expectations = {
            "missing": "resumo.json ausente",
            "corrupt": "resumo.json corrompido",
            "list": "resumo.json corrompido",
            "version": "versão",
            "status": "status",
            "contigs": "contigs",
            "fragmentos": "fragmentos",
            "restritos": "restritos",
            "sem_leituras": "pares_nao_montados",
            "leituras_texto": "pares_nao_montados",
            "nao_montadas": "pares não montados",
        }
        for mode, fragment in expectations.items():
            with self.subTest(mode=mode), TemporaryDirectory() as tmp:
                code, outdir, stderr = self.run_mock(Path(tmp), mode)
                self.assertNotEqual(code, 0)
                self.assertIn(fragment, stderr)
                self.assertNotIn("Traceback", stderr)
                self.assertFalse((outdir / "contigs.fasta").exists())
                provenance = (outdir / "builder_provenance.env").read_text(encoding="utf-8")
                self.assertIn('BUILDER_STATUS="FAILED"', provenance)

    def test_convert_with_modern_manifest_also_checks_resumo(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            code, outdir, _ = self.run_mock(root, "ok")
            self.assertEqual(code, 0)
            raw = outdir / "builder_raw"
            args = ["convert", "--contigs", str(raw / "contigs.fasta"), "--fragment-dir", str(raw / "fragmentos"),
                    "--manifest", str(raw / "manifesto_execucao.json"),
                    "--out", str(root / "out.fa"), "--provenance", str(root / "prov.env")]
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(adapter.main(args), 0)
            (raw / "resumo.json").unlink()
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertNotEqual(adapter.main(args), 0)
            self.assertIn("resumo.json ausente", err.getvalue())


if __name__ == "__main__":
    unittest.main()
