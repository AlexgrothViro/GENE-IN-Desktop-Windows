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


INSTALL_LABEL = 'Instalar montador Gene-In Builder…'
UPDATE_LABEL = 'Atualizar montador Gene-In Builder…'
SETUP_HTML = Path(__file__).parents[1] / 'ui/setup.html'


def installed_builder(root, version):
    prefix = root / 'builder-env'
    (prefix / 'bin').mkdir(parents=True)
    binary = prefix / 'bin/genein-builder'
    binary.write_text(f'#!/bin/sh\n[ "$1" = --version ] || exit 9\necho genein-builder {version}\n')
    binary.chmod(0o755)
    for tool in ('minimap2', 'megahit'):
        (prefix / 'bin' / tool).touch()
        (prefix / 'bin' / tool).chmod(0o755)
    (prefix / '.builder-ready').touch()


class BuilderStatusTests(unittest.TestCase):
    def test_older_accepted_builder_is_outdated_and_offers_the_update(self):
        with TemporaryDirectory() as directory:
            installed_builder(Path(directory), '1.0.2')
            result = probe.builder_status(directory)
            self.assertEqual(result['state'], 'outdated')
            self.assertEqual(result['version'], '1.0.2')
            self.assertIn(UPDATE_LABEL, result['message'])
            self.assertIn(result['expected_version'], result['message'])
            # Still an accepted version: analyses with it keep working until the update.
            self.assertTrue(probe.builder_usable(result))

    def test_every_message_uses_the_button_label_of_the_setup_screen(self):
        html = SETUP_HTML.read_text(encoding='utf-8')
        self.assertIn(f'>{INSTALL_LABEL}</button>', html)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            messages = [probe.builder_status(root)['message']]
            (root / 'builder-env').mkdir()
            messages.append(probe.builder_status(root)['message'])
            for message in messages:
                self.assertIn(INSTALL_LABEL, message)
                self.assertNotIn('Instalar Builder', message)
                self.assertIn('Gene-In Builder', message)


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
                             ('incompatible', '1.2.0', '1.1.1'))
            self.assertIn(INSTALL_LABEL, result['message'])
            binary.write_text('#!/bin/sh\n[ "$1" = --version ] || exit 9\necho genein-builder 1.1.1\n')
            self.assertEqual(probe.builder_status(root)['state'], 'incomplete')
            for tool in ('minimap2', 'megahit'):
                path = bin_dir / tool
                path.touch()
                path.chmod(0o755)
            (prefix / '.builder-ready').touch()
            self.assertEqual(probe.builder_status(root)['state'], 'ready')
