# SPDX-License-Identifier: GPL-3.0-or-later
"""Software identity that remains available in a package without a Git checkout."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tomllib


def source_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _commit_token(value: str) -> str:
    if not isinstance(value, str):
        return ""
    token = value.strip().splitlines()[0].strip() if value.strip() else ""
    if token and 7 <= len(token) <= 64 and all(character in "0123456789abcdef" for character in token):
        return token
    return ""


def _git_commit(root: Path) -> str:
    if not (root / ".git").exists():
        return ""
    try:
        completed = subprocess.run(
            # safe.directory: a checkout owned by another user (WSL reading /mnt/c) still identifies itself.
            ["git", "-c", f"safe.directory={root}", "-C", str(root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return ""
    return _commit_token(completed.stdout)


def source_commit(root: Path | None = None) -> str:
    """Return the Git commit of this source tree.

    A checkout uses ``git rev-parse``. A packaged desktop source tree has no
    ``.git`` and reads ``SOURCE_COMMIT``, which identifies the exact source
    snapshot used for that desktop build. ``RELEASE.json`` is a legacy fallback.
    """
    root = (root or source_root()).resolve()
    sha = _git_commit(root)
    if sha:
        return sha
    stamped = root / "SOURCE_COMMIT"
    if stamped.is_file():
        try:
            sha = _commit_token(stamped.read_text(encoding="utf-8"))
        except OSError:
            sha = ""
        if sha:
            return sha
    release = root / "RELEASE.json"
    if release.is_file():
        try:
            payload = json.loads(release.read_text(encoding="utf-8"))
            recorded = payload.get("source_commit") if isinstance(payload, dict) else None
        except (OSError, json.JSONDecodeError):
            recorded = None
        if isinstance(recorded, str):
            sha = _commit_token(recorded)
            if sha:
                return sha
    return "unavailable"


def software_version(root: Path | None = None) -> str:
    """Return the distribution version, not the frozen Evidence contract.

    ``VERSION`` stays ``2.0.0-alpha.2`` because that file is the evidence
    contract. ``RELEASE.json`` and ``pyproject.toml`` name the software.
    """
    root = (root or source_root()).resolve()
    release = root / "RELEASE.json"
    if release.is_file():
        try:
            payload = json.loads(release.read_text(encoding="utf-8"))
            value = payload.get("software_version") if isinstance(payload, dict) else None
        except (OSError, json.JSONDecodeError):
            value = None
        if isinstance(value, str) and value.strip():
            return value.strip()
    project = root / "pyproject.toml"
    if project.is_file():
        try:
            value = tomllib.loads(project.read_text(encoding="utf-8"))["project"]["version"]
        except (OSError, tomllib.TOMLDecodeError, KeyError):
            value = None
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "unavailable"


def desktop_build_identity(root: Path | None = None) -> dict[str, str]:
    """Identify the desktop candidate and its upstream base without guessing.

    Packaged source archives carry ``DESKTOP_BUILD.json``. In a checkout, the
    current Git commit and ``desktop/package.json`` identify the build instead.
    """
    root = (root or source_root()).resolve()
    unavailable = "unavailable"

    if not (root / ".git").exists():
        build = root / "DESKTOP_BUILD.json"
        if build.is_file():
            try:
                payload = json.loads(build.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                payload = None
            if isinstance(payload, dict):
                version = payload.get("desktop_version")
                commit = _commit_token(payload.get("desktop_commit", ""))
                upstream = _commit_token(payload.get("upstream_commit", ""))
                return {
                    "version": version.strip() if isinstance(version, str) and version.strip() else unavailable,
                    "commit": commit or unavailable,
                    "upstream_base_commit": upstream or unavailable,
                }

    version = unavailable
    package = root / "desktop" / "package.json"
    if package.is_file():
        try:
            value = json.loads(package.read_text(encoding="utf-8")).get("version")
        except (OSError, json.JSONDecodeError, AttributeError):
            value = None
        if isinstance(value, str) and value.strip():
            version = value.strip()

    base_commit = unavailable
    base = root / "desktop" / "BASE.json"
    if base.is_file():
        try:
            value = json.loads(base.read_text(encoding="utf-8")).get("commit")
        except (OSError, json.JSONDecodeError, AttributeError):
            value = None
        if isinstance(value, str):
            base_commit = _commit_token(value) or unavailable

    return {
        "version": version,
        "commit": _git_commit(root) or unavailable,
        "upstream_base_commit": base_commit,
    }


def build_identity(root: Path | None = None) -> dict[str, dict[str, str]]:
    """Return explicit desktop and engine identities for reports and receipts."""
    root = (root or source_root()).resolve()
    desktop = desktop_build_identity(root)
    return {
        "desktop": {"version": desktop["version"], "commit": desktop["commit"]},
        "engine": {
            "version": software_version(root),
            "commit": source_commit(root),
            "upstream_base_commit": desktop["upstream_base_commit"],
        },
    }
