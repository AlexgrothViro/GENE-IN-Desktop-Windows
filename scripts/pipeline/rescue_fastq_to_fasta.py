#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the rescue FASTA from the FASTQ the current flow already forwards.

fasterq-dump and fastq-dump default deflines are:

    @SRR35877151.1 1 length=151
    @SRR35877151.1 2 length=151

The first token is accession.spot. Spot ordinals 1 and 2 therefore end in
`.1` and `.2` on both mates. That suffix is not an Illumina mate tag. Treating
it as one leaves both mates with the same qseqid, and ``validate_fasta``
rejects the temporary FASTA.

Reads, lengths and bases are copied. No length cutoff, identity threshold or
search parameter is applied here. An input with no reads writes an empty FASTA
and returns success. Malformed records fail with the specific reason.
"""

from __future__ import annotations

import argparse
import gzip
import re
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parents[1] / "lib"
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from input_validation import CORRUPT_FASTQ, validate_fasta  # noqa: E402


_SLASH_MATE = re.compile(r"/[12]$")
_DOT_MATE = re.compile(r"\.[12]$")
# Accession.spot only. @SRR35877151.1.1 (accession.spot.read) stays a mate tag.
_SRA_SPOT = re.compile(r"^(?:SRR|ERR|DRR)\d+\.\d+$", re.IGNORECASE)
_SEQ_CHARS = re.compile(r"[A-Za-z*.-]+")


class DuplicateQseqid(ValueError):
    """Two rescue reads resolved to the same BLAST query id."""


@dataclass(frozen=True)
class RescueRead:
    path: Path
    number: int
    token: str
    rest: str
    sequence: str
    description_mate: str
    file_mate: str


def mate_already_in_token(token: str) -> bool:
    """True when the first token already distinguishes the mate.

    A trailing ``/1`` or ``/2`` is a mate tag. A trailing ``.1`` or ``.2`` is a
    mate tag only when the token is not an SRA spot id: spot 1 and spot 2 use
    those same suffixes for both reads of the pair.
    """

    if _SLASH_MATE.search(token):
        return True
    if _DOT_MATE.search(token) and _SRA_SPOT.fullmatch(token) is None:
        return True
    return False


def with_mate(token: str, mate: str) -> str:
    if mate not in {"", "1", "2"}:
        raise ValueError(f"mate de resgate invalido: {mate!r}")
    if not mate or mate_already_in_token(token):
        return token
    return f"{token}/{mate}"


def description_mate(header_body: str) -> str:
    """Mate hinted by a FASTQ description, if the defline carries one.

    SRA puts ``1`` or ``2`` in the second field (``1 length=151``). Casava 1.8
    puts ``1:N:0:INDEX`` or ``2:N:0:INDEX``. Single-end SRA also uses ``1``;
    callers apply this hint only when the bare tokens actually collide.
    """

    fields = header_body.split()
    if len(fields) < 2:
        return ""
    field = fields[1]
    if field in {"1", "2"}:
        return field
    if len(field) >= 2 and field[0] in "12" and field[1] == ":":
        return field[0]
    return ""


def _open_text(path: Path):
    if path.name.lower().endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="strict", newline=None)
    return path.open("r", encoding="utf-8", errors="strict", newline=None)


def _corrupt(path: Path) -> ValueError:
    return ValueError(f"{CORRUPT_FASTQ} ({path})")


def read_fastq(path: Path, file_mate: str = "") -> list[RescueRead]:
    if file_mate not in {"", "1", "2"}:
        raise ValueError(f"mate de resgate invalido: {file_mate!r}")
    if not path.is_file():
        raise ValueError(f"FASTQ de resgate ausente: {path}")
    records: list[RescueRead] = []
    try:
        with _open_text(path) as handle:
            record_no = 0
            while True:
                lines = [handle.readline() for _ in range(4)]
                if not any(lines):
                    break
                if any(line == "" for line in lines):
                    raise ValueError(
                        f"FASTQ truncado em {path}, registro {record_no + 1}. "
                        "Importe novamente o arquivo original completo."
                    )
                header, sequence, plus, quality = [line.rstrip("\r\n") for line in lines]
                record_no += 1
                if not header.startswith("@"):
                    raise ValueError(
                        f"FASTQ invalido em {path}, registro {record_no}: "
                        "cabecalho deve iniciar com '@'."
                    )
                if not plus.startswith("+"):
                    raise ValueError(
                        f"FASTQ invalido em {path}, registro {record_no}: "
                        "terceira linha deve iniciar com '+'."
                    )
                if not sequence:
                    raise ValueError(
                        f"Sequencia vazia em {path}, registro {record_no}. "
                        "Leitura vazia nao e um resgate sem resultado; o FASTQ esta malformado."
                    )
                if len(sequence) != len(quality):
                    raise ValueError(
                        f"Sequencia/qualidade com tamanhos diferentes em {path}, "
                        f"registro {record_no}."
                    )
                if _SEQ_CHARS.fullmatch(sequence) is None:
                    raise ValueError(
                        f"caractere invalido na sequencia de resgate em {path}, "
                        f"registro {record_no}. "
                        "Sao aceitas letras (ACGTN e IUPAC), '*', '.' e '-'."
                    )
                body = header[1:]
                token_match = re.match(r"\S+", body)
                token = token_match.group(0) if token_match else ""
                if not token:
                    raise ValueError(
                        f"cabecalho FASTQ sem identificador em {path}, registro {record_no}."
                    )
                records.append(
                    RescueRead(
                        path=path,
                        number=record_no,
                        token=token,
                        rest=body[len(token):],
                        sequence=sequence,
                        description_mate=description_mate(body),
                        file_mate=file_mate,
                    )
                )
    except (UnicodeDecodeError, EOFError, OSError, zlib.error) as exc:
        raise _corrupt(path) from exc
    return records


def assign_ids(records: list[RescueRead], *, use_description: bool) -> list[tuple[str, str, str]]:
    seen: dict[str, RescueRead] = {}
    assigned: list[tuple[str, str, str]] = []
    for record in records:
        mate = record.file_mate
        if use_description and not mate:
            mate = record.description_mate
        qseqid = with_mate(record.token, mate)
        if not qseqid:
            raise ValueError(
                f"cabecalho FASTQ sem identificador em {record.path}, registro {record.number}."
            )
        previous = seen.get(qseqid)
        if previous is not None:
            raise DuplicateQseqid(
                f"qseqid duplicado no FASTA de resgate: {qseqid} "
                f"({previous.path} registro {previous.number} e "
                f"{record.path} registro {record.number}). "
                "Reads distintas precisam de identificadores distintos para o BLAST. "
                "No defline SRA '@SRR.spot mate length=N', o .1 ou .2 final do spot "
                "nao distingue o par; o conversor acrescenta /1 ou /2 quando o token "
                "ainda nao traz o mate."
            )
        seen[qseqid] = record
        assigned.append((qseqid, record.rest, record.sequence))
    return assigned


def fasta_body(records: list[RescueRead]) -> str:
    """Return FASTA text. No records is a valid empty body, not an error."""

    if not records:
        return ""
    try:
        rendered = assign_ids(records, use_description=False)
    except DuplicateQseqid:
        if any(record.file_mate for record in records):
            raise
        rendered = assign_ids(records, use_description=True)
    lines: list[str] = []
    for qseqid, rest, sequence in rendered:
        lines.append(f">{qseqid}{rest}")
        lines.append(sequence)
    return "\n".join(lines) + "\n"


def write_rescue_fasta(out_path: Path, records: list[RescueRead]) -> int:
    body = fasta_body(records)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    partial = Path(str(out_path) + ".partial")
    try:
        partial.write_text(body, encoding="utf-8", newline="\n")
        count = validate_fasta(partial) if body else 0
        partial.replace(out_path)
    except Exception:
        partial.unlink(missing_ok=True)
        raise
    return count


def collect_inputs(single: Path | None, r1: Path | None, r2: Path | None) -> list[RescueRead]:
    if single is not None and (r1 is not None or r2 is not None):
        raise ValueError("Use --single ou --r1/--r2, mas nao ambos.")
    records: list[RescueRead] = []
    if single is not None:
        records.extend(read_fastq(single, ""))
        return records
    if r1 is not None:
        records.extend(read_fastq(r1, "1"))
    if r2 is not None:
        records.extend(read_fastq(r2, "2"))
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--single", type=Path)
    parser.add_argument("--r1", type=Path)
    parser.add_argument("--r2", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        records = collect_inputs(args.single, args.r1, args.r2)
        count = write_rescue_fasta(args.out, records)
    except (OSError, ValueError) as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 1
    print(count)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
