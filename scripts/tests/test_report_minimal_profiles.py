# SPDX-License-Identifier: GPL-3.0-or-later
"""O relatório mínimo não chama de "executados" os perfis só selecionados (paridade com o Desktop).

O manifesto do perfil de busca registra a seleção; o braço curto ou o resgate podem não ter
executado (por exemplo, sem consultas). Mesmo texto do Desktop.
"""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class MinimalReportProfilesTest(unittest.TestCase):
    def test_selected_profiles_are_not_called_executed(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            contigs, blast, out = tmp / "contigs.fa", tmp / "hits.tsv", tmp / "summary.md"
            contigs.write_text(">c1\n" + "ACGT" * 60 + "\n", encoding="utf-8")
            blast.write_text("", encoding="utf-8")
            manifest = tmp / "search_profile.json"
            manifest.write_text(json.dumps({"identity": "search-profile:A+C", "selected": "A,C", "requested": "A,C",
                                            "profiles": {"A": {"active": True}, "C": {"active": True}}}),
                                encoding="utf-8")
            subprocess.run(["bash", str(ROOT / "scripts/pipeline/report_minimal.sh"), "--sample", "s1",
                            "--contigs", str(contigs), "--blast", str(blast), "--out", str(out),
                            "--search-profile", str(manifest)], check=True, capture_output=True)
            report = out.read_text(encoding="utf-8")
            self.assertNotIn("Perfis executados", report)
            self.assertIn("- **Perfis selecionados no manifesto:** A,C", report)
            self.assertIn("Seleção no manifesto não significa que o braço curto ou o resgate tenham executado.", report)


if __name__ == "__main__":
    unittest.main()
