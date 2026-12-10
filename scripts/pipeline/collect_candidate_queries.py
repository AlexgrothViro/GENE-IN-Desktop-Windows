#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Union assembled sequences and whole-read rescue queries with provenance.

Contig IDs are preserved for assembly concordance. Additional exact sequences
reuse an existing query; no reverse complement conversion changes coordinates.
Read occurrence counts are provenance, never independent-template support.

Sample FASTQs keep the 20–100 bp rule: longer sample reads are represented by
the assembly, and taking them all would turn every read of a 2x150 run into a
BLAST query. They are counted, not silently dropped. Reads that an assembler
reports as *not assembled* (``--unassembled-fastq``) are the ones that would
otherwise be lost, so they enter whole at any length of 20 bp or more.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from input_validation import iter_fasta, iter_fastq, _pair_id
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evidence"))
from common import sha256_file, write_json_atomic, write_text_atomic
from query_accounting import render_collection_summary
sys.path.insert(0, str(Path(__file__).resolve().parent / "assemblers"))
# Uma fonte só para as versões do Builder: as mesmas que o adaptador aceita.
from builder_adapter import (  # noqa: E402
    INCLUDE_RESTRICTED_ENV, LEGACY_VERSION as LEGACY_BUILDER_VERSION, MODERN_VERSIONS as BUILDER_VERSIONS,
)

MAX_SOURCES_PER_QUERY = 64
MIN_FREE_DISK_BYTES = 64 * 1024 * 1024
MIN_AVAILABLE_RAM_BYTES = 128 * 1024 * 1024
BUILDER_COMPLETED_STATUSES = {"ok", "so_fragmentos", "sem_registros"}
# INCLUDE_RESTRICTED_ENV vem do adaptador: restricted fragments (< 50 pb) stay out unless asked for.
# Engineering limit, not a scientific threshold: above it the unassembled-read
# arm is skipped with a recorded warning instead of flooding the BLAST search.
DEFAULT_UNASSEMBLED_MAX_READS = 250_000


def _available_ram_bytes() -> int | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("MemAvailable:"):
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                return int(parts[1]) * 1024
    return None


def precheck_collection_resources(
    paths: list[Path],
    target_dir: Path | None = None,
    *,
    free_disk_bytes: int | None = None,
    available_ram_bytes: int | None = None,
) -> dict:
    existing = [Path(p) for p in paths if p is not None and Path(p).is_file()]
    input_bytes = sum(p.stat().st_size for p in existing)
    probe_dir = (target_dir or (existing[0].parent if existing else Path.cwd())).resolve()
    while not probe_dir.exists() and probe_dir.parent != probe_dir:
        probe_dir = probe_dir.parent
    disk_free = shutil.disk_usage(probe_dir).free if free_disk_bytes is None else free_disk_bytes
    ram_free = _available_ram_bytes() if available_ram_bytes is None else available_ram_bytes
    required_disk = max(MIN_FREE_DISK_BYTES, input_bytes * 3)
    required_ram = max(MIN_AVAILABLE_RAM_BYTES, input_bytes * 4)
    if disk_free < required_disk:
        raise RuntimeError(
            f"Espaço em disco insuficiente para coleta e roteamento longo: "
            f"livre={disk_free}B, exigido={required_disk}B."
        )
    if ram_free is not None and ram_free < required_ram:
        raise RuntimeError(
            f"Memória RAM insuficiente para coleta e roteamento longo: "
            f"disponível={ram_free}B, exigido={required_ram}B."
        )
    return {
        "status": "PASSED",
        "input_bytes": input_bytes,
        "required_disk_bytes": required_disk,
        "free_disk_bytes": disk_free,
        "required_ram_bytes": required_ram,
        "available_ram_bytes": ram_free,
    }


def _count_fastq_reads(paths: list[Path], minimum: int = 20) -> int:
    return sum(1 for path in paths for _name, sequence in iter_fastq(path) if len(sequence) >= minimum)


def collect(contigs: Path, short_fasta: Path | None = None,
            fastqs: list[Path] | None = None, rescue_fasta: Path | None = None,
            rescue_candidates: Path | None = None, restricted_fasta: Path | None = None,
            target_dir: Path | None = None, warnings: list[str] | None = None,
            unassembled_fastqs: list[Path] | None = None,
            unassembled_max_reads: int = DEFAULT_UNASSEMBLED_MAX_READS):
    # Sample FASTQs are streamed and keep only their 20-100 bp reads, so their size says nothing
    # about the memory or disk the collection needs; counting them blocked ordinary analyses.
    held_paths = [contigs, short_fasta, restricted_fasta, *(unassembled_fastqs or []),
                  rescue_fasta, rescue_candidates]
    precheck = precheck_collection_resources([p for p in held_paths if p is not None], target_dir=target_dir)
    sequences = {}
    sequence_to_id = {}
    metadata = {}
    source_index: dict[str, dict[tuple, dict]] = {}
    inputs = []
    recorded_warnings: list[str] = list(warnings or [])
    overflow_queries: list[str] = []

    accepted = {"short_20_100": 0, "long_above_100": 0, "legacy_fasta_below_20": 0}
    discarded = {"fastq_below_20_legacy_exclusion": 0,
                 "sample_fastq_above_100_not_taken_from_sample": 0,
                 "unassembled_reads_above_limit_not_collected": 0,
                 "rescue_not_selected": 0}
    restricted_count = 0

    def add(name, sequence, kind, preserve_id=False, source_path=None, mate=None,
            restriction=None):
        nonlocal restricted_count
        sequence = sequence.upper()
        if not sequence or set(sequence) - set("ACGTRYSWKMBDHVN"):
            raise ValueError(f"Invalid nucleotide query: {name}")
        route = ("legacy_fasta_below_20" if len(sequence) < 20 else
                 "short_20_100" if len(sequence) <= 100 else "long_above_100")
        accepted[route] += 1
        restricted_count += bool(restriction)
        digest = hashlib.sha256(sequence.encode("ascii")).hexdigest()
        query_id = name if preserve_id else sequence_to_id.get(sequence, f"gir_{digest}")
        if query_id in sequences and sequences[query_id] != sequence:
            raise ValueError(f"Query ID collision: {query_id}")
        sequences[query_id] = sequence
        sequence_to_id.setdefault(sequence, query_id)
        entry = metadata.setdefault(query_id, {"length_bp": len(sequence),
            "sequence_sha256": digest, "source_counts": {}})
        entry["source_counts"][kind] = entry["source_counts"].get(kind, 0) + 1
        resolved_path = str(source_path.resolve()) if source_path else None
        if restriction:
            entry.setdefault("restrictions", [])
            if restriction not in entry["restrictions"]:
                entry["restrictions"].append(restriction)
        key = (name, kind, resolved_path, mate, restriction)
        by_key = source_index.setdefault(query_id, {})
        if key in by_key:
            by_key[key]["occurrences"] = by_key[key].get("occurrences", 1) + 1
            return
        origin = {"id": name, "path": resolved_path, "kind": kind, "occurrences": 1}
        if kind in {"short_read", "long_read", "unassembled_read", "rescue_read"}:
            origin.update(read_id=name, pair_id=_pair_id(name), mate=mate)
        if restriction:
            origin["restriction"] = restriction
        by_key[key] = origin
        sources = entry.setdefault("sources", [])
        if len(sources) >= MAX_SOURCES_PER_QUERY:
            overflow = entry.setdefault("overflow_sources", [])
            overflow.append(origin)
            entry["omitted_sources"] = len(overflow)
            if query_id not in overflow_queries:
                overflow_queries.append(query_id)
            return
        sources.append(origin)

    def restrict(path, restriction):
        """Mark restricted records. One already collected (the Builder adapter publishes restricted
        fragments in its FASTA) gets the mark, not a second occurrence."""
        nonlocal restricted_count
        inputs.append({"path": str(path.resolve()), "kind": "assembled_restricted", "sha256": sha256_file(path)})
        if not path.stat().st_size:
            return
        for name, sequence in iter_fasta(path):
            query_id = sequence_to_id.get(sequence.upper())
            if query_id is None:
                add(name, sequence, "assembled_restricted", source_path=path, restriction=restriction)
                continue
            entry = metadata[query_id]
            entry.setdefault("restrictions", [])
            if restriction not in entry["restrictions"]:
                entry["restrictions"].append(restriction)
                restricted_count += 1
            entry.setdefault("restricted_sources", []).append(
                {"id": name, "path": str(path.resolve()), "kind": "assembled_restricted", "restriction": restriction})

    def fasta(path, kind, preserve_id=False, restriction=None):
        inputs.append({"path": str(path.resolve()), "kind": kind, "sha256": sha256_file(path)})
        if path.stat().st_size:
            for name, sequence in iter_fasta(path):
                add(name, sequence, kind, preserve_id, source_path=path, restriction=restriction)

    fasta(contigs, "contig", True)
    if short_fasta is not None:
        fasta(short_fasta, "assembled_short")
    if restricted_fasta is not None:
        restrict(restricted_fasta, "ESPECIFICIDADE_NAO_VALIDADA")
    for index, path in enumerate(fastqs or []):
        inputs.append({"path": str(path.resolve()), "kind": "short_read",
                       "sha256": sha256_file(path)})
        for name, sequence in iter_fastq(path):
            if len(sequence) < 20:
                discarded["fastq_below_20_legacy_exclusion"] += 1
                continue
            if len(sequence) > 100:
                discarded["sample_fastq_above_100_not_taken_from_sample"] += 1
                continue
            add(name, sequence, "short_read", source_path=path,
                mate=index + 1 if len(fastqs) == 2 else None)
    unassembled = list(unassembled_fastqs or [])
    if unassembled:
        eligible = _count_fastq_reads(unassembled)
        for path in unassembled:
            inputs.append({"path": str(path.resolve()), "kind": "unassembled_read",
                           "sha256": sha256_file(path)})
        if eligible > unassembled_max_reads:
            discarded["unassembled_reads_above_limit_not_collected"] += eligible
            recorded_warnings.append(
                f"UNASSEMBLED_READS_ABOVE_LIMIT: {eligible} leituras não montadas de 20 pb ou mais excedem "
                f"o limite de {unassembled_max_reads}; nenhuma delas foi coletada. Ative o filtro de hospedeiro "
                "ou aumente UNASSEMBLED_MAX_READS se a busca dessas leituras for necessária."
            )
        else:
            for index, path in enumerate(unassembled):
                for name, sequence in iter_fastq(path):
                    if len(sequence) < 20:
                        discarded["fastq_below_20_legacy_exclusion"] += 1
                        continue
                    add(name, sequence, "unassembled_read", source_path=path,
                        mate=index + 1 if len(unassembled) == 2 else None)
    if rescue_fasta is not None:
        if rescue_candidates is None:
            raise ValueError("rescue FASTA requires its candidate selection table")
        with rescue_candidates.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            if not reader.fieldnames or "qseqid" not in reader.fieldnames:
                raise ValueError("rescue selection table requires qseqid")
            hit_ids = {row["qseqid"] for row in reader}
        inputs.extend({"path": str(path.resolve()), "kind": kind, "sha256": sha256_file(path)}
                      for path, kind in ((rescue_fasta, "rescue_read"), (rescue_candidates, "rescue_candidate_selection")))
        found = set()
        for name, sequence in iter_fasta(rescue_fasta):
            if name in hit_ids:
                add(name, sequence, "rescue_read", source_path=rescue_fasta)
                found.add(name)
            else:
                discarded["rescue_not_selected"] += 1
        if found != hit_ids:
            raise ValueError("rescue selection contains query IDs absent from rescue FASTA")
    if overflow_queries:
        recorded_warnings.append(
            f"PROVENANCE_OVERFLOW_RECORDED: {len(overflow_queries)} query(ies) excederam "
            f"{MAX_SOURCES_PER_QUERY} origens distintas; origens adicionais preservadas em overflow_sources."
        )
    return sequences, {"schema_version": "1.0", "deduplication": "exact_same_orientation",
                       "count_unit": "source_occurrence_not_independent_template",
                       "inputs": inputs, "queries": metadata,
                       "routing_summary": {
                           "accepted_occurrences": accepted,
                           "discarded_occurrences": discarded,
                           "unique_queries": len(sequences),
                           "merged_occurrences": sum(accepted.values()) - len(sequences),
                           "restricted_occurrences": restricted_count,
                           "queries_with_overflow_sources": overflow_queries,
                           "warnings": recorded_warnings,
                           "resource_precheck": precheck}}


def builder_inputs(manifest_path: Path) -> dict:
    """Extra inputs from a completed Builder run: unassembled reads and restricted fragments.

    The Builder's contigs and fragments already reach the collector through the
    FASTA the Gene-In adapter publishes (``--contigs``), and the Gene-In's own
    short reads and rescue arm keep running. This adds only what would
    otherwise be lost. Only fixed published paths under the manifest directory
    are read; no command or path from the manifest is followed.
    """
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version = manifest.get("genein_builder")
    status = manifest.get("status")
    if version == LEGACY_BUILDER_VERSION:
        # The 0.4.0 contract the adapter still accepts delivers no unassembled reads, and its
        # fragments already arrive through the published FASTA.
        return {"restricted_fasta": None, "unassembled_fastqs": [], "warnings": [
            "BUILDER_LEGACY_0_4_0: o Builder 0.4.0 não entrega leituras não montadas; "
            "seguem os contigs e fragmentos publicados, as leituras curtas e o resgate."]}
    if version not in BUILDER_VERSIONS:
        raise ValueError(
            f"Versão do Gene-In Builder não aceita nesta coleta: {version!r}. "
            f"Versões aceitas: {', '.join(sorted(BUILDER_VERSIONS))}. "
            "Instale o montador incluído no Desktop e repita a análise."
        )
    if manifest.get("estado") != "concluido":
        raise ValueError(
            f"Requer manifesto concluído do Gene-In Builder (estado={manifest.get('estado')!r}); "
            "repita a montagem até o fim."
        )
    if status not in BUILDER_COMPLETED_STATUSES:
        raise ValueError(f"Manifesto do Builder com status inesperado: {status!r}")
    warnings: list[str] = []
    if status == "sem_registros":
        warnings.append("BUILDER_SEM_REGISTROS: o Builder não montou contigs nem fragmentos; "
                        "seguem as leituras não montadas, as leituras curtas e o resgate.")
    elif status == "so_fragmentos":
        warnings.append("BUILDER_SO_FRAGMENTOS: o Builder não montou contigs de 200 pb ou mais; "
                        "seguem os fragmentos, as leituras não montadas, as leituras curtas e o resgate.")
    root = manifest_path.resolve().parent
    def published(relative):
        path = root / relative
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Saída Builder ausente ou fora da pasta: {relative}")
        return path
    # Os restritos só são lidos (e só então exigidos) quando a ingestão está ligada.
    restricted = (published("fragmentos/fragmentos_restritos.fasta")
                  if os.environ.get(INCLUDE_RESTRICTED_ENV, "") == "1" else None)
    return {"restricted_fasta": restricted,
            "unassembled_fastqs": [published(f"nao_montadas_R{mate}.fq.gz") for mate in (1, 2)],
            "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contigs", type=Path, required=True)
    parser.add_argument("--builder-manifest", type=Path,
                        help="manifesto_execucao.json do Builder: acrescenta leituras não montadas "
                             "(e os fragmentos restritos só com GENEIN_BUILDER_INCLUDE_RESTRICTED=1)")
    parser.add_argument("--restricted-fasta", type=Path)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--short-fasta", type=Path)
    parser.add_argument("--fastq", type=Path, action="append", default=[])
    parser.add_argument("--unassembled-fastq", type=Path, action="append", default=[],
                        help="Leituras que o montador declarou não montadas; entram inteiras a partir de 20 pb")
    parser.add_argument("--unassembled-max-reads", type=int, default=DEFAULT_UNASSEMBLED_MAX_READS)
    parser.add_argument("--rescue-fasta", type=Path)
    parser.add_argument("--rescue-candidates", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--supplement-out", type=Path,
                        help="Only short queries and rescue queries; longer contigs retain their existing search")
    args = parser.parse_args()
    if args.unassembled_max_reads < 0:
        parser.error("--unassembled-max-reads deve ser zero ou positivo")
    restricted = args.restricted_fasta
    unassembled = list(args.unassembled_fastq)
    warnings: list[str] = []
    if args.builder_manifest:
        if restricted is not None or unassembled:
            parser.error("--builder-manifest já fornece --restricted-fasta e --unassembled-fastq")
        extra = builder_inputs(args.builder_manifest)
        restricted, unassembled, warnings = extra["restricted_fasta"], extra["unassembled_fastqs"], extra["warnings"]
        for item in warnings:
            print(f"AVISO: {item}", file=sys.stderr)
    sequences, manifest = collect(args.contigs, args.short_fasta, args.fastq,
                                  args.rescue_fasta, args.rescue_candidates,
                                  restricted, target_dir=args.out.parent, warnings=warnings,
                                  unassembled_fastqs=unassembled,
                                  unassembled_max_reads=args.unassembled_max_reads)
    if args.builder_manifest:
        manifest["inputs"].append({"path": str(args.builder_manifest.resolve()),
                                   "kind": "builder_manifest",
                                   "sha256": sha256_file(args.builder_manifest)})
    summary = render_collection_summary(manifest)
    print(summary)
    if args.summary:
        write_text_atomic(args.summary, summary)
    write_text_atomic(args.out, "".join(f">{name}\n{seq}\n" for name, seq in sequences.items()))
    write_json_atomic(args.manifest, manifest)
    if args.supplement_out:
        write_text_atomic(args.supplement_out, "".join(
            f">{name}\n{seq}\n" for name, seq in sequences.items()
            if len(seq) <= 100 or "contig" not in manifest["queries"][name]["source_counts"]))


if __name__ == "__main__":
    main()
