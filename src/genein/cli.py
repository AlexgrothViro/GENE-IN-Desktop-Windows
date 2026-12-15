# SPDX-License-Identifier: GPL-3.0-or-later
"""Application command registration and exit-code propagation."""
from __future__ import annotations

import argparse
from importlib.metadata import PackageNotFoundError, version

from genein.evidence_graph.cli import register_commands as register_graph_commands
from genein.identity import software_version, source_commit
from genein.pipeline.cli import register_commands as register_pipeline_commands


def version_text() -> str:
    # The source tree names the software (RELEASE.json/pyproject.toml); the installed
    # distribution is only a fallback, so a checkout without pip install still answers.
    software = software_version()
    if software == "unavailable":
        try:
            software = version("genein")
        except PackageNotFoundError:
            pass
    return f"{software} (commit {source_commit()})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m genein",
        description="Gene-In — análise de sequências e revisão de evidências computacionais.",
    )
    parser.add_argument("--version", action="version", version=version_text())
    commands = parser.add_subparsers(dest="command", required=True)
    register_graph_commands(commands)
    register_pipeline_commands(commands)
    args = parser.parse_args(argv)
    return args.handler(args)
