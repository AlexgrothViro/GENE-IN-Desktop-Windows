# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

spec = importlib.util.spec_from_file_location(
    'probe_builder', Path(__file__).parents[1] / 'linux/builder_status.py',
)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class BuilderStatusTests(unittest.TestCase):
    def test_distinguishes_missing_incomplete_incompatible_and_ready(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(probe.builder_status(root)['state'], 'missing')
            prefix = root / 'builder-env'
            bin_dir = prefix / 'bin'
            bin_dir.mkdir(parents=True)
            self.assertEqual(probe.builder_status(root)['state'], 'incomplete')
            binary = bin_dir / 'genein-builder'
            binary.write_text('#!/bin/sh\nexit 9\n')
            binary.chmod(0o755)
            self.assertEqual(probe.builder_status(root)['state'], 'unverified')

            binary.write_text('#!/bin/sh\n[ "$1" = --version ] || exit 9\necho genein-builder 1.2.0\n')
            result = probe.builder_status(root)
            self.assertEqual((result['state'], result['version'], result['expected_version']),
                             ('incompatible', '1.2.0', '1.1.0'))
            self.assertIn('Instalar Builder', result['message'])
            binary.write_text('#!/bin/sh\n[ "$1" = --version ] || exit 9\necho genein-builder 1.1.0\n')
            self.assertEqual(probe.builder_status(root)['state'], 'incomplete')
            for tool in ('minimap2', 'megahit'):
                path = bin_dir / tool
                path.touch()
                path.chmod(0o755)
            (prefix / '.builder-ready').touch()
            self.assertEqual(probe.builder_status(root)['state'], 'ready')
