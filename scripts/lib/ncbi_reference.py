#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the record count and provenance of a downloaded reference."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

from input_validation import validate_fasta


def search_count(path: Path) -> int:
    root = ElementTree.parse(path).getroot()
    counts = root.findall("Count")
    count = (counts[0].text or "").strip() if len(counts) == 1 else ""
    if root.tag != "ENTREZ_DIRECT" or root.find("Error") is not None or not re.fullmatch(r"[0-9]+", count):
        raise ValueError("A consulta não retornou uma contagem de registros válida.")
    return int(count)


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def sidecar(path: Path) -> Path:
    return path.with_name(path.name + ".ncbi.json")


def expected_records(total: int, limit: int | None) -> int:
    return min(total, limit) if limit is not None else total


def write_receipt(path: Path, database: str, query: str, limit: int | None, total: int) -> int:
    count = validate_fasta(path)
    expected = expected_records(total, limit)
    if count != expected:
        raise ValueError(f"Download incompleto: {expected} registro(s) esperados e {count} recebidos no FASTA.")
    meta = {"origin": "ncbi_download", "database": database, "query": query, "limit": limit,
            "search_count": total, "records": count, "sha256": digest(path)}
    sidecar(path).write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
    return count


def adopt_receipt(path: Path, database: str, query: str, limit: int | None) -> int:
    """Receipt for a reference prepared before receipts existed.

    The caller adopts it only after the BLAST index manifest has matched the
    FASTA SHA-256 and the index holds the same number of records. The NCBI
    search count of that old download is unknown and stays null.
    """
    if sidecar(path).exists():
        raise ValueError("A referência já tem recibo.")
    count = validate_fasta(path)
    meta = {"origin": "legacy_cache", "database": database, "query": query, "limit": limit,
            "search_count": None, "records": count, "sha256": digest(path)}
    sidecar(path).write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
    return count


def cached_records(path: Path, database: str, query: str, limit: int | None) -> int:
    data = json.loads(sidecar(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Recibo de referência inválido.")
    total, count = data.get("search_count"), data.get("records")
    if data.get("origin") == "legacy_cache":
        counted = total is None and type(count) is int and count > 0
    else:
        counted = (type(total) is int and type(count) is int and count > 0
                   and count == expected_records(total, limit))
    if (not counted
            or (data.get("database"), data.get("query"), data.get("limit")) != (database, query, limit)
            or data.get("sha256") != digest(path)):
        raise ValueError("O FASTA ou a consulta diverge do recibo de download.")
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("count").add_argument("path", type=Path)
    for operation in ("record", "cached", "adopt"):
        action = actions.add_parser(operation)
        action.add_argument("path", type=Path)
        action.add_argument("database")
        action.add_argument("query")
        action.add_argument("limit")
        if operation == "record":
            action.add_argument("total", type=int)
    args = parser.parse_args()
    try:
        if args.action == "count":
            print(search_count(args.path))
        else:
            limit = int(args.limit) if args.limit else None
            if args.action == "record":
                print(write_receipt(args.path, args.database, args.query, limit, args.total))
            elif args.action == "adopt":
                print(adopt_receipt(args.path, args.database, args.query, limit))
            else:
                print(cached_records(args.path, args.database, args.query, limit))
    except (OSError, ValueError, ElementTree.ParseError) as error:
        if args.action != "cached":
            parser.exit(1, f"{error}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
