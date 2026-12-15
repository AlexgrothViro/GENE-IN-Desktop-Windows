#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validation helpers shared by the CLI and the local dashboard.

The pipeline writes user-controlled sample identifiers into filenames.  Keep
the validation in one place so the dashboard and shell entry points enforce
the same contract.
"""

from __future__ import annotations

import argparse
import gzip
from contextlib import closing
from itertools import zip_longest
import json
import re
import sys
import zlib
from pathlib import Path
from typing import Iterator, TextIO


SAMPLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{7,127}$")
BATCH_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
FASTQ_SUFFIXES = (".fastq", ".fastq.gz", ".fq", ".fq.gz")
CORRUPT_FASTQ = (
    "Arquivo FASTQ parece corrompido ou ilegível (gzip/UTF-8). "
    "Reimporte o FASTQ original completo. / "
    "File looks corrupt or unreadable (gzip/UTF-8). Re-import the complete original FASTQ."
)


def validate_sample_id(value: str) -> str:
    if value is not None and not isinstance(value, str):
        raise ValueError("identificador de amostra invalido: deve ser texto")
    value = (value or "").strip()
    if not SAMPLE_RE.fullmatch(value):
        raise ValueError(
            "identificador de amostra invalido: use 1-80 caracteres "
            "alfanumericos, '.', '_' ou '-'; o primeiro deve ser alfanumerico"
        )
    return value


def validate_run_id(value: str) -> str:
    value = (value or "").strip()
    if not RUN_ID_RE.fullmatch(value):
        raise ValueError(
            "run_id invalido: use 8-128 caracteres ASCII alfanumericos, "
            "'.', '_' ou '-'; o primeiro deve ser alfanumerico"
        )
    return value


def validate_batch_id(value: str) -> str:
    value = (value or "").strip()
    if not BATCH_ID_RE.fullmatch(value):
        raise ValueError(
            "batch_id invalido: use 1-80 caracteres ASCII alfanumericos, "
            "'.', '_' ou '-'; o primeiro deve ser alfanumerico"
        )
    return value


def _open_text(path: Path) -> TextIO:
    if str(path).lower().endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="strict")
    return path.open("r", encoding="utf-8", errors="strict")


# Phred+33/+64 quality characters: printable ASCII 33–126, as in the Gene-In Builder (fastq.py).
_PHRED_ASCII = re.compile(r"[!-~]*")


def _corrupt_fastq(path: Path | str) -> ValueError:
    return ValueError(f"{CORRUPT_FASTQ} ({path})")


def _read_fastq_record(handle: TextIO, path: Path | str, record_no: int):
    lines = [handle.readline() for _ in range(4)]
    if not any(lines):
        return None
    if not lines[0].strip():
        # Blank lines at the end of the file are tolerated (editors add them); a blank
        # line followed by more records is an error that says what it is.
        if not any(line.strip() for line in lines[1:]) and not any(line.strip() for line in handle):
            return None
        raise ValueError(f"FASTQ inválido em {path}, registro {record_no}: linha em branco no meio do arquivo. "
                         "Apague as linhas em branco entre os registros ou importe novamente o FASTQ original.")
    if any(line == "" for line in lines):
        raise ValueError(f"FASTQ truncado em {path}, registro {record_no}. Importe novamente o arquivo original completo.")
    header, sequence, plus, quality = [line.rstrip("\r\n") for line in lines]
    if header.startswith("\ufeff"):
        raise ValueError(f"FASTQ inválido em {path}: o arquivo começa com uma marca BOM (UTF-8 com BOM), que não "
                         "faz parte do formato FASTQ. Salve o arquivo como UTF-8 sem BOM ou importe o FASTQ original.")
    if not header.startswith("@"):
        raise ValueError(f"FASTQ inválido em {path}, registro {record_no}: cabeçalho deve iniciar com '@'. Corrija o registro ou importe novamente o FASTQ original.")
    if not plus.startswith("+"):
        raise ValueError(f"FASTQ inválido em {path}, registro {record_no}: terceira linha deve iniciar com '+'. Corrija o registro ou importe novamente o FASTQ original.")
    if not sequence:
        raise ValueError(f"Sequência vazia em {path}, registro {record_no}. Corrija o registro ou importe novamente o FASTQ original.")
    if not re.fullmatch(r"[ACGTURYSWKMBDHVNacgturyswkmbdhvn]+", sequence):
        if re.fullmatch(r"[ACGTURYSWKMBDHVNacgturyswkmbdhvn.]+", sequence):
            raise ValueError(f"Sequência FASTQ com '.' em {path}, registro {record_no}. Arquivos Illumina antigos usam '.' "
                             "para base não determinada; converta '.' em 'N' nas linhas de sequência e importe de novo.")
        raise ValueError(f"Símbolo incompatível na sequência FASTQ em {path}, registro {record_no}. Confira o arquivo original.")
    if len(sequence) != len(quality):
        raise ValueError(f"Sequência/qualidade com tamanhos diferentes em {path}, registro {record_no}. Corrija o registro ou importe novamente o FASTQ original.")
    if not _PHRED_ASCII.fullmatch(quality):
        raise ValueError(f"FASTQ inválido em {path}, registro {record_no}: qualidade fora do intervalo ASCII 33–126 "
                         "(Phred). Confira o arquivo original ou importe-o de novo.")
    names = header[1:].split(maxsplit=2)
    if not names:
        raise ValueError(f"Identificador FASTQ ausente em {path}, registro {record_no}.")
    return names[0], sequence, header, quality


def _pair_id(value: str) -> str:
    return re.sub(r"(?:[/._][12])$", "", value)


def _mate_number(record, label, record_no):
    name, _, header, _ = record
    suffix = re.search(r"/([12])$", name)
    fields = header.split(maxsplit=2)
    casava = re.fullmatch(r"([12]):[YN]:\d+:\S*", fields[1]) if len(fields) > 1 else None
    if suffix and casava and suffix[1] != casava[1]:
        raise ValueError(f"Identificadores de mate contraditórios em {label}, registro {record_no}.")
    return (suffix or casava)[1] if suffix or casava else None


def _validate_pair(left, right, labels, record_no):
    for record, label, expected in zip((left, right), labels, ("1", "2")):
        declared = _mate_number(record, label, record_no)
        if declared is not None and declared != expected:
            if left == right:
                raise ValueError(f"FASTQ duplicado: {labels[0]} e {labels[1]} têm o mesmo membro no registro {record_no}.")
            raise ValueError(f"{label} contém leituras marcadas como R{declared}, registro {record_no}. Confira a ordem R1/R2.")


def _fastq_records(path, label):
    try:
        with _open_text(path) as handle:
            record_no = 1
            while True:
                record = _read_fastq_record(handle, label, record_no)
                if record is None:
                    return
                yield record
                record_no += 1
    except (UnicodeDecodeError, EOFError, OSError, zlib.error) as exc:
        raise _corrupt_fastq(label) from exc


def iter_fastq(path: Path) -> Iterator[tuple[str, str]]:
    """Stream validated reads, including gzip and an empty post-filter file."""
    for name, sequence, _, _ in _fastq_records(path, path):
        yield name, sequence


def validate_fastq(path: Path, mate: Path | None = None, *, labels=None) -> int:
    labels = labels or (str(path), str(mate))
    files = (path,) if mate is None else (path, mate)
    for file, label in zip(files, labels):
        if not file.is_file() or (file.stat().st_size == 0):
            raise ValueError(f"FASTQ ausente ou vazio: {label}")

    count = 0
    with closing(_fastq_records(path, labels[0])) as first:
        if mate is None:
            count = sum(1 for _ in first)
        else:
            if path.samefile(mate):
                raise ValueError(f"FASTQ duplicado: {labels[0]} e {labels[1]} apontam para o mesmo arquivo.")
            identical = True
            with closing(_fastq_records(mate, labels[1])) as second:
                for count, (left, right) in enumerate(zip_longest(first, second), start=1):
                    if left is None or right is None:
                        raise ValueError(f"FASTQ pareado com numero de reads diferente: {labels[0]} / {labels[1]}")
                    matches = _pair_id(left[0]) == _pair_id(right[0])
                    if not matches:
                        raise ValueError(f"IDs de reads nao pareados no registro {count}: {left[0]} != {right[0]}")
                    _validate_pair(left, right, labels, count)
                    identical = identical and left == right
            if count and identical:
                raise ValueError(f"FASTQ duplicado: {labels[0]} e {labels[1]} têm os mesmos registros.")

    if count == 0:
        raise ValueError(f"FASTQ sem registros: {labels[0]}")
    return count


def validate_fastp_json(path: Path) -> dict:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"relatorio JSON do fastp ausente ou vazio: {path}")
    with path.open("r", encoding="utf-8", errors="strict") as handle:
        document = json.load(handle)
    summary = document.get("summary")
    if not isinstance(summary, dict):
        raise ValueError(f"relatorio JSON do fastp sem summary valido: {path}")
    for phase in ("before_filtering", "after_filtering"):
        metrics = summary.get(phase)
        if not isinstance(metrics, dict):
            raise ValueError(f"relatorio JSON do fastp sem summary.{phase}: {path}")
        for field in ("total_reads", "total_bases"):
            value = metrics.get(field)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(
                    f"relatorio JSON do fastp com {phase}.{field} invalido: {path}"
                )
    return document


def iter_fasta(path: Path) -> Iterator[tuple[str, str]]:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"FASTA ausente ou vazio: {path}")
    name = None
    sequence: list[str] = []
    seen: set[str] = set()
    with path.open("r", encoding="utf-8", errors="strict") as handle:
        for line_no, raw in enumerate(handle, 1):
            line = raw.strip()
            if not line:
                continue
            if line.startswith(">"):
                if name is not None:
                    yield name, "".join(sequence)
                name = line[1:].split()[0]
                if not name or name in seen:
                    raise ValueError(f"header FASTA ausente ou duplicado em {path}, linha {line_no}")
                seen.add(name)
                sequence = []
            else:
                if name is None:
                    raise ValueError(f"sequencia FASTA antes do primeiro header em {path}, linha {line_no}")
                if not re.fullmatch(r"[A-Za-z*.-]+", line):
                    raise ValueError(f"caracter invalido em FASTA {path}, linha {line_no}")
                sequence.append(line)
    if name is None or not sequence:
        raise ValueError(f"FASTA sem sequencias validas: {path}")
    yield name, "".join(sequence)


def validate_fasta(path: Path) -> int:
    count = 0
    for _, sequence in iter_fasta(path):
        if not sequence:
            raise ValueError(f"sequencia FASTA vazia: {path}")
        count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sample = sub.add_parser("sample")
    sample.add_argument("value")
    run_id = sub.add_parser("run-id")
    run_id.add_argument("value")
    batch_id = sub.add_parser("batch-id")
    batch_id.add_argument("value")
    fastq = sub.add_parser("fastq")
    fastq.add_argument("path", type=Path)
    fastq.add_argument("--mate", type=Path)
    fastp_json = sub.add_parser("fastp-json")
    fastp_json.add_argument("path", type=Path)
    fastp_json.add_argument("--reads-after", action="store_true")
    fasta = sub.add_parser("fasta")
    fasta.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "sample":
            print(validate_sample_id(args.value))
        elif args.command == "run-id":
            print(validate_run_id(args.value))
        elif args.command == "batch-id":
            print(validate_batch_id(args.value))
        elif args.command == "fastq":
            print(validate_fastq(args.path, args.mate))
        elif args.command == "fastp-json":
            qc = validate_fastp_json(args.path)
            print(qc["summary"]["after_filtering"]["total_reads"] if args.reads_after else args.path)
        else:
            print(validate_fasta(args.path))
        return 0
    except (OSError, ValueError) as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
