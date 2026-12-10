#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Freeze which search profile (GEN-013 A/B/C) a run actually performed.

``resolve_config.py`` decides the profile identity once, from the flags the
run was given; this module turns that decision into a durable artifact next
to the BLAST results, so the identity survives the run even when Evidence is
off and nothing else records it.

The manifest is a declaration, never a switch: it reports the profiles that
were selected and the artifacts they produced. It never enables a profile,
and it never fails a run — an artifact that a profile did not produce is
recorded as absent rather than treated as an error.

Profile labels are the contract labels A/B/C plus the pre-existing flags
each one maps to. The literal product IDs are still open (GEN-013), so no
name is invented here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

SCHEMA_VERSION = "1.0"
SOURCE_ROOT = Path(__file__).resolve().parents[2]
SOURCE_SRC = SOURCE_ROOT / "src"
if str(SOURCE_SRC) not in sys.path:
    sys.path.insert(0, str(SOURCE_SRC))
from genein.identity import build_identity  # noqa: E402


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _artifact(path: str) -> dict:
    """Describe one artifact path without ever failing on a missing file."""
    entry: dict = {"path": path, "present": False, "size": 0, "sha256": ""}
    if not path:
        return entry
    candidate = Path(path)
    try:
        if candidate.is_file():
            entry["present"] = True
            entry["size"] = candidate.stat().st_size
            entry["sha256"] = _sha256(candidate)
    except OSError:
        pass
    return entry


def _database_identity(config: dict, database_manifest: str) -> dict:
    """Database identity for the directed DB shared by profiles A and C."""
    identity = {
        "blast_db": config.get("blast_db", ""),
        "db": config.get("db", ""),
        "db_query": config.get("db_query", ""),
        "manifest": _artifact(database_manifest),
        "manifest_sha256": "",
        "generation_id": "",
        "source_fasta_sha256": "",
        "index_files": {},
        "index_set_sha256": "",
    }
    if identity["manifest"]["present"]:
        try:
            manifest_path = Path(database_manifest)
            raw = manifest_path.read_bytes()
            manifest = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError):
            return identity
        identity["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
        identity["generation_id"] = str(manifest.get("generation_id", ""))
        source = manifest.get("source_fasta")
        if isinstance(source, dict):
            identity["source_fasta_sha256"] = str(source.get("sha256", ""))
        produced = manifest.get("produced_files")
        if isinstance(produced, dict):
            files = {
                name: {"size": record.get("size"), "sha256": record.get("sha256")}
                for name, record in sorted(produced.items())
                if isinstance(name, str) and isinstance(record, dict)
            }
            identity["index_files"] = files
            canonical = json.dumps(files, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            identity["index_set_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return identity


def _effective_parameters(config: dict) -> dict:
    keys = (
        "analysis_profile", "analysis_strategy", "assembler", "input_mode", "threads", "velvet_k",
        "spades_params", "advanced_kmers", "blast_task", "blast_word_size", "blast_evalue",
        "qc_min_len", "qc_min_qual", "qc_adapter_r1", "qc_adapter_r2",
        "host_filter_enabled", "host_name", "host_accession", "host_index_prefix",
        "short_fragment", "search_profile",
    )
    result = {key: config[key] for key in keys if key in config}
    evidence = config.get("evidence", {})
    if isinstance(evidence, dict):
        result["evidence"] = {
            key: evidence[key] for key in (
                "v2", "library_mode", "umi_mode", "role", "expected_target",
                "composite_db",
            ) if key in evidence
        }
    return result


def _database_identities(config: dict, primary_manifest: str) -> dict:
    identities = {"primary": _database_identity(config, primary_manifest)}
    evidence = config.get("evidence", {})
    composite = evidence.get("composite_db", "") if isinstance(evidence, dict) else ""
    if composite:
        composite_config = {"blast_db": composite, "db": "composite", "db_query": ""}
        identities["composite"] = _database_identity(
            composite_config, f"{composite}.db-manifest.json",
        )
    return identities


def build_manifest(
    *,
    config: dict,
    sample: str,
    database_manifest: str = "",
    resolved_config_path: str = "",
    contigs: str = "",
    contig_blast_tsv: str = "",
    short_fragment_fasta: str = "",
    short_fragment_blast_tsv: str = "",
    short_fragment_filtered_tsv: str = "",
) -> dict:
    profile = config.get("search_profile", {})
    short_fragment = config.get("short_fragment", {})
    evidence = config.get("evidence", {})
    database = _database_identity(config, database_manifest)
    databases = _database_identities(config, database_manifest)

    return {
        "schema_version": SCHEMA_VERSION,
        "sample": sample,
        "build_identity": build_identity(SOURCE_ROOT),
        "resolved_config_sha256": (
            hashlib.sha256(Path(resolved_config_path).read_bytes()).hexdigest()
            if resolved_config_path and Path(resolved_config_path).is_file() else ""
        ),
        "database_identity": database,
        "database_identities": databases,
        "effective_parameters": _effective_parameters(config),
        "parameter_origins": config.get("parameter_origins", {}),
        "identity": profile.get("identity", ""),
        "requested": profile.get("requested", ""),
        "selected": profile.get("selected", ""),
        "evidence_v2": bool(evidence.get("v2", False)),
        "profiles": {
            "A": {
                "active": bool(profile.get("a_active", True)),
                "flags": profile.get("a_flags", ""),
                "search": {
                    "task": config.get("blast_task", ""),
                    "word_size": config.get("blast_word_size", ""),
                    "evalue": config.get("blast_evalue", ""),
                },
                "database": database,
                "artifacts": {
                    "query_fasta": _artifact(contigs),
                    "blast_tsv": _artifact(contig_blast_tsv),
                },
            },
            "B": {
                "active": bool(profile.get("b_active", False)),
                "flags": profile.get("b_flags", ""),
                "database": {
                    "composite_db": evidence.get("composite_db", ""),
                    "subject_labels": _artifact(evidence.get("subject_labels", "")),
                    "panel_fasta": _artifact(evidence.get("panel_fasta", "")),
                },
                "artifacts": {
                    "query_fasta": _artifact(contigs),
                },
            },
            "C": {
                "active": bool(profile.get("c_active", False)),
                "flags": profile.get("c_flags", ""),
                "search": {
                    "task": "blastn-short",
                    "word_size": short_fragment.get("word_size", ""),
                    "evalue": short_fragment.get("evalue", ""),
                    "min_len": short_fragment.get("min_len", ""),
                    "max_len": short_fragment.get("max_len", ""),
                    "min_pid": short_fragment.get("min_pid", ""),
                    "min_qcov": short_fragment.get("min_qcov", ""),
                },
                "database": database,
                "artifacts": {
                    "query_fasta": _artifact(short_fragment_fasta),
                    "blast_tsv": _artifact(short_fragment_blast_tsv),
                    "filtered_tsv": _artifact(short_fragment_filtered_tsv),
                },
            },
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="resolved_config.json do run")
    parser.add_argument("--sample", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--database-manifest", default="")
    parser.add_argument("--contigs", default="")
    parser.add_argument("--contig-blast-tsv", default="")
    parser.add_argument("--short-fragment-fasta", default="")
    parser.add_argument("--short-fragment-blast-tsv", default="")
    parser.add_argument("--short-fragment-filtered-tsv", default="")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as handle:
        config = json.load(handle)

    manifest = build_manifest(
        config=config,
        sample=args.sample,
        database_manifest=args.database_manifest,
        resolved_config_path=args.config,
        contigs=args.contigs,
        contig_blast_tsv=args.contig_blast_tsv,
        short_fragment_fasta=args.short_fragment_fasta,
        short_fragment_blast_tsv=args.short_fragment_blast_tsv,
        short_fragment_filtered_tsv=args.short_fragment_filtered_tsv,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{out.name}.tmp")
    tmp.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(out)


if __name__ == "__main__":
    main()
