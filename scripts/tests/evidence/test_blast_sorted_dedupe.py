# SPDX-License-Identifier: GPL-3.0-or-later
import gzip
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evidence"))
from blast_router import deduplicate_sorted_hit_files


def row(qseqid, sseqid, bitscore, qstart=1, qend=20, sstart=1, send=20):
    return "\t".join(map(str, [
        qseqid, sseqid, 100, 20, 0, 0, qstart, qend, sstart, send,
        "1e-8", bitscore, 20, 100, 20, 0,
    ])) + "\n"


def test_sorted_profiles_dedupe_one_query_and_write_gzip(tmp_path):
    short = tmp_path / "short.tsv.gz"
    conventional = tmp_path / "conventional.tsv"
    with gzip.open(short, "wt", encoding="utf-8", newline="") as handle:
        handle.write(row("q1", "ref", 40))
        handle.write(row("q2", "ref", 30))
    conventional.write_text(
        row("q1", "ref", 50) + row("q1", "alt", 25) + row("q3", "ref", 20),
        encoding="utf-8",
    )

    output = tmp_path / "combined.tsv.gz"
    deduplicate_sorted_hit_files([short, conventional], output)

    with gzip.open(output, "rt", encoding="utf-8") as handle:
        assert handle.read() == (
            row("q1", "ref", 50) + row("q1", "alt", 25) +
            row("q2", "ref", 30) + row("q3", "ref", 20)
        )


def test_sorted_dedupe_rejects_out_of_order_before_promoting_output(tmp_path):
    source = tmp_path / "unsorted.tsv"
    source.write_text(row("q2", "ref", 30) + row("q1", "ref", 20), encoding="utf-8")
    output = tmp_path / "combined.tsv"

    with pytest.raises(ValueError, match="not sorted by qseqid"):
        deduplicate_sorted_hit_files([source], output)

    assert not output.exists()
    assert not list(tmp_path.glob(".combined.tsv.*.tmp"))
