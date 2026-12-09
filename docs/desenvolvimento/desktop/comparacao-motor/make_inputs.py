#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic inputs for the Desktop x Motor differential run (fixed seed)."""
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
rng = random.Random(20261209)


def rand_seq(n):
    return "".join(rng.choice("ACGT") for _ in range(n))


def mutate(seq, rate):
    out = []
    for base in seq:
        if rng.random() < rate:
            out.append(rng.choice([b for b in "ACGT" if b != base]))
        else:
            out.append(base)
    return "".join(out)


def revcomp(seq):
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def write_fasta(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as h:
        for name, seq in records:
            h.write(f">{name}\n")
            for i in range(0, len(seq), 80):
                h.write(seq[i:i + 80] + "\n")


target = rand_seq(3000)
# Near non-target virus: 30% divergent everywhere except an identical 300 bp block (2000-2300).
near = mutate(target, 0.30)
near = near[:2000] + target[2000:2300] + near[2300:]
host = rand_seq(6000)
bacterium = rand_seq(4000)

panel = {
    "TARGET_VIRUS": [("tgt", target)],
    "NEAR_NON_TARGET_VIRUS": [("near", near)],
    "HOST": [("host", host)],
    "KNOWN_CONTAMINANT": [("bact", bacterium)],
}
ncbi_ids = {"tgt": "NC_900001.1", "near": "NC_900002.1", "host": "NC_900003.1", "bact": "NC_900004.1"}


def build_db(name, rename):
    root = OUT / "db" / name
    (root / "blast").mkdir(parents=True, exist_ok=True)
    (root / "bowtie2").mkdir(parents=True, exist_ok=True)
    records, labels = [], ["sseqid\tcategory\ttaxon\tsegment"]
    for category, items in panel.items():
        for original, seq in items:
            identifier = rename(category, original)
            records.append((identifier, seq))
            labels.append(f"{identifier}\t{category}\t{original}\tunsegmented")
    write_fasta(root / "panel.fa", records)
    (root / "labels.tsv").write_text("\n".join(labels) + "\n")
    prefix = root / "blast" / "panel"
    subprocess.run(["makeblastdb", "-in", root / "panel.fa", "-dbtype", "nucl", "-parse_seqids",
                    "-out", prefix], check=True, capture_output=True)
    subprocess.run(["bowtie2-build", root / "panel.fa", root / "bowtie2" / "panel"], check=True,
                   capture_output=True)
    files = {}
    for path in sorted(prefix.parent.glob("panel.*")):
        files[path.name] = {"size": path.stat().st_size,
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (Path(str(prefix) + ".db-manifest.json")).write_text(json.dumps(
        {"schema_version": "1.0", "produced_files": files}, indent=2))


build_db("local", lambda category, original: f"GI2_{category}_{original}")
build_db("ncbi", lambda category, original: ncbi_ids[original])

T = target
scenarios = {
    # Two clean target contigs, 3% divergent: should qualify.
    "S1_clean_positive": [("c1", mutate(T[100:700], 0.03)), ("c2", mutate(T[900:1500], 0.03))],
    # Host + bacterium + one 5%-divergent viral contig + one chimera with a 15 bp target piece.
    "S2_dirty_sample": [("h1", host[500:1500]), ("b1", bacterium[200:1100]),
                        ("v1", mutate(T[1600:1950], 0.05)),
                        ("x1", host[2000:2400] + T[2600:2615] + host[2400:2700])],
    # Negative control: host/bacterium with an 18 bp accidental target hit.
    "S3_dirty_negative": [("h1", host[3000:3800]), ("b1", bacterium[1500:2300]),
                          ("x1", bacterium[3000:3300] + T[400:418] + bacterium[3300:3500])],
    # Query entirely inside the block shared by target and near non-target: a tie.
    "S4_shared_block_tie": [("t1", T[2020:2280])],
    # Only short target pieces (< 50 bp): exploratory at most.
    "S5_short_only": [("s1", T[50:90]), ("s2", T[1200:1235])],
    # Reverse-complemented contig spanning 450 bp: strand handling.
    "S6_reverse_strand": [("r1", revcomp(mutate(T[2400:2850], 0.02)))],
    # Contig more similar to the near non-target than to the target.
    "S7_non_target_best": [("n1", mutate(near[300:900], 0.01))],
    # No query sequences at all (zero contigs).
    "S8_zero_contigs": [],
}
for name, records in scenarios.items():
    path = OUT / "queries" / f"{name}.fa"
    path.parent.mkdir(parents=True, exist_ok=True)
    if records:
        write_fasta(path, records)
    else:
        path.write_text("")

# Paired reads (2x100, insert 300) for S1 from the target regions of its contigs,
# plus host background, for remapping/support/coverage.
def reads(regions, background, count, prefix):
    r1, r2 = [], []
    index = 0
    for start, end in regions:
        for _ in range(count):
            pos = rng.randint(start, end - 300)
            fragment = mutate(T[pos:pos + 300], 0.005)
            index += 1
            r1.append((f"{prefix}{index}/1", fragment[:100]))
            r2.append((f"{prefix}{index}/2", revcomp(fragment)[:100]))
    for _ in range(background):
        pos = rng.randint(0, len(host) - 300)
        fragment = host[pos:pos + 300]
        index += 1
        r1.append((f"{prefix}{index}/1", fragment[:100]))
        r2.append((f"{prefix}{index}/2", revcomp(fragment)[:100]))
    return r1, r2


def write_fastq(path, records):
    with path.open("w") as h:
        for name, seq in records:
            h.write(f"@{name}\n{seq}\n+\n{'I' * len(seq)}\n")


r1, r2 = reads([(100, 700), (900, 1500)], 200, 60, "s1r")
(OUT / "reads").mkdir(exist_ok=True)
write_fastq(OUT / "reads" / "S1_R1.fq", r1)
write_fastq(OUT / "reads" / "S1_R2.fq", r2)
r1, r2 = reads([], 300, 0, "negr")
write_fastq(OUT / "reads" / "NEG_R1.fq", r1)
write_fastq(OUT / "reads" / "NEG_R2.fq", r2)
print("ok")
