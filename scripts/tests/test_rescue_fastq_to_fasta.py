# SPDX-License-Identifier: GPL-3.0-or-later
"""Rescue FASTA conversion for SRA deflines.

The historical awk in sample_steps.sh treated a trailing ``.1``/``.2`` as an
Illumina mate tag. fasterq-dump/fastq-dump defaults use that suffix as the
spot ordinal (``@SRR35877151.1 1 length=151``), shared by both mates. Spots 1
and 2 then repeat a qseqid and validate_fasta rejects the temporary FASTA.

These tests reproduce that failure with the historical awk and lock the
converter. Hypotheses that do not produce the fatal invalid FASTA stay
successful: CRLF, N-only, IUPAC, gzip, spaces in the description, legacy
``accession.spot.read`` ids, Illumina ``/1`` and Casava headers, and a FASTQ
with no reads.
"""

from __future__ import annotations

import gzip
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "pipeline" / "rescue_fastq_to_fasta.py"
STEPS = ROOT / "scripts" / "pipeline" / "sample_steps.sh"
SPEC = importlib.util.spec_from_file_location("rescue_fastq_to_fasta", SCRIPT)
rescue = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = rescue
SPEC.loader.exec_module(rescue)
VALIDATION_SPEC = importlib.util.spec_from_file_location(
    "input_validation_for_rescue", ROOT / "scripts" / "lib" / "input_validation.py"
)
validation = importlib.util.module_from_spec(VALIDATION_SPEC)
VALIDATION_SPEC.loader.exec_module(validation)

# Decision copied from sample_steps.sh before this fix. It is the witness for
# the SRR35877151 failure, not the production converter.
HISTORICAL_AWK = r"""
NR%4==1{
  header=$0
  sub(/^@/, "", header)
  split(header, parts, /[[:space:]]+/)
  id=parts[1]
  rest=substr(header, length(id) + 1)
  if (mate != "" && id !~ /(\/[12]|[.][12])$/) id=id "/" mate
  print ">" id rest
} NR%4==2{print}
"""

SRA_SEQ = ("ACGT" * 37) + "NNN"  # 151 bp, includes N
assert len(SRA_SEQ) == 151


def fastq_text(records: list[tuple[str, str]], *, crlf: bool = False) -> str:
    newline = "\r\n" if crlf else "\n"
    chunks: list[str] = []
    for header, sequence in records:
        chunks.append(
            f"@{header}{newline}{sequence}{newline}+{newline}{'I' * len(sequence)}{newline}"
        )
    return "".join(chunks)


def write_fastq(path: Path, records: list[tuple[str, str]], *, crlf: bool = False, compressed: bool = False) -> None:
    payload = fastq_text(records, crlf=crlf)
    if compressed or path.name.lower().endswith(".gz"):
        with gzip.open(path, "wt", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
        return
    path.write_bytes(payload.encode("utf-8"))


def historical_fasta(directory: Path, r1: Path | None, r2: Path | None, single: Path | None = None) -> Path:
    """Run the pre-fix awk. Gzip inputs are decompressed the way the shell did."""

    output = directory / "historical.fa"
    script = directory / "historical.awk"
    script.write_text(HISTORICAL_AWK, encoding="utf-8")

    def feed(source: Path, mate: str) -> None:
        if source.name.lower().endswith(".gz"):
            command = f"gzip -dc -- '{source}' | awk -v mate={mate} -f '{script}' >> '{output}'"
        else:
            command = f"awk -v mate={mate} -f '{script}' '{source}' >> '{output}'"
        subprocess.run(["bash", "-lc", command], check=True, cwd=directory)

    if single is not None:
        feed(single, "")
    else:
        if r1 is not None:
            feed(r1, "1")
        if r2 is not None:
            feed(r2, "2")
    return output


def qseqids(fasta_text: str) -> list[str]:
    return [line[1:].split()[0] for line in fasta_text.splitlines() if line.startswith(">")]


class RescueFastqToFastaTests(unittest.TestCase):
    def test_sra_spot_ordinal_is_not_a_mate_tag(self):
        self.assertFalse(rescue.mate_already_in_token("SRR35877151.1"))
        self.assertFalse(rescue.mate_already_in_token("SRR35877151.2"))
        self.assertFalse(rescue.mate_already_in_token("err1.1"))
        self.assertFalse(rescue.mate_already_in_token("DRR9.2"))
        self.assertTrue(rescue.mate_already_in_token("SRR35877151.1.1"))
        self.assertTrue(rescue.mate_already_in_token("read/1"))
        self.assertTrue(rescue.mate_already_in_token("legacy.2"))
        self.assertFalse(rescue.mate_already_in_token("SRR35877151.11"))
        self.assertFalse(rescue.mate_already_in_token("SRR35877151.12"))
        self.assertEqual(rescue.with_mate("SRR35877151.1", "1"), "SRR35877151.1/1")
        self.assertEqual(rescue.with_mate("SRR35877151.1", "2"), "SRR35877151.1/2")
        self.assertEqual(rescue.with_mate("SRR35877151.3", "1"), "SRR35877151.3/1")
        self.assertEqual(rescue.with_mate("read/1", "1"), "read/1")
        self.assertEqual(rescue.with_mate("SRR35877151.1.2", "2"), "SRR35877151.1.2")

    def convert(self, directory: Path, **kwargs) -> subprocess.CompletedProcess[str]:
        out = directory / "rescue_reads.fa"
        command = [sys.executable, str(SCRIPT), "--out", str(out)]
        for name in ("single", "r1", "r2"):
            value = kwargs.get(name)
            if value is not None:
                command.extend([f"--{name}", str(value)])
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        completed.out_path = out  # type: ignore[attr-defined]
        return completed

    def test_historical_awk_rejects_sra_paired_spot_one_and_two(self):
        """Most likely cause: paired SRA deflines collide on spots 1 and 2."""

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1_records = [
                ("SRR35877151.1 1 length=151", SRA_SEQ),
                ("SRR35877151.2 1 length=151", "T" * 151),
                ("SRR35877151.3 1 length=151", "G" * 151),
                ("SRR35877151.11 1 length=151", "C" * 151),
                ("SRR35877151.12 1 length=151", "A" * 151),
            ]
            r2_records = [
                ("SRR35877151.1 2 length=151", "A" * 151),
                ("SRR35877151.2 2 length=151", "C" * 151),
                ("SRR35877151.3 2 length=151", "N" * 151),
                ("SRR35877151.11 2 length=151", "G" * 151),
                ("SRR35877151.12 2 length=151", "T" * 151),
            ]
            r1 = root / "SRR35877151_1.fastq"
            r2 = root / "SRR35877151_2.fastq"
            write_fastq(r1, r1_records)
            write_fastq(r2, r2_records)
            historical = historical_fasta(root, r1, r2)
            text = historical.read_text(encoding="utf-8")
            self.assertEqual(
                qseqids(text).count("SRR35877151.1"),
                2,
            )
            self.assertEqual(qseqids(text).count("SRR35877151.2"), 2)
            self.assertIn("SRR35877151.3/1", qseqids(text))
            self.assertIn("SRR35877151.11/1", qseqids(text))
            self.assertIn("SRR35877151.12/2", qseqids(text))
            with self.assertRaises(ValueError) as raised:
                validation.validate_fasta(historical)
            self.assertIn("duplicado", str(raised.exception))

            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            fasta = converted.out_path.read_text(encoding="utf-8")
            self.assertEqual(
                qseqids(fasta),
                [
                    "SRR35877151.1/1",
                    "SRR35877151.2/1",
                    "SRR35877151.3/1",
                    "SRR35877151.11/1",
                    "SRR35877151.12/1",
                    "SRR35877151.1/2",
                    "SRR35877151.2/2",
                    "SRR35877151.3/2",
                    "SRR35877151.11/2",
                    "SRR35877151.12/2",
                ],
            )
            self.assertIn(">SRR35877151.1/1 1 length=151\n", fasta)
            self.assertIn(">SRR35877151.1/2 2 length=151\n", fasta)
            self.assertEqual(validation.validate_fasta(converted.out_path), 10)
            self.assertEqual(converted.stdout.strip(), "10")
            # Spots whose ordinal is not exactly 1 or 2 already matched the
            # historical suffix and must stay byte-identical.
            historical_kept = [
                line for line in text.splitlines()
                if "SRR35877151.3/" in line or "SRR35877151.11/" in line or "SRR35877151.12/" in line
            ]
            converted_kept = [
                line for line in fasta.splitlines()
                if "SRR35877151.3/" in line or "SRR35877151.11/" in line or "SRR35877151.12/" in line
            ]
            self.assertEqual(converted_kept, historical_kept)

    def test_minimal_sra_pair_is_the_duplicate_qseqid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "r1.fastq"
            r2 = root / "r2.fastq"
            write_fastq(r1, [("SRR35877151.1 1 length=151", SRA_SEQ)])
            write_fastq(r2, [("SRR35877151.1 2 length=151", "T" * 151)])
            historical = historical_fasta(root, r1, r2)
            with self.assertRaises(ValueError):
                validation.validate_fasta(historical)
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(
                qseqids(converted.out_path.read_text(encoding="utf-8")),
                ["SRR35877151.1/1", "SRR35877151.1/2"],
            )

    def test_legacy_accession_spot_read_stays_identical_to_historical_awk(self):
        """fastq-dump @SRR.spot.read is already unique. Not the SRR failure."""

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "r1.fastq"
            r2 = root / "r2.fastq"
            write_fastq(r1, [("SRR35877151.1.1 1 length=151", SRA_SEQ)])
            write_fastq(r2, [("SRR35877151.1.2 2 length=151", "C" * 151)])
            historical = historical_fasta(root, r1, r2)
            self.assertEqual(validation.validate_fasta(historical), 2)
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(
                converted.out_path.read_text(encoding="utf-8"),
                historical.read_text(encoding="utf-8"),
            )
            self.assertEqual(
                qseqids(historical.read_text(encoding="utf-8")),
                ["SRR35877151.1.1", "SRR35877151.1.2"],
            )

    def test_illumina_slash_and_casava_headers_match_historical_awk(self):
        """Synthetic /1 /2 reads and PhiX-style Casava headers already worked."""

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "r1.fastq"
            r2 = root / "r2.fastq"
            write_fastq(
                r1,
                [
                    ("read/1", "ACGTACGT"),
                    ("M00967:43:000000000-A3JHG:1:1101:14663:1586 1:N:0:1", "ACGTN" * 10),
                ],
            )
            write_fastq(
                r2,
                [
                    ("read/2", "TGCATGCA"),
                    ("M00967:43:000000000-A3JHG:1:1101:14663:1586 2:N:0:1", "NNNNACGT"),
                ],
            )
            historical = historical_fasta(root, r1, r2)
            self.assertEqual(validation.validate_fasta(historical), 4)
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(
                converted.out_path.read_text(encoding="utf-8"),
                historical.read_text(encoding="utf-8"),
            )
            ids = qseqids(converted.out_path.read_text(encoding="utf-8"))
            self.assertEqual(
                ids,
                [
                    "read/1",
                    "M00967:43:000000000-A3JHG:1:1101:14663:1586/1",
                    "read/2",
                    "M00967:43:000000000-A3JHG:1:1101:14663:1586/2",
                ],
            )

    def test_crlf_is_not_the_invalid_fasta_cause(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "r1.fastq"
            r2 = root / "r2.fastq"
            write_fastq(r1, [("read/1 extra", "ACGT")], crlf=True)
            write_fastq(r2, [("read/2 extra", "TGCA")], crlf=True)
            historical = historical_fasta(root, r1, r2)
            self.assertEqual(validation.validate_fasta(historical), 2)
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            fasta = converted.out_path.read_bytes()
            self.assertNotIn(b"\r", fasta)
            self.assertEqual(qseqids(fasta.decode("utf-8")), ["read/1", "read/2"])

            sra_r1 = root / "sra_r1.fastq"
            sra_r2 = root / "sra_r2.fastq"
            write_fastq(sra_r1, [("SRR35877151.1 1 length=151", "ACGTACGT")], crlf=True)
            write_fastq(sra_r2, [("SRR35877151.1 2 length=151", "TGCATGCA")], crlf=True)
            sra_historical = historical_fasta(root, sra_r1, sra_r2)
            with self.assertRaises(ValueError) as raised:
                validation.validate_fasta(sra_historical)
            self.assertIn("duplicado", str(raised.exception))
            sra_converted = self.convert(root, r1=sra_r1, r2=sra_r2)
            self.assertEqual(sra_converted.returncode, 0, sra_converted.stderr)

    def test_n_only_and_iupac_are_valid_sequences(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "r1.fastq"
            r2 = root / "r2.fastq"
            write_fastq(r1, [("SRR35877151.4 1 length=8", "NNNNNNNN")])
            write_fastq(r2, [("SRR35877151.4 2 length=15", "ACGTNRYKMSWBDHV")])
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            fasta = converted.out_path.read_text(encoding="utf-8")
            self.assertIn("NNNNNNNN", fasta)
            self.assertIn("ACGTNRYKMSWBDHV", fasta)
            self.assertEqual(validation.validate_fasta(converted.out_path), 2)

    def test_gzip_sra_pair_converts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "SRR35877151_1.fastq.gz"
            r2 = root / "SRR35877151_2.fastq.gz"
            write_fastq(r1, [("SRR35877151.1 1 length=151", SRA_SEQ)], compressed=True)
            write_fastq(r2, [("SRR35877151.1 2 length=151", "N" * 151)], compressed=True)
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(
                qseqids(converted.out_path.read_text(encoding="utf-8")),
                ["SRR35877151.1/1", "SRR35877151.1/2"],
            )

    def test_empty_fastq_is_valid_empty_not_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "empty_R1.fastq"
            r2 = root / "empty_R2.fastq.gz"
            r1.write_bytes(b"")
            with gzip.open(r2, "wt", encoding="utf-8"):
                pass
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(converted.stdout.strip(), "0")
            self.assertEqual(converted.out_path.read_bytes(), b"")
            self.assertFalse(converted.out_path.stat().st_size)

            absent = self.convert(root)
            self.assertEqual(absent.returncode, 0, absent.stderr)
            self.assertEqual(absent.out_path.read_bytes(), b"")

    def test_single_end_sra_keeps_the_spot_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            single = root / "single.fastq"
            write_fastq(
                single,
                [
                    ("SRR35877151.1 1 length=151", SRA_SEQ),
                    ("SRR35877151.2 1 length=151", "A" * 151),
                ],
            )
            converted = self.convert(root, single=single)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(
                qseqids(converted.out_path.read_text(encoding="utf-8")),
                ["SRR35877151.1", "SRR35877151.2"],
            )

    def test_interleaved_sra_uses_the_description_mate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            single = root / "interleaved.fastq"
            write_fastq(
                single,
                [
                    ("SRR35877151.1 1 length=151", SRA_SEQ),
                    ("SRR35877151.1 2 length=151", "T" * 151),
                    ("M00967:43:000000000-A3JHG:1:1101:14663:1586 1:N:0:1", "ACGT"),
                    ("M00967:43:000000000-A3JHG:1:1101:14663:1586 2:N:0:1", "TGCA"),
                ],
            )
            historical = historical_fasta(root, None, None, single)
            with self.assertRaises(ValueError) as raised:
                validation.validate_fasta(historical)
            self.assertIn("duplicado", str(raised.exception))
            converted = self.convert(root, single=single)
            self.assertEqual(converted.returncode, 0, converted.stderr)
            self.assertEqual(
                qseqids(converted.out_path.read_text(encoding="utf-8")),
                [
                    "SRR35877151.1/1",
                    "SRR35877151.1/2",
                    "M00967:43:000000000-A3JHG:1:1101:14663:1586/1",
                    "M00967:43:000000000-A3JHG:1:1101:14663:1586/2",
                ],
            )

    def test_true_duplicate_inside_one_mate_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r1 = root / "r1.fastq"
            r2 = root / "r2.fastq"
            write_fastq(
                r1,
                [
                    ("SRR35877151.1 1 length=151", SRA_SEQ),
                    ("SRR35877151.1 1 length=151", "A" * 151),
                ],
            )
            write_fastq(r2, [("SRR35877151.9 2 length=8", "ACGTACGT")])
            converted = self.convert(root, r1=r1, r2=r2)
            self.assertEqual(converted.returncode, 1)
            self.assertIn("qseqid duplicado", converted.stderr)
            self.assertIn("SRR35877151.1/1", converted.stderr)
            self.assertIn("[ERRO]", converted.stderr)
            self.assertFalse(converted.out_path.exists())

    def test_invalid_character_empty_sequence_and_truncated_fastq_are_specific(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            invalid = root / "invalid.fastq"
            write_fastq(invalid, [("SRR35877151.1 1 length=5", "ACGT1")])
            rejected = self.convert(root, single=invalid)
            self.assertEqual(rejected.returncode, 1)
            self.assertIn("caractere invalido", rejected.stderr)
            self.assertNotIn("Traceback", rejected.stderr)

            empty_seq = root / "empty_seq.fastq"
            empty_seq.write_text("@SRR35877151.1 1 length=0\n\n+\n\n", encoding="utf-8")
            empty_rejected = self.convert(root, single=empty_seq)
            self.assertEqual(empty_rejected.returncode, 1)
            self.assertIn("Sequencia vazia", empty_rejected.stderr)

            truncated = root / "truncated.fastq"
            truncated.write_text("@SRR35877151.1 1 length=4\nACGT\n", encoding="utf-8")
            truncated_rejected = self.convert(root, single=truncated)
            self.assertEqual(truncated_rejected.returncode, 1)
            self.assertIn("truncado", truncated_rejected.stderr)

            corrupt = root / "corrupt.fastq.gz"
            corrupt.write_bytes(b"\x1f\x8b\x08" + bytes(range(40)))
            corrupt_rejected = self.convert(root, single=corrupt)
            self.assertEqual(corrupt_rejected.returncode, 1)
            self.assertIn("corrompido", corrupt_rejected.stderr)

    def test_pipeline_uses_the_converter_and_keeps_empty_nonfatal(self):
        steps = STEPS.read_text(encoding="utf-8")
        self.assertIn('"${SCRIPT_DIR}/rescue_fastq_to_fasta.py"', steps)
        self.assertNotIn("cat_fastq_to_fasta", steps)
        self.assertNotIn("[.][12]", steps)
        self.assertIn(
            "Resgate executado e não encontrou leituras para buscar. FASTA vazio é resultado válido, não falha.",
            steps,
        )
        self.assertIn("FASTA temporario de resgate invalido.", steps)
        fatal_at = steps.index('log_fatal "FASTA temporario de resgate invalido.')
        converter_at = steps.index('rescue_fastq_to_fasta.py"')
        self.assertLess(converter_at, fatal_at)
        self.assertIn("qseqid duplicado", steps)
        self.assertIn(
            "FASTA vazio é resultado válido, não falha",
            steps,
        )


if __name__ == "__main__":
    unittest.main()
