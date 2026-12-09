#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare Desktop and Motor evidence outputs produced from identical inputs."""
import csv
import gzip
import io
import json
import sys
from pathlib import Path

D = Path(sys.argv[1])
TABLES = ["blastn-short.tsv", "blastn.tsv", "fragment_evidence.tsv", "hsp_evidence.tsv",
          "competitive_hits.tsv", "locus_evidence.tsv", "read_support.tsv", "coverage.tsv",
          "template_lineage.tsv"]
VOLATILE = {"run_id", "created_at", "generated_at", "finished_at", "started_at", "timestamp",
            "provenance", "source_commit", "software_version", "build_identity", "path", "paths",
            "sha256", "artifact_sha256", "evidence_root"}


def read_table(run, name):
    for candidate in (run / name, run / (name + ".gz")):
        if candidate.is_file():
            raw = gzip.open(candidate, "rt") if candidate.suffix == ".gz" else candidate.open()
            with raw as handle:
                return handle.read()
    return None


def rows(text):
    if text is None:
        return None
    return sorted(text.splitlines())


def strip(value, path=""):
    if isinstance(value, dict):
        return {k: strip(v, f"{path}.{k}") for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [strip(v, f"{path}[]") for v in value]
    return value


def flatten(value, prefix=""):
    out = {}
    if isinstance(value, dict):
        for k, v in value.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            out.update(flatten(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = value
    return out


def summary(doc):
    m = doc.get("metrics", {})
    cands = doc.get("candidates", [])
    return {
        "outcome": doc.get("analysis_outcome"), "level": doc.get("evidence_level"),
        "specificity": doc.get("specificity", {}).get("status") if isinstance(doc.get("specificity"), dict) else doc.get("specificity_status"),
        "candidates": m.get("candidate_count"), "qualifying": m.get("qualifying_loci"),
        "qualification": m.get("qualification_status"),
        "exploratory": len(doc.get("exploratory_candidates", []) or []),
        "cand_status": sorted(f"{c.get('reference_id')}:{c.get('specificity_status')}:{c.get('qualification_status')}" for c in cands),
        "unique_templates": m.get("unique_templates"), "breadth_1x": m.get("breadth_1x"),
    }


report = []
for db in ("local", "ncbi"):
    for log in sorted((D / "out" / "desktop" / db).glob("*.log")):
        name = log.stem
        run_id = f"diff-{db}-{name.replace('_', '-')}"
        runs = {side: D / "out" / side / db / "runs" / run_id for side in ("desktop", "motor")}
        entry = {"db": db, "scenario": name}
        docs = {}
        for side, run in runs.items():
            path = run / "sample_evidence.json"
            if path.is_file():
                docs[side] = json.loads(path.read_text())
                entry[side] = summary(docs[side])
            else:
                lines = (D / "out" / side / db / f"{name}.log").read_text().strip().splitlines()
                entry[side] = {"FAILED": lines[-1] if lines else "no output"}
        if len(docs) == 2:
            entry["tables"] = {}
            for table in TABLES:
                a, b = rows(read_table(runs["desktop"], table)), rows(read_table(runs["motor"], table))
                if a is None and b is None:
                    continue
                if a == b:
                    entry["tables"][table] = f"igual ({len(a)} linhas)"
                else:
                    ah = a[0] if a else ""
                    bh = b[0] if b else ""
                    entry["tables"][table] = (
                        f"DIFERENTE: desktop {len(a or [])} linhas, motor {len(b or [])} linhas"
                        + ("; cabeçalhos diferentes" if (a and b and set(a) - set(b) and ah != bh) else ""))
            fa, fb = flatten(strip(docs["desktop"])), flatten(strip(docs["motor"]))
            diffs = sorted(k for k in set(fa) | set(fb) if fa.get(k, "<ausente>") != fb.get(k, "<ausente>"))
            entry["json_differences"] = [
                f"{k}: desktop={fa.get(k, '<ausente>')!r} motor={fb.get(k, '<ausente>')!r}"[:240] for k in diffs]
        report.append(entry)
json.dump(report, sys.stdout, indent=1, ensure_ascii=False)
