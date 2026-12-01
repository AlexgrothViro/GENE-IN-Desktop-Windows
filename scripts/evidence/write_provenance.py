#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import gzip
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from .common import sha256_file, write_json_atomic
except ImportError:
    from common import sha256_file, write_json_atomic


def version(command: str) -> str:
    executable = shutil.which(command)
    if not executable:
        return "UNAVAILABLE"
    options = ("-version", "--version") if command in {"blastn", "makeblastdb", "blastdbcmd"} else ("--version", "-version")
    for option in options:
        args = [command, option]
        try:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            line = (result.stdout or result.stderr).splitlines()
            if result.returncode == 0 and line and not line[0].strip().upper().startswith("USAGE"):
                return line[0].strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return "UNKNOWN"


def tool_record(command: str) -> dict[str, str]:
    executable = shutil.which(command)
    return {
        "version": version(command),
        "executable": str(Path(executable).resolve()) if executable else "UNAVAILABLE",
        "sha256": sha256_file(executable) if executable and Path(executable).is_file() else "UNAVAILABLE",
    }


def distribution_identity(root: Path | None = None) -> dict:
    """Engine and desktop build identities, kept apart from the Evidence contract."""
    root = (root or Path(__file__).resolve().parents[2]).resolve()
    src = str(root / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from genein.identity import build_identity, software_version, source_commit

    return {
        "software_version": software_version(root),
        "source_commit": source_commit(root),
        "build_identity": build_identity(root),
    }


def run_identity_metadata(search_profile: dict, values: dict, identity: dict) -> dict:
    """Carry the pipeline's frozen build, database, and parameter choices forward."""
    expected = identity.get("build_identity", {})
    recorded = search_profile.get("build_identity")
    if recorded is not None and recorded != expected:
        raise ValueError("search profile and runtime build identities do not match")
    origins = search_profile.get("parameter_origins", {})
    evidence_origins = origins.get("evidence", {}) if isinstance(origins, dict) else {}
    policy_context = values.get("activation_policy_context")
    policy_origin = {
        "public": "public_policy",
        "experimental": "experimental_policy",
    }.get(policy_context, "not_recorded")
    evidence_parameter_origins = {}
    for name in values:
        if name in {"run_id", "sample_id"}:
            evidence_parameter_origins[name] = "execution_context"
        elif name == "blast_parameter_source":
            evidence_parameter_origins[name] = "blast_routing_provenance"
        elif name in evidence_origins:
            evidence_parameter_origins[name] = evidence_origins[name]
        elif name.startswith(("profile_", "activation_")) or name == "evidence_ceiling":
            evidence_parameter_origins[name] = policy_origin
        else:
            evidence_parameter_origins[name] = "derived_or_tool_reported"
    database_identities = search_profile.get("database_identities")
    if not isinstance(database_identities, dict):
        primary = search_profile.get("database_identity", {"status": "not_recorded"})
        database_identities = {"primary": primary}
    return {
        "build_identity": expected,
        "database_identity": database_identities.get("primary", {"status": "not_recorded"}),
        "database_identities": database_identities,
        "pipeline_config_sha256": search_profile.get("resolved_config_sha256", ""),
        "effective_parameters": {
            "pipeline": search_profile.get("effective_parameters", {}),
            "evidence": values,
        },
        "parameter_origins": {
            "pipeline": origins if isinstance(origins, dict) else {"status": "not_recorded"},
            "evidence": evidence_parameter_origins,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Write reproducible evidence-v2 provenance")
    parser.add_argument("--out", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--value", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--artifact", action="append", default=[], metavar="KEY=PATH")
    args = parser.parse_args()
    output_path = Path(args.out).resolve()
    output_root = output_path.parent
    values = {}
    for item in args.value:
        if "=" not in item:
            parser.error("--value must use KEY=VALUE")
        key, value = item.split("=", 1)
        values[key] = value
    artifacts = {}
    search_profile = {}
    supplement = None
    short_hit_rows = 0
    for item in args.artifact:
        if "=" not in item:
            parser.error("--artifact must use KEY=PATH")
        key, value = item.split("=", 1)
        path = Path(value).resolve()
        if not path.is_file():
            parser.error(f"artifact does not exist: {path}")
        try:
            recorded_path = path.relative_to(output_root).as_posix()
        except ValueError:
            recorded_path = str(path)
        artifacts[key] = {
            "path": recorded_path, "size": path.stat().st_size, "sha256": sha256_file(path),
        }
        if key == 'supplement_blast_routing':
            supplement = json.loads(path.read_text(encoding='utf-8'))
        if key.startswith('blast_blastn-short_'):
            opener = gzip.open if path.suffix == '.gz' else Path.open
            with opener(path, 'rt', encoding='utf-8') as handle:
                short_hit_rows += sum(1 for line in handle if line.strip())
        if key == "search_profile_manifest":
            try:
                search_profile = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                parser.error(f"search profile manifest is unreadable: {exc}")
            if not isinstance(search_profile, dict):
                parser.error("search profile manifest must be an object")
    identity = distribution_identity()
    queries = ([] if supplement is None else [row for row in supplement.get('assignments', [])
               if 'short' in row.get('profiles', []) and 20 <= row.get('length', 0) <= 100])
    values.update({
        'supplement_short_search_executed': str(bool(queries)).lower(),
        'supplement_short_search_state': ('not_run' if supplement is None else 'no_eligible_queries'
                                        if not queries else 'executed_with_hits' if short_hit_rows else 'executed_no_hits'),
        'supplement_short_search_query_count': str(len(queries)) if supplement is not None else 'NA',
        'supplement_short_search_raw_hit_rows': str(short_hit_rows) if queries else 'NA',
        'supplement_short_search_origin': 'successful supplement_blast_routing artifact + external blastn-short TSV',
    })
    try:
        run_metadata = run_identity_metadata(search_profile, values, identity)
    except ValueError as exc:
        parser.error(str(exc))
    write_json_atomic(output_path, {
        "schema_version": "2.0", "pipeline_version": "2.0.0-alpha.2",
        **identity,
        **run_metadata,
        "platform": platform.platform(), "config_path": str(Path(args.config).resolve()),
        "config_sha256": sha256_file(args.config), "parameters": values, "artifacts": artifacts,
        "tools": {name: tool_record(name) for name in (
            "python3", "fastp", "blastn", "makeblastdb", "bowtie2", "bowtie2-inspect", "samtools", "spades.py",
            "metaspades.py", "umi_tools", "mafft", "iqtree2", "iqtree",
        )},
    })


if __name__ == "__main__":
    main()
