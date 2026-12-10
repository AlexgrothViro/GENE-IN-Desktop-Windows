# SPDX-License-Identifier: GPL-3.0-or-later
"""Escolha de arquivo fora do disco do Windows ou inexistente: recusa em português (achado C8, 10/12/2026)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('desktop_server_sources', Path(__file__).parents[1] / 'linux/server.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ImportSourcesTests(unittest.TestCase):
    def assertRefused(self, payload, *expected):
        with self.assertRaises(ValueError) as caught:
            module.import_sources(payload)
        message = str(caught.exception)
        for english in ('subpath', 'No such file', 'Errno'):
            self.assertNotIn(english, message)
        for text in expected:
            self.assertIn(text, message)

    def test_file_inside_linux_is_refused_in_portuguese(self):
        with tempfile.TemporaryDirectory() as tmp:
            fastq = Path(tmp) / 'S_R1.fastq.gz'
            fastq.write_bytes(b'')
            self.assertRefused({'r1': str(fastq), 'single': True}, 'disco do Windows')

    def test_missing_file_is_refused_in_portuguese(self):
        self.assertRefused({'r1': '/mnt/c/nao/existe/S_R1.fastq.gz', 'single': True},
                           'não encontrado', '/mnt/c/nao/existe/S_R1.fastq.gz')


if __name__ == '__main__':
    unittest.main()
