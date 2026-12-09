#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Valida cada sample_evidence.json das rodadas com o validador dos dois repositórios.

Uso: contrato_cruzado.py DESKTOP_REPO MOTOR_REPO SAIDA [SAIDA ...]
Cada validador roda em um processo próprio, com scripts/evidence do seu repositório.
"""
import json
import subprocess
import sys
from pathlib import Path

CHECK = r"""
import json, sys
sys.path.insert(0, ".")
from evidence_contract import validate_document
for path in sys.argv[1:]:
    try:
        validate_document(json.load(open(path, encoding="utf-8")))
        print(json.dumps([path, None]))
    except Exception as error:
        print(json.dumps([path, f"{type(error).__name__}: {error}"]))
"""


def main() -> int:
    repos = {"desktop": Path(sys.argv[1]), "motor": Path(sys.argv[2])}
    documents = sorted(str(p) for root in sys.argv[3:] for p in Path(root).glob("out/*/*/runs/*/sample_evidence.json"))
    refused = 0
    for name, repo in repos.items():
        result = subprocess.run([sys.executable, "-I", "-c", CHECK, *documents], cwd=repo / "scripts" / "evidence",
                                capture_output=True, text=True, check=True)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        bad = [(path, error) for path, error in rows if error]
        refused += len(bad)
        print(f"validador {name}: {len(rows) - len(bad)}/{len(rows)} aceitos")
        for path, error in bad:
            print(f"  recusa {path}: {error}")
    return 1 if refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
