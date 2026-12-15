#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .common import read_tsv, write_json_atomic, write_text_atomic
    from .activation_policy import conclusion_for, load_public_activation_policy, policy_identity
    from .evidence_contract import evidence_label, promote_for_public_output, validate_document
    from .graded_evidence import negative_reference_support, render_grades
except ImportError:
    from common import read_tsv, write_json_atomic, write_text_atomic
    from activation_policy import conclusion_for, load_public_activation_policy, policy_identity
    from evidence_contract import evidence_label, promote_for_public_output, validate_document
    from graded_evidence import negative_reference_support, render_grades


def main() -> None:
    parser = argparse.ArgumentParser(description="Create batch-level Evidence V2 summary")
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--run-map", required=True)
    parser.add_argument("--statuses", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    policy = load_public_activation_policy()
    identity = policy_identity(policy)
    statuses = {row["sample_id"]: row for row in read_tsv(args.statuses)}
    roles = {row["sample_id"]: row["role"] for row in read_tsv(args.root / "batch_manifest.tsv")}
    evidence = {}
    samples = []
    for row in read_tsv(args.run_map):
        path = args.root / "samples" / row["sample_id"] / "sample_evidence.json"
        data = validate_document(json.loads(path.read_text(encoding="utf-8", errors="strict")))
        evidence[row["sample_id"]] = data
        sample_identity = {field: data[field] for field in identity}
        if sample_identity != identity:
            raise ValueError(f"sample {row['sample_id']} policy identity does not match batch policy")
        samples.append({
            "sample_id": row["sample_id"], "child_run_id": row["run_id"],
            "execution_status": data["execution_status"], "analysis_outcome": data["analysis_outcome"],
            "evidence_level": data["evidence_level"],
            "evidence_label": evidence_label(data),
            "reported_conclusion": data["reported_conclusion"],
            "specificity_status": data["specificity"].get("status", "NOT_EVALUATED"),
            "coverage_status": data["coverage"].get("status", "NOT_EVALUATED"),
            "control_status": data["controls"].get("status", "NOT_EVALUATED"),
            "control_metrics": statuses.get(row["sample_id"], {}),
            "caveats": data["caveats"], "promotion_gates": data["promotion_gates"],
            **sample_identity,
        })
    value = {
        "schema_version": "2.0", "pipeline_version": "2.0.0-alpha.2",
        "run_id": args.run_id, "batch_id": args.batch_id,
        **identity,
        "shadow_mode": policy["shadow_mode"],
        "reported_conclusion": conclusion_for(policy, "EVIDENCE_RECOVERED"),
        "samples": samples,
    }
    write_json_atomic(args.out, promote_for_public_output(value, policy=policy))
    lines = [
        "# Gene-In Desktop — Relatório de evidências do lote", "",
        "Aplicativo 0.2.1 · Motor incorporado 2.1.1+desktop.0.2.1", "",
        "> **Interpretação.** Os candidatos requerem revisão humana. A similaridade, por si só, não estabelece presença, origem ou espécie. A ausência de candidatos não exclui a presença do alvo.\n>\n> **Em espera.** Permanecem em revisão a distinção entre cobertura local e genômica, a distinção entre similaridade compartilhada e sinal específico em múltiplas regiões e a avaliação de controles com suporte zero.\n>\n> **Em desenvolvimento.** Remapeamento e comparação competitiva (decoy). O registro de uso desses recursos descreve a execução. Ainda não há estimativa de desempenho para esta versão em amostras reais.", "",
        "**Como ler a tabela**\n\nCada linha corresponde a uma amostra. A legenda descreve códigos possíveis e não indica que tenham ocorrido neste lote. `NOT_EVALUATED` indica que não houve avaliação. `NA` indica um valor indisponível. Apenas um zero medido representa uma contagem nula.", "",
        "| Amostra | Resultado da análise | Recuperação | Especificidade no painel | Cobertura | Controle |",
        "|---|---|---|---|---|---|",
    ]
    for item in samples:
        lines.append(
            f"| {item['sample_id']} | {item['analysis_outcome']} | {item['evidence_label']} | "
            f"{item['specificity_status']} | {item['coverage_status']} | {item['control_status']} |"
        )
    negatives = {sample: data for sample, data in evidence.items() if roles[sample].startswith("negative_")}
    for sample, data in evidence.items():
        negative_support = negative_reference_support(doc for key, doc in negatives.items() if key != sample)
        lines.extend(("", f"## Amostra {sample}", "",
                      render_grades(data, negative_support=negative_support, control_metrics=statuses.get(sample))))
    write_text_atomic(args.report, "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
