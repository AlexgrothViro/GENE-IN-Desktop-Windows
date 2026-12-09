# SPDX-License-Identifier: GPL-3.0-or-later
"""The Desktop engine has its own version (2.1.0+desktop.0.2.0) and keeps the frozen Evidence contract."""
import json
import unittest
from pathlib import Path

import tomllib


ROOT = Path(__file__).resolve().parents[2]


class SoftwareVersionTests(unittest.TestCase):
    def test_distribution_is_2_1_0_and_the_evidence_contract_stays_locked(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8")
        self.assertEqual(version, "2.0.0-alpha.2\n")
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        release = json.loads((ROOT / "RELEASE.json").read_text(encoding="utf-8"))
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertEqual(project["project"]["version"], "2.1.0+desktop.0.2.0")
        self.assertEqual(release["software_version"], "2.1.0+desktop.0.2.0")
        self.assertEqual(release["evidence_contract"], "2.0.0-alpha.2")
        self.assertEqual(release["closure_commit"], "42a2c135666337b025b9cd1cdde5b8ae208831f6")
        self.assertNotIn("53af26ba", json.dumps(release))
        self.assertNotIn("53af26ba", (ROOT / "docs/citacao.md").read_text(encoding="utf-8"))
        self.assertNotIn("fb2f57a", json.dumps(release))
        self.assertNotIn("base_commit", release)
        self.assertEqual(release["integration_base_commit"], "96f0932884ae2e8ebe6b580b0c33fbaffc048266")
        citation_guide = (ROOT / "docs/citacao.md").read_text(encoding="utf-8")
        self.assertNotIn("fb2f57a", citation_guide)
        self.assertEqual(release["candidate_version"], "2.0.0rc1")
        self.assertIn("`build_identity.desktop`", citation_guide)
        self.assertIn("`build_identity.engine`", citation_guide)
        self.assertIn("version: 0.2.0\n", citation)
        self.assertIn("version: 2.1.0\n", citation)  # the engine it builds on, in references

    def test_user_docs_no_longer_claim_an_unmerged_memory_pr(self):
        banned = (
            "PR sem merge",
            "proposta sem merge",
            "does not merge it into main",
            "não representa merge na main",
            "não significa incorporá-la à main",
        )
        for relative in ("README.md", "README.en.md", "RELEASE.json"):
            text = (ROOT / relative).read_text(encoding="utf-8")
            for phrase in banned:
                self.assertNotIn(phrase, text, relative)


if __name__ == "__main__":
    unittest.main()
