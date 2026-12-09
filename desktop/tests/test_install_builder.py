# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the optional Builder installer with a fake runtime and tools."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "linux" / "install-builder.sh"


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
            (source / "third_party" / "genein-builder" / "src").mkdir(parents=True)
            (source / "third_party" / "builder-env.linux-64.explicit.txt").write_text("fixture\n", encoding="utf-8")
            executable(runtime / "env" / "bin" / "python",
                       'test "$2" = check && test "$(cat \"${GENEIN_BUILDER_BIN}.version\")" = ready\n')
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
            (source / "third_party" / "genein-builder" / "src").mkdir(parents=True)
            (source / "third_party" / "builder-env.linux-64.explicit.txt").write_text("fixture\n", encoding="utf-8")
            calls = root / "create.calls"
            executable(runtime / "env" / "bin" / "python", 'test "$2" = check\n')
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
