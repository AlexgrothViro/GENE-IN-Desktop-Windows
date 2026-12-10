# SPDX-License-Identifier: GPL-3.0-or-later
"""Consultas cujo nome contém "|" (as do Gene-In Builder) não derrubam a classificação.

O adaptador do Builder nomeia as consultas como
``builder|class=contig|source_id=contig_1|len=...``, e ``build_loci.py`` junta os
intervalos de cada consulta com "|". A leitura dos intervalos não pode cortar o
nome da consulta nesse separador (achado C-8 da madrugada de 10/12/2026).
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "evidence"))

from classify_sample import _dominant_status, _query_coverage

BUILDER_LONG = "builder|class=contig|source_id=contig_1|len=420|faixa=contig|restricao=none|k=21|tool=genein-builder"
BUILDER_SHORT = "builder|class=fragment|source_id=frag_7|len=80|faixa=50-199|restricao=none|k=21|tool=genein-builder"
ILLUMINA_READ = "M01234:12:000000000-ABCDE:1:1101:15589:1331"


class QueryIdsWithPipeTests(unittest.TestCase):
    def test_builder_query_names_are_kept_whole(self):
        locus = {"query_intervals": f"{BUILDER_LONG}:1-400|{BUILDER_SHORT}:5-60"}
        self.assertEqual(_query_coverage(locus), {BUILDER_LONG: 400, BUILDER_SHORT: 56})

    def test_dominant_status_with_builder_names(self):
        locus = {"query_intervals": f"{BUILDER_SHORT}:5-60|{BUILDER_LONG}:1-400"}
        status = _dominant_status(locus, [BUILDER_SHORT, BUILDER_LONG], ["REVIEW", "DETECTED_CANDIDATE"])
        self.assertEqual(status, "DETECTED_CANDIDATE")

    def test_read_names_with_colons_and_several_intervals(self):
        locus = {"query_intervals": f"{ILLUMINA_READ}:1-20;31-50|plain:1-10"}
        self.assertEqual(_query_coverage(locus), {ILLUMINA_READ: 40, "plain": 10})

    def test_empty_intervals(self):
        self.assertEqual(_query_coverage({"query_intervals": ""}), {})
        self.assertEqual(_query_coverage({}), {})


if __name__ == "__main__":
    unittest.main()
