# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def test_provenance_distinguishes_no_search_no_hits_and_hits(tmp_path):
    routing = tmp_path / 'routing.json'
    routing.write_text(json.dumps({'assignments': [{'length': 20, 'profiles': ['short']}]}))
    blast = tmp_path / 'short.tsv'
    blast.write_text('')
    out = tmp_path / 'provenance.json'
    command = [sys.executable, str(ROOT / 'scripts/evidence/write_provenance.py'),
               '--out', str(out), '--config', str(ROOT / 'config/evidence_profiles.json')]
    subprocess.run(command, check=True, capture_output=True)
    values = json.loads(out.read_text())['parameters']
    assert values['supplement_short_search_state'] == 'not_run'
    assert values['supplement_short_search_query_count'] == 'NA'
    command += ['--artifact', 'supplement_blast_routing=' + str(routing),
                '--artifact', 'blast_blastn-short_fixture=' + str(blast)]
    subprocess.run(command, check=True, capture_output=True)
    values = json.loads(out.read_text())['parameters']
    assert values['supplement_short_search_state'] == 'executed_no_hits'
    assert values['supplement_short_search_executed'] == 'true'
    assert values['supplement_short_search_raw_hit_rows'] == '0'
    blast.write_text('query\tref\t100\n')
    subprocess.run(command, check=True, capture_output=True)
    values = json.loads(out.read_text())['parameters']
    assert values['supplement_short_search_state'] == 'executed_with_hits'
    assert values['supplement_short_search_raw_hit_rows'] == '1'
