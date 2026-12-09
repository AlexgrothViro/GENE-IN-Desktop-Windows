# SPDX-License-Identifier: GPL-3.0-or-later
"""cleanup.sh may remove incomplete dependency prefixes and nothing else."""
import fcntl
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'linux/cleanup.sh'
RUNTIME = 'a'*64
OTHER = 'b'*64


def run(mode, home):
    return subprocess.run(['bash', str(SCRIPT), mode, str(home)], capture_output=True, text=True)


class CleanupTests(unittest.TestCase):
    def tree(self, home):
        """Two interrupted prefixes among everything that must survive."""
        keep, remove = [], []
        def write(relative, content='data'):
            path = home/relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            return path
        remove.append(write(f'runtimes/{RUNTIME}/env.interrupted.1700000000000000000/bin/python', 'x'*1000))
        remove.append(write(f'runtimes/{OTHER}/env.interrupted.42/lib/file', 'y'*500))
        remove.append(write(f'runtimes/{RUNTIME}/builder-env.interrupted.1700000000000000001/bin/minimap2', 'z'*300))
        keep.append(write(f'runtimes/{RUNTIME}/builder-env/bin/genein-builder'))      # the active Builder
        keep.append(write(f'runtimes/{RUNTIME}/other-env.interrupted.3/file'))         # not a known prefix
        keep.append(write(f'runtimes/{RUNTIME}/env/bin/python'))
        keep.append(write(f'runtimes/{RUNTIME}/.ready'))
        keep.append(write(f'runtimes/{RUNTIME}/mamba/pkgs/cache'))
        keep.append(write(f'runtimes/{RUNTIME}/env.interrupted.backup/file'))      # not the quarantine pattern
        keep.append(write(f'runtimes/not-a-runtime/env.interrupted.7/file'))       # parent is not an identity
        keep.append(write(f'runtimes/{RUNTIME}/nested/env.interrupted.8/file'))    # wrong depth
        keep.append(write(f'apps/{RUNTIME}/data/raw/sample.fastq.gz'))
        keep.append(write(f'apps/{RUNTIME}/env.interrupted.9/file'))
        keep.append(write('work/data/raw/sample.fastq.gz'))
        keep.append(write('work/results/run/report.tsv'))
        outside = write('outside/precious')
        keep.append(outside)
        os.symlink(outside.parent, home/f'runtimes/{RUNTIME}/env.interrupted.5')    # a link is never followed
        return keep, remove

    def test_measure_counts_only_quarantined_prefixes_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            keep, remove = self.tree(home)
            result = run('measure', home)
            self.assertEqual(result.returncode, 0, result.stderr)
            size, count = map(int, result.stdout.split())
            self.assertEqual(count, 3)
            self.assertGreaterEqual(size, 1800)
            self.assertTrue(all(path.exists() for path in keep+remove))

    def test_remove_deletes_only_quarantined_prefixes(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            keep, remove = self.tree(home)
            result = run('remove', home)
            self.assertEqual((result.returncode, result.stdout.strip()), (0, '3'), result.stderr)
            self.assertFalse(any(path.exists() for path in remove))
            self.assertTrue(all(path.exists() for path in keep))
            self.assertTrue((home/f'runtimes/{RUNTIME}/env.interrupted.5').is_symlink())
            self.assertEqual(run('measure', home).stdout.split(), ['0', '0'])

    def test_remove_refuses_while_a_session_or_preparation_holds_the_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            keep, remove = self.tree(home)
            with (home/'work/.desktop.lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                result = run('remove', home)
            self.assertEqual(result.returncode, 2)
            self.assertIn('Encerre o painel', result.stderr)
            self.assertTrue(all(path.exists() for path in keep+remove))

    def test_empty_or_missing_tree_and_unknown_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.assertEqual(run('measure', home).stdout.split(), ['0', '0'])
            self.assertEqual(run('remove', home).stdout.strip(), '0')
            self.assertEqual(run('erase', home).returncode, 2)

    def test_linked_runtimes_directory_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            target = home/'elsewhere'/RUNTIME/'env.interrupted.1'
            target.mkdir(parents=True)
            os.symlink(home/'elsewhere', home/'runtimes')
            (home/'work').mkdir()
            self.assertEqual(run('remove', home).stdout.strip(), '0')
            self.assertTrue(target.is_dir())


if __name__ == '__main__':
    unittest.main()
