#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Serviços do painel de um repositório lendo execuções produzidas pelo outro.

Uso: painel_api.py RAIZ_LEITOR SAIDA_PRODUTOR
RAIZ_LEITOR é uma cópia descartável (worktree) do repositório que lê; o conteúdo de
results/evidence nela é substituído pelas execuções locais e NCBI de SAIDA_PRODUTOR.
Imprime, por execução, a inspeção, o veredito lido, o resumo, as tabelas e os artefatos.
"""
import json, shutil, sys, traceback
from pathlib import Path

reader_root, producer_out = Path(sys.argv[1]), Path(sys.argv[2])
evidence = reader_root / "results" / "evidence"
shutil.rmtree(evidence, ignore_errors=True)
for db in ("local", "ncbi"):
    for part in ("state", "runs"):
        shutil.copytree(producer_out / db / part, evidence / part, dirs_exist_ok=True)
sys.path[:0] = [str(reader_root / "scripts" / "lib"), str(reader_root / "scripts" / "evidence")]
from evidence_dashboard import EvidenceDashboardService, ARTIFACTS
from evidence_analytics import EvidenceAnalyticsService, DATASETS

service = EvidenceDashboardService(reader_root)
analytics = EvidenceAnalyticsService(service)
runs = sorted(p.stem for p in (evidence / "state").glob("*.json"))
report = []
for run in runs:
    row = {"run": run}
    try:
        inspection = service.inspect_run(run)
        row["status"] = inspection["status"]
        row["errors"] = inspection["errors"][:3]
        result = service.result(run)
        ev = result.get("evidence_v2") or {}
        row["outcome"] = ev.get("analysis_outcome")
        row["unique_templates"] = (ev.get("metrics") or {}).get("unique_templates", "<ausente>")
        if inspection["valid_alpha2"]:
            summary = analytics.summary(run)
            row["summary_valid"] = summary["validation"]["valid"]
            row["datasets"] = {name: analytics.dataset(run, name, offset=0, limit=500)["total"] for name in DATASETS}
            missing = []
            for name in ARTIFACTS:
                try:
                    service.artifact(run, name)
                except FileNotFoundError:
                    missing.append(name)
            row["artifacts_missing"] = missing
    except Exception as exc:
        row["exception"] = f"{type(exc).__name__}: {exc}"
        row["trace"] = traceback.format_exc().splitlines()[-4:]
    report.append(row)
by_db = {}
for run in runs:
    by_db.setdefault(run.split("-")[1], []).append(run)
compare = {}
for db, ids in by_db.items():
    try:
        payload = analytics.compare(ids[:4])
        compare[db] = {"runs": len(payload.get("runs", [])), "compatibility": payload.get("compatibility", {}).get("status")}
    except Exception as exc:
        compare[db] = f"{type(exc).__name__}: {exc}"
print(json.dumps({"runs": report, "compare": compare}, ensure_ascii=False, indent=1, default=str))
