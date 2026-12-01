# SPDX-License-Identifier: GPL-3.0-or-later
"""Real BLAST hit-set equivalence against the frozen b2 router, including provenance."""
from collections import Counter
import csv
import gzip
import importlib.machinery
import importlib.util
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/evidence'))
import blast_router as current
from activation_policy import load_public_activation_policy


@pytest.mark.parametrize('block_size,repeats', [(3, 3), (256, 50)])
def test_short_blocks_match_b2_bytes(tmp_path, monkeypatch, block_size, repeats):
    if not shutil.which('blastn'):
        pytest.skip('BLAST real ausente')
    loader = importlib.machinery.SourceFileLoader('b2_router', str(ROOT / 'scripts/tests/fixtures/b2_blast_router.py.txt'))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    old = importlib.util.module_from_spec(spec)
    loader.exec_module(old)
    rng = random.Random(20261009)
    sequence = ''.join(rng.choice('ACGT') for _ in range(800))
    db = tmp_path / 'panel'
    fasta = tmp_path / 'db.fa'
    fasta.write_text(f'>a\n{sequence}\n>b\n{sequence}\n')
    subprocess.run(['makeblastdb', '-in', str(fasta), '-out', str(db), '-dbtype', 'nucl'], check=True, capture_output=True)
    query = tmp_path / 'queries.fa'
    query.write_text(''.join(f'>q{i}\n{sequence[i % 300:i % 300+n]}\n' for i, n in enumerate([20, 29, 30, 39, 40, 59, 60, 99, 100, 101, 200] * repeats)) + '>nohit\nNNNNNNNNNNNNNNNNNNNN\n')
    config = load_public_activation_policy(str(ROOT/'config/evidence_activation.json'), profiles_path=str(ROOT/'config/evidence_profiles.json'))['thresholds']
    monkeypatch.setattr(current, 'SHORT_QUERY_BLOCK_SIZE', block_size)
    for recover in (False, True):
        for threads in (1, 2):
            outputs = [tmp_path / name for name in ('short.tsv', 'conventional.tsv', 'combined.tsv')]
            before_meta = old.run_router(str(query), str(db), config, threads, *outputs, recover)
            before = [p.read_bytes() for p in outputs]
            before_raw = tmp_path / 'before.tsv'
            before_candidates = tmp_path / 'before_candidates.tsv'
            shutil.copyfile(outputs[2], before_raw)
            subprocess.run([
                sys.executable, str(ROOT / 'scripts/pipeline/filter_rescue_reads.py'),
                '--blast-raw', str(before_raw), '--out-tsv', str(before_candidates),
            ], check=True, capture_output=True, text=True)
            after_meta = current.run_router(str(query), str(db), config, threads, *outputs, recover)
            after = [p.read_bytes() for p in outputs]
            after_candidates = tmp_path / 'after_candidates.tsv'
            subprocess.run([
                sys.executable, str(ROOT / 'scripts/pipeline/filter_rescue_reads.py'),
                '--blast-raw', str(outputs[2]), '--out-tsv', str(after_candidates),
            ], check=True, capture_output=True, text=True)
            # Current router sorts independent queries lexically for bounded
            # streaming aggregation. Search parameters and the BLAST hit
            # multiset remain identical to the frozen router.
            assert [Counter(data.splitlines()) for data in before] == [
                Counter(data.splitlines()) for data in after
            ]
            for data in after[:2]:
                query_ids = [line.split(b"\t", 1)[0] for line in data.splitlines()]
                assert query_ids == sorted(query_ids)
            assert before_meta == after_meta
            with before_candidates.open(encoding='utf-8') as old_file, after_candidates.open(encoding='utf-8') as new_file:
                old_hits = {row['qseqid']: row for row in csv.DictReader(old_file, delimiter='\t')}
                new_hits = {row['qseqid']: row for row in csv.DictReader(new_file, delimiter='\t')}
            assert old_hits == new_hits


def test_compressed_profiles_match_plain_profiles(tmp_path, monkeypatch):
    if not shutil.which('blastn'):
        pytest.skip('BLAST real ausente')
    rng = random.Random(20261111)
    sequence = ''.join(rng.choice('ACGT') for _ in range(900))
    fasta = tmp_path / 'db.fa'
    fasta.write_text(f'>reference\n{sequence}\n')
    db = tmp_path / 'panel'
    subprocess.run(['makeblastdb', '-in', str(fasta), '-out', str(db), '-dbtype', 'nucl'], check=True, capture_output=True)
    query = tmp_path / 'queries.fa'
    query.write_text(''.join(
        f'>q{length}\n{sequence[120:120 + length]}\n' for length in (25, 35, 100, 200)
    ))
    config = load_public_activation_policy(
        str(ROOT / 'config/evidence_activation.json'),
        profiles_path=str(ROOT / 'config/evidence_profiles.json'),
    )['thresholds']
    monkeypatch.setattr(current, 'SHORT_QUERY_BLOCK_SIZE', 2)

    plain = [tmp_path / name for name in ('plain-short.tsv', 'plain-conventional.tsv', 'plain-combined.tsv')]
    current.run_router(str(query), str(db), config, 1, *plain, True)
    compressed = [tmp_path / name for name in ('short.tsv.gz', 'conventional.tsv.gz', 'compressed-combined.tsv')]
    current.run_router(str(query), str(db), config, 1, *compressed, True)
    for plain_path, gzip_path in zip(plain[:2], compressed[:2]):
        with gzip.open(gzip_path, 'rb') as handle:
            assert handle.read() == plain_path.read_bytes()
    assert compressed[2].read_bytes() == plain[2].read_bytes()
