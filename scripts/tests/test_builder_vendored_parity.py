# SPDX-License-Identifier: GPL-3.0-or-later
"""Cópia embutida do Gene-In Builder igual, byte a byte, ao `git archive` do commit fixado.

Regra de inclusão (a mesma da `b4baf1c`): do `git archive <commit>` do Builder entram só os arquivos
de topo listados em INCLUDED_TOP e tudo em `src/`; o resto (testes, exemplos, docs, instalar.sh,
CI) fica fora. `COMMIT` é o único arquivo próprio do Desktop e guarda o commit completo.
O `git archive` já respeita o `.gitattributes` (export-ignore) do Builder.

Opt-in: precisa de um clone do Builder em GENEIN_BUILDER_SOURCE_REPO.
"""
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tarfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
VENDORED = ROOT / "third_party" / "genein-builder"
INCLUDED_TOP = {"CHANGELOG.md", "LICENSE", "MANIFEST.in", "README.md", "pyproject.toml"}
SPEC = importlib.util.spec_from_file_location(
    "builder_adapter_parity", ROOT / "scripts/pipeline/assemblers/builder_adapter.py")
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


def included(name: str) -> bool:
    return name in INCLUDED_TOP or name.startswith("src/")


@unittest.skipUnless(os.environ.get("GENEIN_BUILDER_SOURCE_REPO"), "clone do Builder não indicado")
class VendoredBuilderParityTest(unittest.TestCase):
    def test_vendored_copy_is_the_archive_of_the_pinned_commit(self):
        commit = (VENDORED / "COMMIT").read_text(encoding="utf-8").strip()
        self.assertEqual(commit, adapter.PINNED_BUILDER_COMMIT)
        archive = subprocess.run(
            ["git", "-C", os.environ["GENEIN_BUILDER_SOURCE_REPO"], "archive", "--format=tar", commit],
            check=True, capture_output=True).stdout
        expected = {}
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                if member.isfile() and included(member.name):
                    expected[member.name] = tar.extractfile(member).read()
        present = {path.relative_to(VENDORED).as_posix(): path.read_bytes()
                   for path in VENDORED.rglob("*") if path.is_file()}
        present.pop("COMMIT")
        self.assertEqual(sorted(present), sorted(expected))
        different = [name for name in expected if present[name] != expected[name]]
        self.assertEqual(different, [])


if __name__ == "__main__":
    unittest.main()
