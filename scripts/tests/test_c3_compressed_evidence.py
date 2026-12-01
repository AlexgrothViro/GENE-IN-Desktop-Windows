# SPDX-License-Identifier: GPL-3.0-or-later
import gzip
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/evidence"))

from aggregate_hsps import FIELDS, write_fragment_evidence
from common import iter_tsv


def _hit(qseqid: str, sseqid: str, *, bitscore: int = 45) -> str:
    return "\t".join(map(str, (
        qseqid, sseqid, 100, 20, 0, 0, 1, 20, 1, 20,
        "1e-20", bitscore, 40, 100, 20, 0,
    )))


def test_compressed_blast_input_and_fragment_output_are_lossless(tmp_path):
    plain_blast = tmp_path / "hits.tsv"
    lines = [_hit("q1", "refA"), _hit("q1", "refB", bitscore=42), _hit("q2", "refA", bitscore=40)]
    plain_blast.write_text("\n".join(lines) + "\n", encoding="utf-8")
    compressed_blast = tmp_path / "hits.tsv.gz"
    with gzip.open(compressed_blast, "wt", encoding="utf-8", newline="") as handle:
        handle.write(plain_blast.read_text(encoding="utf-8"))

    sequences = {"q1": "A" * 40, "q2": "C" * 40}
    plain_out = tmp_path / "plain-fragments.tsv"
    compressed_out = tmp_path / "fragments.tsv.gz"
    write_fragment_evidence(
        [("blastn-short", plain_blast)], plain_out, sequences, {}, sorted_queries=True,
    )
    write_fragment_evidence(
        [("blastn-short", compressed_blast)], compressed_out, sequences, {}, sorted_queries=True,
    )

    with gzip.open(compressed_out, "rb") as handle:
        assert handle.read() == plain_out.read_bytes()
    assert list(iter_tsv(compressed_out)) == list(iter_tsv(plain_out))
    assert list(list(iter_tsv(compressed_out))[0]) == FIELDS
