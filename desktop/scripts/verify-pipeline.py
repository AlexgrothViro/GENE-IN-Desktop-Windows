# SPDX-License-Identifier: GPL-3.0-or-later
"""Real locked-tool regression: canonical fixture and public CLI, not clinical validation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = Path(sys.argv[1]).resolve()
ARTIFACTS.mkdir(parents=True, exist_ok=False)
env = dict(os.environ, GENEIN_TEST_ARTIFACT_ROOT=str(ARTIFACTS),
           GENEIN_CONFIG_FILE=str(ARTIFACTS/'user-config/picornavirus.env'),
           HOST_FILTER_ENABLED='false', PYTHONDONTWRITEBYTECODE='1')
(ARTIFACTS/'user-config').mkdir()
records = []


def execute(name, command):
    started = time.monotonic()
    with (ARTIFACTS/(name+'.log')).open('w') as log:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=log,
                                stderr=subprocess.STDOUT, timeout=1200)
    records.append({'name': name, 'command': command, 'exit_code': result.returncode,
                    'elapsed_seconds': time.monotonic()-started})
    (ARTIFACTS/'commands.json').write_text(json.dumps(records, indent=2)+'\n')
    if result.returncode:
        print((ARTIFACTS/(name+'.log')).read_text(errors='replace')[-12000:])
        raise SystemExit(f'{name} failed with {result.returncode}; SKIP is not a pass')


execute('canonical', ['bash', 'scripts/tests/test_pipeline_e2e_canonical.sh'])
fixtures = list(ARTIFACTS.glob('genein-e4-e2e.*'))
assert len(fixtures) == 1, fixtures
fixture = fixtures[0]
summary = []
# Amostras avulsas: sem controle negativo aprovado, a positiva fica em revisão (2.1.0).
for suffix, expected in [('R', 'CANDIDATES_FOR_REVIEW'), ('N', 'NO_EVIDENCE_RECOVERED')]:
    sample = 'e4canon'+suffix
    run_id = 'desktop017cli'+suffix
    output = ARTIFACTS/('public-cli-'+suffix)
    command = [sys.executable, '-m', 'genein', 'run', '--sample', sample,
               '--r1', str(fixture/'fastq'/f'{sample}_R1.fastq.gz'),
               '--r2', str(fixture/'fastq'/f'{sample}_R2.fastq.gz'),
               '--blast-db', str(fixture/'blastdb/e4target'), '--output-root', str(output),
               '--run-id', run_id, '--threads', '2', '--assembler', 'spades',
               '--analysis-profile', 'default', '--spades-params=-m 4 --phred-offset 33',
               '--evidence-v2']
    execute('public-cli-'+suffix, command)
    evidence_dir = output/'results/evidence/runs'/run_id
    receipt = json.loads((output/'execution.json').read_text())
    evidence = json.loads((evidence_dir/'sample_evidence.json').read_text())
    success = json.loads((evidence_dir/'SUCCESS.json').read_text())
    assert receipt['status'] == 'completed' and receipt['exit_code'] == 0, receipt
    assert evidence['analysis_outcome'] == expected, evidence
    assert bool(evidence['candidates']) == (suffix == 'R'), evidence
    for filename, field in [('sample_evidence.json', 'sample_evidence_sha256'),
                            ('artifact_manifest.json', 'artifact_manifest_sha256')]:
        assert success[field] == hashlib.sha256((evidence_dir/filename).read_bytes()).hexdigest(), filename
    summary.append({'sample': sample, 'outcome': expected, 'run_id': run_id,
                    'success_hashes': 'PASS', 'candidates': len(evidence['candidates'])})
(ARTIFACTS/'RESULT.json').write_text(json.dumps({'status': 'PASS', 'scope': 'synthetic software regression',
                                              'clinical_validation': False, 'public_cli': summary}, indent=2)+'\n')
print(json.dumps(summary, indent=2))
