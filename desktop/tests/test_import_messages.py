# SPDX-License-Identifier: GPL-3.0-or-later
"""Importação recusada mostra uma mensagem curta em português, sem traceback (achado #7)."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
IMPORT_JOB = HERE / 'linux/import_job.py'


def fastq(path, mate, count=3):
    path.write_text(''.join(f'@read{i}/{mate}\n{"ACGT" * 10}\n+\n{"I" * 40}\n' for i in range(count)))


class ImportMessageTests(unittest.TestCase):
    def run_import(self, root, sample, sources):
        # The server runs the same command and shows its merged output in #import-status.
        return subprocess.run([sys.executable, str(IMPORT_JOB), str(root), sample, *map(str, sources)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'scripts/lib').mkdir(parents=True)
        (self.root / 'scripts/lib/input_validation.py').symlink_to(HERE.parent / 'scripts/lib/input_validation.py')

    def tearDown(self):
        self.tmp.cleanup()

    def assertClean(self, result, *expected):
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Traceback', result.stdout)
        self.assertNotIn('CalledProcessError', result.stdout)
        self.assertLessEqual(len(result.stdout.strip().splitlines()), 3, result.stdout)
        for text in expected:
            self.assertIn(text, result.stdout)
        self.assertFalse(list((self.root / 'data/raw').glob('*.fastq.gz')))

    def test_duplicated_copy_is_refused_with_guidance(self):
        r1 = self.root / 'S_R1.fastq'
        fastq(r1, 1)
        copy = self.root / 'S_R1 - Copia.fastq'
        shutil.copyfile(r1, copy)
        self.assertClean(self.run_import(self.root, 'DUP', [r1, copy]), 'mesmo conteúdo', 'Escolha')

    def test_swapped_mates_are_refused_with_guidance(self):
        r1, r2 = self.root / 'S_R1.fastq', self.root / 'S_R2.fastq'
        fastq(r1, 1)
        fastq(r2, 2)
        self.assertClean(self.run_import(self.root, 'SWAP', [r2, r1]), 'invertidos', 'Troque')

    def test_same_file_twice_is_refused_without_traceback(self):
        r1 = self.root / 'S_R1.fastq'
        fastq(r1, 1)
        self.assertClean(self.run_import(self.root, 'SAME', [r1, r1]), 'mesmo arquivo')

    def test_invalid_fastq_message_is_kept_without_traceback(self):
        bad = self.root / 'bad.fastq'
        bad.write_text('@r\nACGT\n-\nIIII\n')
        self.assertClean(self.run_import(self.root, 'BAD', [bad]), 'terceira linha')


    def test_corrupt_gzip_message_is_portuguese_only_and_names_the_file_once(self):
        bad = self.root / 'S_R1.fastq.gz'
        bad.write_bytes(b'\x1f\x8b\x08\x00' + b'\x00' * 40)
        result = self.run_import(self.root, 'GZ', [bad])
        self.assertClean(result, 'corrompido')
        self.assertNotIn('File looks corrupt', result.stdout)
        self.assertEqual(result.stdout.count(str(bad)), 1, result.stdout)

    def test_missing_file_names_the_requested_file(self):
        missing = self.root / 'nao' / 'existe' / 'S_R1.fastq'
        self.assertClean(self.run_import(self.root, 'MISS', [missing]), str(missing))

    def test_only_one_or_two_files_are_accepted(self):
        r1 = self.root / 'S_R1.fastq'
        fastq(r1, 1)
        self.assertClean(self.run_import(self.root, 'TRES', [r1, r1, r1]), 'um ou dois')
        self.assertClean(self.run_import(self.root, 'ZERO', []), 'um ou dois')


if __name__ == '__main__':
    unittest.main()
