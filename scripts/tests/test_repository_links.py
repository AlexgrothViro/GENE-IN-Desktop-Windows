# SPDX-License-Identifier: GPL-3.0-or-later
"""Check release documentation for links to internal project repositories."""
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]


class RepositoryLinkTests(unittest.TestCase):
    def test_candidate_docs_do_not_expose_internal_repository_links(self):
        release = json.loads((ROOT / "RELEASE.json").read_text(encoding="utf-8"))
        repository = urlsplit(release["repository"])
        owner, _ = repository.path.strip("/").split("/", 1)
        internal_link = re.compile(rf"{re.escape(repository.netloc)}/{re.escape(owner)}/", re.IGNORECASE)
        for relative in (
            "README.md", "README.en.md", "CHANGELOG.md", "CITATION.cff",
            "docs/COMECAR.md", "docs/README.md", "docs/citacao.md", "docs/repositorios-e-historico.md",
        ):
            with self.subTest(path=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertFalse(bool(internal_link.search(text)), "Link interno na documentação da candidata")

    def test_historical_repository_names_remain_documented(self):
        names = (
            "GENE_IN-ALPHA", "Gene-in-Alpha-pre-release", "Gene-in-Alpha-2",
            "Gene-In-Limitado", "Gene-in-private", "Gene-In", "Gene-In_1.1", "Gene-In_1.0",
        )
        history = (ROOT / "docs/repositorios-e-historico.md").read_text(encoding="utf-8")
        for name in names:
            self.assertIn(f"`{name}`", history)
        warning = (ROOT / "scripts/ops/check_env.sh").read_text(encoding="utf-8")
        self.assertIn("install_linux.sh", warning)
        self.assertIn("bundle/install_wsl.sh não usam rsync", warning)
        self.assertNotIn('[[ "$cmd" == "rsync" && -n "${GENEIN_WORK_ROOT:-}" ]]', warning)

    def test_distributed_docs_omit_backstage_notes(self):
        phrases = (
            "reteste b3",
            "nota interna de bastidor",
            "auditoria",
            "EVIDENCIAS_LANCAMENTO_20OUT_2026",
        )
        paths = [ROOT / "README.md", ROOT / "README.en.md", ROOT / "CHANGELOG.md"]
        for path in (ROOT / "docs").rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(ROOT).as_posix()
            if relative.startswith("docs/desenvolvimento/"):
                continue
            paths.append(path)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for phrase in phrases:
                self.assertNotIn(phrase, text, f"{path.relative_to(ROOT)}: {phrase}")


if __name__ == "__main__":
    unittest.main()
