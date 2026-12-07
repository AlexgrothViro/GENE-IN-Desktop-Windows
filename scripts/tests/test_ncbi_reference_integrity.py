# SPDX-License-Identifier: GPL-3.0-or-later
"""Use shell doubles to verify transfer and index failures without network access."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requires a Unix shell")
class ReferenceIntegrityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.work = self.root / "work"
        self.work.mkdir()
        self.env = os.environ.copy()
        for key in ("DB", "DB_QUERY", "DB_RETMAX", "REF_FASTA", "BLAST_DB", "BOWTIE2_INDEX", "GENEIN_CONFIG_FILE"):
            self.env.pop(key, None)
        self.env.update(PATH=f"{self.bin}:{self.env['PATH']}", EDIRECT_RETRIES="1", EDIRECT_RETRY_DELAY="0",
                        GENEIN_WORK_ROOT=str(self.work), DB_MIN_FREE_GIB="0", FIXTURE_NCBI_CASE="complete")
        self.tool("esearch", "printf '<ENTREZ_DIRECT><Count>3</Count></ENTREZ_DIRECT>\\n'\n")
        self.tool("efetch", '''cat >/dev/null
printf '>id1\\nACGT\\n>id2\\nTGCA\\n'
case "$FIXTURE_NCBI_CASE" in
    complete) printf '>id3\\nACGT\\n' ;;
    curl_error) printf '>id3\\nACGT\\n'; echo 'curl: (56) unexpected eof' >&2 ;;
    partial|capped) : ;;
    *) exit 3 ;;
esac
if [ "$FIXTURE_NCBI_CASE" = capped ]; then
    [ "$*" = '-format fasta -stop 2' ] || exit 4
fi
''')

    def tool(self, name, content):
        file = self.bin / name
        file.write_text("#!/bin/sh\n" + content, encoding="utf-8")
        file.chmod(0o755)

    def command(self, args, **settings):
        return subprocess.run(args, cwd=ROOT, env={**self.env, **settings}, check=False, text=True, capture_output=True)

    def fetch(self, case, limit=""):
        fasta = self.work / "download.fa"
        result = self.command(["bash", "-c", 'source scripts/lib/common.sh; fetch_ncbi_fasta "$1" nucleotide fixture "$2"',
                               "bash", str(fasta), limit], FIXTURE_NCBI_CASE=case)
        return fasta, result

    def test_complete_or_explicitly_limited_response_gets_a_receipt(self):
        for case, limit, count in (("complete", "", "3"), ("capped", "2", "2")):
            with self.subTest(case=case):
                fasta, result = self.fetch(case, limit)
                self.assertEqual(result.returncode, 0, result.stderr)
                metadata = self.command(["python3", "scripts/lib/ncbi_reference.py", "cached", str(fasta), "nucleotide", "fixture", limit])
                self.assertEqual(metadata.stdout.strip(), count, metadata.stderr)
                with fasta.open("a", encoding="utf-8") as handle:
                    handle.write("A\n")
                failed = self.command(["python3", "scripts/lib/ncbi_reference.py", "cached", str(fasta), "nucleotide", "fixture", limit])
                self.assertNotEqual(failed.returncode, 0)

    def test_incomplete_count_or_curl_error_fails_even_with_exit_zero(self):
        for case, text in (("partial", "3 registro(s) esperados e 2 recebidos"), ("curl_error", "transferência")):
            with self.subTest(case=case):
                fasta, result = self.fetch(case)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(text, result.stderr)
                self.assertFalse(fasta.exists())
                self.assertFalse(fasta.with_suffix(".fa.ncbi.json").exists())

    def test_legacy_demo_does_not_reuse_unverified_cache_after_transfer_failure(self):
        fasta = self.work / "previous.fa"
        fasta.write_text(">old\nACGT\n", encoding="utf-8")
        before = fasta.read_bytes()
        result = self.command(["bash", "scripts/legacy/ptv/fetch_fasta.sh", str(fasta)], FIXTURE_NCBI_CASE="curl_error")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(fasta.read_bytes(), before)

    def index_tools(self, count, alias_script):
        self.tool("makeblastdb", '''set -eu
if [ "$1" = -version ]; then echo 'makeblastdb: fixture'; exit 0; fi
while [ "$#" -gt 0 ]; do
    if [ "$1" = -out ]; then shift; prefix="$1"; fi
    shift
done
cat >/dev/null
printf 'staged index\\n' > "${prefix}.nin"
''')
        self.tool("blastdbcmd", f"printf 'Database: fixture\\n  {count} sequences; 8 total bases\\n'\n")
        self.tool("blastdb_aliastool", alias_script)

    def previous_database(self):
        fasta = self.work / "data" / "ref" / "ptv.fa"
        fasta.parent.mkdir(parents=True)
        fasta.write_text(">old\nACGT\n", encoding="utf-8")
        alias = self.work / "blastdb" / "ptv.nal"
        alias.parent.mkdir()
        alias.write_text("previous alias\n", encoding="utf-8")
        return fasta, alias

    def test_index_count_mismatch_preserves_previous_reference_and_alias(self):
        fasta, alias = self.previous_database()
        self.index_tools(2, "exit 31\n")
        result = self.command(["bash", "scripts/ops/db_manager.sh", "setup-blast"], DB="ptv")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Contagem do índice BLAST: 2; contagem esperada: 3", result.stderr)
        self.assertEqual(fasta.read_text(encoding="utf-8"), ">old\nACGT\n")
        self.assertEqual(alias.read_text(encoding="utf-8"), "previous alias\n")
        self.assertFalse(fasta.with_suffix(".fa.ncbi.json").exists())

    def test_activation_failure_rolls_back_a_valid_download(self):
        fasta, alias = self.previous_database()
        self.index_tools(3, "exit 31\n")
        result = self.command(["bash", "scripts/ops/db_manager.sh", "setup-blast"], DB="ptv")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("BLAST alias creation failed", result.stderr)
        self.assertEqual(fasta.read_text(encoding="utf-8"), ">old\nACGT\n")
        self.assertEqual(alias.read_text(encoding="utf-8"), "previous alias\n")
        self.assertFalse(fasta.with_suffix(".fa.ncbi.json").exists())
