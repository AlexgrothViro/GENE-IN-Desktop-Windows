# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from scripts.dashboard import jobs


def test_partial_snapshot_copies_qc_byte_for_byte(tmp_path):
    work = tmp_path / 'work'
    qc = work / 'results/qc/SAMPLE_fastp.json'
    qc.parent.mkdir(parents=True)
    qc.write_bytes(b'{"reads":100}\n')
    contigs = work / 'data/assemblies/SAMPLE_assembly/contigs.fa'
    contigs.parent.mkdir(parents=True)
    contigs.write_bytes(b'>contig\nACGT\n')
    with patch.object(jobs, 'get_runs_dir', return_value=tmp_path / 'runs'):
        result = jobs.snapshot_run_artifacts({'run_id': 'failed-run-00001', 'sample': 'SAMPLE', 'status': 'failed', 'partial': True, 'work_root': str(work)})
    assert (Path(result) / 'qc.json').read_bytes() == qc.read_bytes()
    assert (Path(result) / 'assembly_contigs.fa').read_bytes() == contigs.read_bytes()


def test_execution_receipt_is_snapshotted_and_listed_only_when_present(tmp_path):
    work = tmp_path / 'work'
    receipt = work / 'results/reports/SAMPLE_execution.json'
    receipt.parent.mkdir(parents=True)
    receipt.write_bytes(b'{"status":"completed"}\n')
    metadata = {'sample': 'SAMPLE', 'work_root': str(work)}

    with patch.object(jobs, 'get_runs_dir', return_value=tmp_path / 'runs'):
        current = Path(jobs.snapshot_run_artifacts(
            {**metadata, 'run_id': 'current-run-00001'}
        ))
        stored = jobs.resolve_history_file(current.name, 'execution_receipt')
        assert stored is not None
        assert jobs.history_artifact_paths(current)['run_execution_receipt'] == stored.name
        assert stored.read_bytes() == receipt.read_bytes()
        manifest = json.loads((current / 'manifest.json').read_text(encoding='utf-8'))
        assert manifest['artifacts'][stored.name]['sha256'] == hashlib.sha256(
            receipt.read_bytes()
        ).hexdigest()

        receipt.unlink()
        older = Path(jobs.snapshot_run_artifacts(
            {**metadata, 'run_id': 'older-run-00001'}
        ))
        assert 'run_execution_receipt' not in jobs.history_artifact_paths(older)
        assert jobs.resolve_history_file(older.name, 'execution_receipt') is None
