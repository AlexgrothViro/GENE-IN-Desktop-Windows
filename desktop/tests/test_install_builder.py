# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the optional Builder installer with a fake runtime and tools."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "linux" / "install-builder.sh"


VENDORED = "1.1.0"
# Fake runtime python: `builder_adapter.py check` answers with the version stored next to the fake binary.
CHECK_PRINTS_VERSION = ('test "$2" = check || exit 9\n'
                        'version="$(cat "${GENEIN_BUILDER_BIN}.version" 2>/dev/null || echo 1.1.0)"\n'
                        'printf \'{"available": true, "version": "%s"}\\n\' "$version"\n')


def vendored_source(source: Path, version: str = VENDORED) -> None:
    package = source / "third_party" / "genein-builder" / "src" / "genein_builder"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")
    (source / "third_party" / "builder-env.linux-64.explicit.txt").write_text("fixture\n", encoding="utf-8")


def executable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + text, encoding="utf-8")
    path.chmod(0o755)


@unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requires a Unix shell")
class BuilderInstallationTests(unittest.TestCase):
    def test_failed_validation_preserves_the_prefix_and_retry_rebuilds_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, runtime = root / "source", root / "runtime"
            target = runtime / "builder-env"
            vendored_source(source)
            executable(runtime / "env" / "bin" / "python",
                       'test "$2" = check && test "$(cat \"${GENEIN_BUILDER_BIN}.version\")" = ready && '
                       'echo \'{"available": true, "version": "1.1.0"}\'\n')
            executable(runtime / "bin" / "micromamba", '''set -eu
mkdir -p "$4/bin"
for tool in python genein-builder minimap2 megahit; do
  printf '#!/bin/sh\\nexit 0\\n' > "$4/bin/$tool"
  chmod +x "$4/bin/$tool"
done
printf '%s\\n' "$FIXTURE_VERSION" > "$4/bin/genein-builder.version"
''')
            def install(version):
                return subprocess.run(["bash", str(SCRIPT), str(source), str(runtime)],
                                      env={**os.environ, "FIXTURE_VERSION": version}, capture_output=True)

            self.assertNotEqual(install("invalid").returncode, 0)
            self.assertFalse((target / ".builder-ready").exists())
            self.assertEqual(install("ready").returncode, 0)
            self.assertTrue((target / ".builder-ready").is_file())
            archived, = runtime.glob("builder-env.interrupted.*")
            self.assertEqual((archived / "bin/genein-builder.version").read_text().strip(), "invalid")

    def test_optional_installer_uses_the_active_runtime_and_reuses_installed_builder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            runtime = root / "runtime"
            vendored_source(source)
            calls = root / "create.calls"
            executable(runtime / "env" / "bin" / "python", CHECK_PRINTS_VERSION)
            executable(runtime / "bin" / "micromamba", '''set -eu
test "$1" = create
test "$3" = --prefix
test "$4" = "$FIXTURE_RUNTIME/builder-env"
printf 'create\\n' >> "$FIXTURE_CALLS"
mkdir -p "$4/bin"
for tool in python genein-builder minimap2 megahit; do
  printf '#!/bin/sh\\nexit 0\\n' > "$4/bin/$tool"
  chmod +x "$4/bin/$tool"
done
''')
            for _ in range(2):
                result = subprocess.run(["bash", str(SCRIPT), str(source), str(runtime)],
                                        env={**os.environ, "FIXTURE_RUNTIME": str(runtime), "FIXTURE_CALLS": str(calls)},
                                        text=True, capture_output=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls.read_text(encoding="utf-8").splitlines(), ["create"])
            self.assertTrue((runtime / "builder-env" / ".builder-ready").is_file())


FAKE_MICROMAMBA = '''set -eu
printf '%s\\n' "${MAMBA_ROOT_PREFIX:-unset}" >> "$FIXTURE_ROOTS"
case "${FIXTURE_MODE:-ok}" in
  offline) echo "critical libmamba Could not resolve host: conda.anaconda.org" >&2; exit 1 ;;
  slow) sleep 30 ;;
esac
mkdir -p "$4/bin"
for tool in python genein-builder minimap2 megahit; do
  printf '#!/bin/sh\\nexit 0\\n' > "$4/bin/$tool"
  chmod +x "$4/bin/$tool"
done
printf '%s\\n' "${FIXTURE_VERSION:-1.1.0}" > "$4/bin/genein-builder.version"
'''


@unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requires a Unix shell")
class BuilderInstallationRevisionTests(unittest.TestCase):
    """Achados #8, #14 e #15 do parecer de 10/12/2026."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source, self.runtime = self.root / "source", self.root / "runtime"
        self.home = self.root / "home"
        self.home.mkdir()
        vendored_source(self.source)
        executable(self.runtime / "env" / "bin" / "python", CHECK_PRINTS_VERSION)
        executable(self.runtime / "bin" / "micromamba", FAKE_MICROMAMBA)
        self.roots = self.root / "roots"

    def tearDown(self):
        self.tmp.cleanup()

    def env(self, **extra):
        env = {key: value for key, value in os.environ.items() if key != "MAMBA_ROOT_PREFIX"}
        env.update({"HOME": str(self.home), "FIXTURE_ROOTS": str(self.roots)}, **extra)
        return env

    def install(self, *args, timeout=20, **extra):
        return subprocess.run(["bash", str(SCRIPT), str(self.source), str(self.runtime), *args],
                              env=self.env(**extra), text=True, capture_output=True, timeout=timeout)

    def test_package_cache_stays_inside_the_runtime(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.roots.read_text().split(), [str(self.runtime / "mamba")])
        self.assertFalse((self.home / "micromamba").exists())
        # An inherited MAMBA_ROOT_PREFIX does not move the cache out of the runtime either.
        (self.runtime / "builder-env").rename(self.root / "old")
        self.install(MAMBA_ROOT_PREFIX=str(self.home / "micromamba"))
        self.assertEqual(self.roots.read_text().split()[-1], str(self.runtime / "mamba"))

    def test_insufficient_space_is_refused_before_downloading(self):
        result = self.install(GENEIN_BUILDER_MIN_FREE_GIB="999999")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Espaço insuficiente", result.stderr)
        self.assertIn("Gene-In Builder", result.stderr)
        self.assertFalse(self.roots.exists(), "micromamba não pode rodar sem espaço")

    def test_second_installation_does_not_wait_on_the_lock(self):
        import fcntl
        self.runtime.mkdir(exist_ok=True)
        with open(self.runtime / ".builder-install.lock", "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            result = self.install(timeout=10)
        self.assertEqual(result.returncode, 4)
        self.assertIn("Já existe uma instalação do Gene-In Builder em andamento", result.stderr)
        self.assertFalse(self.roots.exists())

    def test_offline_download_failure_has_a_friendly_message(self):
        result = self.install(FIXTURE_MODE="offline")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("internet", result.stderr)
        self.assertIn("ambiente principal", result.stderr)
        self.assertFalse((self.runtime / "builder-env" / ".builder-ready").exists())

    def installed(self, version):
        """A Builder prefix that a previous Desktop installed and marked ready."""
        target = self.runtime / "builder-env"
        for tool in ("python", "genein-builder", "minimap2", "megahit"):
            executable(target / "bin" / tool, "exit 0\n")
        (target / "bin/genein-builder.version").write_text(version + "\n")
        (target / ".builder-ready").touch()

    def test_outdated_builder_is_updated_and_the_old_prefix_removed(self):
        self.installed("1.0.2")
        self.assertEqual((self.runtime / "builder-env/bin/genein-builder.version").read_text().strip(), "1.0.2")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1.0.2", result.stdout + result.stderr)
        self.assertEqual((self.runtime / "builder-env/bin/genein-builder.version").read_text().strip(), VENDORED)
        self.assertTrue((self.runtime / "builder-env/.builder-ready").is_file())
        self.assertEqual(list(self.runtime.glob("builder-env.*")), [])
        # The vendored version already installed is reused, not rebuilt.
        before = self.roots.read_text()
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(self.roots.read_text(), before)

    def test_failed_update_restores_the_previous_builder(self):
        self.installed("1.0.2")
        result = self.install(FIXTURE_MODE="offline")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.runtime / "builder-env/bin/genein-builder.version").read_text().strip(), "1.0.2")
        self.assertTrue((self.runtime / "builder-env/.builder-ready").is_file())
        self.assertIn("anterior", result.stderr)

    def test_cancel_stops_the_installation_through_its_operation_record(self):
        import time
        operation = "0123abcd-0000-4000-8000-00000000beef"
        process = subprocess.Popen(["setsid", "--wait", "bash", str(SCRIPT), str(self.source), str(self.runtime), operation],
                                   env=self.env(FIXTURE_MODE="slow"), text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        record = self.runtime / f".builder-install-{operation}"
        deadline = time.monotonic() + 10
        while not (record.is_file() and self.roots.exists()) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(record.is_file())
        cancel = subprocess.run(["bash", str(SCRIPT.with_name("cancel-prepare.sh")), operation, str(self.runtime)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(cancel.returncode, 0, cancel.stderr)
        _, stderr = process.communicate(timeout=10)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("cancelada", stderr)
        self.assertFalse(record.exists())
        self.assertFalse((self.runtime / "builder-env" / ".builder-ready").exists())
        # The lock was released: a new attempt is not refused as concurrent.
        self.assertNotEqual(self.install().returncode, 4)
