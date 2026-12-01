# SPDX-License-Identifier: GPL-3.0-or-later
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'evidence'))
from aggregate_hsps import canonical_subject_id, parse_blast_line, aggregate


class NCBIIdentityTests(unittest.TestCase):
    def test_standard_wrappers_preserve_accession_version_and_original_blast(self):
        for subject in ('ref|NC_001422.1|', 'gi|123|ref|NC_001422.1|', 'gb|AB123456.2|'):
            raw = '\t'.join(['query',subject,'100','100','0','0','1','100','1','100','1e-30','200','100','5386','100','0'])
            hit = parse_blast_line(raw, 'synthetic.tsv', 1, 'blastn')
            self.assertEqual(hit['sseqid'], subject.split('|')[-2])
            self.assertEqual(hit['raw_fields'][1], subject)
            self.assertEqual(hit['bitscore'], 200)
            self.assertEqual(hit['slen'], 5386)
            rows = aggregate([hit], {}, {hit['sseqid']: {'category':'TARGET_VIRUS','taxon':'test','segment':'unsegmented'}})
            self.assertEqual(rows[0]['category'], 'TARGET_VIRUS')
            self.assertEqual(rows[0]['sseqid'], hit['sseqid'])

    def test_custom_pipe_identifiers_are_not_guessed(self):
        for value in ('target_ref', 'custom|sequence|', 'NC_001422.1', 'ref|a|other'):
            self.assertEqual(canonical_subject_id(value), value)
