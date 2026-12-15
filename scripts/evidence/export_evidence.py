#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .activation_policy import (
        load_experimental_activation_policy,
        load_public_activation_policy,
    )
    from .common import write_text_atomic
    from .evidence_contract import evidence_label, promote_for_public_output, public_review_label
except ImportError:
    from activation_policy import (
        load_experimental_activation_policy,
        load_public_activation_policy,
    )
    from common import write_text_atomic
    from evidence_contract import evidence_label, promote_for_public_output, public_review_label


def _load_policy(args: argparse.Namespace) -> dict | None:
    """Resolve --activation-policy/--experimental-activation-policy, if given.

    Both public and experimental policies validate identically (Astra: the
    same technical completion path for experiments and public runs); the
    only difference is which record is authoritative for this export. When
    neither flag is given, ``None`` preserves the historical default of
    validating against the active public policy.
    """
    if getattr(args, "experimental_activation_policy", None):
        return load_experimental_activation_policy(
            args.experimental_activation_policy, profiles_path=args.profiles,
        )
    if getattr(args, "activation_policy", None):
        return load_public_activation_policy(args.activation_policy, profiles_path=args.profiles)
    return None


def _param(data: dict, key: str) -> str:
    provenance = data.get("provenance")
    parameters = provenance.get("parameters") if isinstance(provenance, dict) else None
    if not isinstance(parameters, dict) or key not in parameters or parameters[key] in ("", None):
        return "não verificado"
    return str(parameters[key])


def _short_arm_block(data: dict) -> str:
    return "\n".join([
        f"- Busca complementar de fragmentos 20–100 pb executada: {_param(data, 'supplement_short_search_executed')}",
        f"- Estado da busca complementar: {_param(data, 'supplement_short_search_state')}",
        f"- Queries curtas consultadas: {_param(data, 'supplement_short_search_query_count')}",
        f"- Alinhamentos brutos (não equivalem a identificação viral): {_param(data, 'supplement_short_search_raw_hit_rows')}",
        f"- Origem da observação: {_param(data, 'supplement_short_search_origin')}",
        "- Os campos seguintes descrevem separadamente a extração de contigs curtos do perfil C e o resgate de reads.",
        f"- Modo de fragmento curto solicitado: {_param(data, 'short_fragment_mode_requested')}",
        f"- Modo de fragmento curto executado: {_param(data, 'short_fragment_mode_executed')}",
        f"- Estado do modo: {_param(data, 'short_fragment_mode_state')}",
        f"- Motivo do modo: {_param(data, 'short_fragment_mode_reason')}",
        f"- BLAST curto solicitado: {_param(data, 'short_fragment_blast_requested')}",
        f"- BLAST curto executado: {_param(data, 'short_fragment_blast_executed')}",
        f"- Estado do BLAST curto: {_param(data, 'short_fragment_blast_state')}",
        f"- Motivo do BLAST curto: {_param(data, 'short_fragment_blast_reason')}",
        f"- Resgate solicitado: {_param(data, 'read_rescue_requested')}",
        f"- Resgate executado: {_param(data, 'read_rescue_executed')}",
        f"- Estado do resgate: {_param(data, 'read_rescue_state')}",
        f"- Motivo do resgate: {_param(data, 'read_rescue_reason')}",
    ])

def _flatten(value: dict, prefix: str = "") -> list[tuple[str, object]]:
    rows: list[tuple[str, object]] = []
    for name, item in sorted(value.items()):
        key = f"{prefix}.{name}" if prefix else name
        if isinstance(item, dict):
            rows.extend(_flatten(item, key))
        else:
            rows.append((key, item))
    return rows


def _cell(value: object) -> str:
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).replace("|", "\\|").replace("`", "\\`").replace("\n", " ")


def _origin_label(value: object) -> str:
    return {
        "user_cli": "alterado pelo usuário (interface/linha de comando)",
        "user_environment": "alterado pelo usuário (ambiente)",
        "user_config": "alterado pelo usuário (configuração)",
        "default": "padrão",
        "derived_from_analysis_profile": "derivado do perfil de análise",
        "derived_from_search_profile": "derivado do perfil de busca",
        "derived_from_database_and_short_fragment_settings": "derivado da configuração do banco e de fragmentos",
        "public_policy": "política pública padrão",
        "experimental_policy": "política experimental selecionada",
        "blast_routing_provenance": "proveniência do roteamento BLAST",
        "execution_context": "contexto desta execução",
        "derived_or_tool_reported": "derivado ou informado pela ferramenta",
        "not_applicable": "não aplicável",
        "not_recorded": "não registrada",
    }.get(value, str(value))


def render_provenance(provenance: dict) -> str:
    """Render build, database, and effective-parameter identity for a reader."""
    if not isinstance(provenance, dict) or not provenance:
        return "## Proveniência da execução\n\n- Não registrada.\n"

    lines = ["## Proveniência da execução", ""]
    identity = provenance.get("build_identity", {})
    if isinstance(identity, dict) and identity:
        lines.extend([
            "### Identidade do programa", "",
            "| Componente | Versão | Commit |",
            "|---|---|---|",
        ])
        for key, label in (("desktop", "Desktop"), ("engine", "Motor")):
            item = identity.get(key, {})
            lines.append(
                f"| {label} | {_cell(item.get('version', 'não avaliado'))} | "
                f"{_cell(item.get('commit', 'não avaliado'))} |"
            )
        base_commit = identity.get("engine", {}).get("upstream_base_commit")
        if base_commit:
            lines.extend(["", f"- Commit-base upstream do motor: `{_cell(base_commit)}`"])
    else:
        lines.extend(["### Identidade do programa", "", "- Não registrada."])
    lines.extend([
        "",
        f"- SHA-256 da configuração do pipeline: `{_cell(provenance.get('pipeline_config_sha256') or 'não avaliado')}`",
        f"- SHA-256 da configuração Evidence: `{_cell(provenance.get('config_sha256') or 'não avaliado')}`",
    ])

    databases = provenance.get("database_identities")
    if not isinstance(databases, dict) or not databases:
        database = provenance.get("database_identity", {})
        databases = {"primary": database} if isinstance(database, dict) else {}
    lines.extend(["", "### Banco efetivamente utilizado", ""])
    if not databases or all(
        not isinstance(item, dict) or item.get("status") == "not_recorded"
        for item in databases.values()
    ):
        lines.append("- Identidade e hashes do banco: não registrados nesta execução.")
    else:
        origins = provenance.get("parameter_origins", {})
        pipeline_origins = origins.get("pipeline", {}) if isinstance(origins, dict) else {}
        for database_key, database in sorted(databases.items()):
            if not isinstance(database, dict) or database.get("status") == "not_recorded":
                continue
            origin_key = "database" if database_key == "primary" else "composite_database"
            origin = pipeline_origins.get(origin_key, "não registrada") if isinstance(pipeline_origins, dict) else "não registrada"
            label = "Banco principal" if database_key == "primary" else "Banco competitivo"
            lines.extend([
                "", f"#### {label}", "",
                f"- Prefixo BLAST: `{_cell(database.get('blast_db', 'não avaliado'))}`",
                f"- Origem da seleção: `{_cell(_origin_label(origin))}`",
                f"- Geração: `{_cell(database.get('generation_id', 'não avaliado'))}`",
                f"- SHA-256 do manifesto: `{_cell(database.get('manifest_sha256', 'não avaliado'))}`",
                f"- SHA-256 do conjunto de índices: `{_cell(database.get('index_set_sha256', 'não avaliado'))}`",
            ])
            files = database.get("index_files", {})
            if isinstance(files, dict) and files:
                lines.extend([
                    "", "| Arquivo do índice | Tamanho | SHA-256 |",
                    "|---|---:|---|",
                ])
                for name, record in sorted(files.items()):
                    if not isinstance(record, dict):
                        continue
                    lines.append(
                        f"| `{_cell(name)}` | {_cell(record.get('size', 'não avaliado'))} | "
                        f"`{_cell(record.get('sha256', 'não avaliado'))}` |"
                    )

    parameters = provenance.get("effective_parameters")
    if not isinstance(parameters, dict) or not parameters:
        parameters = provenance.get("parameters", {})
    origins = provenance.get("parameter_origins", {})
    flat_origins = dict(_flatten(origins)) if isinstance(origins, dict) else {}
    if isinstance(parameters, dict) and parameters:
        lines.extend([
            "", "### Parâmetros efetivos", "",
            "| Parâmetro | Valor | Origem |",
            "|---|---|---|",
        ])
        for name, value in _flatten(parameters):
            source = flat_origins.get(
                name, flat_origins.get(name.rsplit(".", 1)[0], "não registrada"),
            )
            lines.append(f"| `{_cell(name)}` | {_cell(value)} | {_cell(_origin_label(source))} |")
    else:
        lines.extend(["", "### Parâmetros efetivos", "", "- Não registrados."])
    return "\n".join(lines) + "\n"


# Readable names in the report only; the recorded value (e.g. ASSEMBLER=builder) is not changed.
ASSEMBLER_LABELS = {"consensus": "MULTI — SPAdes, metaSPAdes e Velvet", "builder": "Gene-In Builder"}
# --builder-dir and --contigs keep the configured ASSEMBLER, but no assembler of the pipeline ran.
IMPORTED_INPUT_LABELS = {"BUILDER": "Gene-In Builder (saída importada)", "CONTIGS": "Nenhum (contigs fornecidos)"}


def execution_choices(data):
    """Assembler and competitive-database (decoy) setting as recorded in provenance.

    The decoy wording matches the run comparison in the dashboard.
    """
    provenance = data.get("provenance") or {}
    parameters = provenance.get("effective_parameters") or provenance.get("parameters") or {}
    pipeline = parameters.get("pipeline") or {}
    evidence = pipeline.get("evidence") or parameters.get("evidence") or {}
    setting = evidence.get("composite_db")
    decoy = "Não registrado"
    if isinstance(setting, str):
        decoy = "Configurado" if setting.strip() else "Sem banco configurado"
    assembler = pipeline.get("assembler")
    if not isinstance(assembler, str) or not assembler.strip():
        assembler = "Não registrado"
    assembler = ASSEMBLER_LABELS.get(assembler.strip(), assembler)
    assembler = IMPORTED_INPUT_LABELS.get(pipeline.get("input_mode"), assembler)
    return assembler.replace("|", r"\|").replace("\n", " ").replace("\r", " "), decoy


def render(
    data: dict,
    *,
    validated: bool = False,
    compatibility_mode: str | None = None,
    run_dir=None,
    confirmations=None,
    negative_support=None,
    control_metrics=None,
) -> str:
    if not validated:
        data = promote_for_public_output(data, compatibility_mode=compatibility_mode)
    if isinstance(data.get("samples"), list):
        raise ValueError("batch evidence must be rendered by summarize_batch.py")
    specificity = data["specificity"].get("status", "NOT_EVALUATED")
    coverage = data["coverage"].get("status", "NOT_EVALUATED")
    controls = data["controls"].get("status", "NOT_EVALUATED")
    selected_assembler, decoy_setting = execution_choices(data)
    candidates = data.get("candidates", [])
    exploratory = data.get("exploratory_candidates") or []
    metrics = data.get("metrics") or {}
    qualification = metrics.get("qualification_status", "NOT_EVALUATED")
    if metrics.get("qualification_rule") and qualification == "QUALIFIED":
        qualification = f"{qualification} ({metrics['qualification_rule']})"
    caveats = list(data["caveats"])
    if candidates:
        caveats.insert(0, "As sequências estão disponíveis para triagem humana; a recuperação não confirma origem viral nem espécie.")
    caveat_lines = "\n".join(f"- {item}" for item in dict.fromkeys(caveats)) or "- Nenhuma."
    candidate_lines = "\n".join(
        f"- `{item.get('candidate_id', '')}` — referência `{item.get('reference_id', '')}`, "
        f"categoria `{item.get('category', '')}`, locus `{item.get('locus_id', '')}`, "
        f"classe `{item.get('candidate_class', 'NOT_EVALUATED')}`"
        for item in candidates
    ) or (
        "- Nenhum candidato recuperado nas condições avaliadas. Isso não exclui o vírus: fragmentos curtos, "
        "baixa cobertura, banco incompleto ou vírus divergente podem ficar abaixo da sensibilidade do método."
    )
    if exploratory:
        candidate_lines += (
            f"\n\n{len(exploratory)} locus(i) exploratório(s) em `exploratory_candidates` (alinhamento abaixo de "
            "20 pb ou melhor hit fora do alvo); não entram no veredito nem na cobertura principal."
        )
    mode_notice = (
        "**ANÁLISE:** resultados calculados com os parâmetros configurados. Uso em pesquisa e triagem "
        "bioinformática. Não é diagnóstico clínico; a confirmação requer avaliação independente."
    )
    alert_lines = "".join(
        f"\n>\n> **Atenção — {item.get('code', '')}:** {item.get('message', '')}"
        for item in data.get("alerts") or []
    )
    details = ""
    panel_summary = ""
    detailed_artifacts = False
    if run_dir is not None:
        run_path = Path(run_dir)
        detailed_artifacts = any(
            (run_path / name).is_file()
            for name in ("fragment_evidence.tsv", "fragment_evidence.tsv.gz", "locus_evidence.tsv", "hsp_evidence.tsv", "hsp_evidence.tsv.gz")
        )
        try:
            from .report_details import render_details, render_panel_summary
        except ImportError:
            from report_details import render_details, render_panel_summary
        panel_summary = render_panel_summary(run_path)
        if detailed_artifacts:
            details = render_details(run_path, data)
    candidate_section = (
        f"## Candidatos com medidas disponíveis\n\n{candidate_lines}"
        if not detailed_artifacts
        else "## Candidatos\n\nOs candidatos recuperados e suas métricas aparecem na tabela por locus abaixo."
        + (f"\n\n{len(exploratory)} locus(i) exploratório(s) ficam em `exploratory_candidates` e fora do veredito."
           if exploratory else "")
    )
    domain = data.get("validation_domain") or "PENDENTE DE DECISÃO DO AUTOR"
    domain_gap = data.get("validation_domain_not_evaluated") or (
        "Tarefa/uso, resolução taxonômica, catálogo e versão, plataforma/biblioteca, "
        "matrizes, significado de poucas reads, interferentes e custo dos erros não estão decididos."
    )
    empty_note = ""
    if not candidates:
        empty_note = (
            "\nNenhum candidato acima do limiar nas condições desta análise. "
            "A falta de candidato nesta análise não exclui a presença do alvo na amostra.\n"
        )
    try:
        from .graded_evidence import render_grades
    except ImportError:
        from graded_evidence import render_grades
    if confirmations is None and run_dir is not None:
        confirmation_path = Path(run_dir) / 'external_confirmation.json'
        if confirmation_path.is_file():
            confirmations = json.loads(confirmation_path.read_text(encoding='utf-8'))
            if not isinstance(confirmations, list):
                raise ValueError('Registro externo precisa ser uma lista.')
    graded = render_grades(data, confirmations or [], negative_support=negative_support,
                           control_metrics=control_metrics)
    if details:
        details = '<details>\n<summary>Tabelas técnicas de evidência</summary>\n\n' + details + '\n</details>'
    collection_summary = ""
    if run_dir is not None:
        manifest_path = Path(run_dir) / "candidate_queries.json"
        if manifest_path.is_file():
            try:
                from .query_accounting import render_collection_summary
            except ImportError:
                from query_accounting import render_collection_summary
            collection_summary = render_collection_summary(json.loads(manifest_path.read_text(encoding="utf-8")))
    return f"""# Gene-In Desktop — Relatório de evidências da amostra {data['sample_id']}

Aplicativo 0.2.1 · Motor incorporado 2.1.1+desktop.0.2.1

> **Interpretação.** Os candidatos requerem revisão humana. A similaridade, por si só, não estabelece presença, origem ou espécie. A ausência de candidatos não exclui a presença do alvo.
>
> **Em espera.** Permanecem em revisão a distinção entre cobertura local e genômica, a distinção entre similaridade compartilhada e sinal específico em múltiplas regiões e a avaliação de controles com suporte zero.
>
> **Em desenvolvimento.** Remapeamento e comparação competitiva (decoy). O registro de uso desses recursos descreve a execução. Ainda não há estimativa de desempenho para esta versão em amostras reais.

## Escopo e domínio de validação

Estado registrado — {domain}

{domain_gap}

O relatório distingue candidatos, atribuição no catálogo consultado e suporte observado. O Gene-In não emite a confirmação externa. O programa registra a informação fornecida pelo usuário e não verifica o ensaio.
{empty_note}

> {mode_notice}{alert_lines}

## Síntese dos resultados

**Como ler a tabela**

O estado da execução descreve o processamento dos arquivos. A legenda descreve códigos possíveis e não indica que tenham ocorrido nesta amostra. `NOT_EVALUATED` indica que não houve avaliação. `NA` indica um valor indisponível. Apenas um zero medido representa uma contagem nula.

| Dimensão | Valor |
|---|---|
| Identificador da execução | `{data['run_id']}` |
| Execução | `{data['execution_status']}` |
| Resultado da análise | `{public_review_label(data['analysis_outcome'])}` |
| Recuperação | {evidence_label(data)} |
| Rótulo para revisão | `{public_review_label(data['evidence_level'])}` (não representa confirmação viral) |
| Qualificação da amostra | `{qualification}` |
| Montador selecionado | {selected_assembler} |
| Banco competitivo (decoy) na execução | {decoy_setting} |
| Especificidade no painel | `{specificity}` |
| Cobertura | `{coverage}` |
| Controles | `{controls}` |

{panel_summary}

### Como interpretar as verificações

- **Painel competitivo (decoy):** referências de comparação fornecidas pelo usuário para avaliar se o sinal favorece o alvo.
- **Remapeamento:** o Bowtie2 alinha novamente as leituras à referência informada para medir suporte e cobertura.
- **TARGET_SPECIFIC:** o alvo supera a melhor referência competidora segundo os critérios do painel.
- **AMBIGUOUS:** a comparação deixa a atribuição em aberto. Confira a referência competidora, os alinhamentos e a composição do painel.
- **PANEL_TAXON_PREFERRED:** o táxon é favorecido entre as alternativas taxonômicas avaliadas no painel.
- **UNCONTROLLED:** a análise carece de um controle negativo comparável para esta interpretação.
- **NOT_EVALUATED:** a avaliação ficou sem evidência suficiente ou a etapa ficou desativada.
- **COVERAGE_UNAVAILABLE:** a execução ficou sem medida de cobertura por remapeamento.

{candidate_section}

{graded}

## Fragmentos curtos e leituras recuperadas

{_short_arm_block(data)}

## Limitações e observações técnicas

{caveat_lines}

{details}

{render_provenance(data.get('provenance', {}))}

{collection_summary}
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Export an evidence report")
    parser.add_argument("--json", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument(
        "--compatibility-mode",
        choices=["explicit_legacy_adaptation"],
    )
    policy_group = parser.add_mutually_exclusive_group()
    policy_group.add_argument("--activation-policy")
    policy_group.add_argument("--experimental-activation-policy")
    parser.add_argument("--profiles")
    args = parser.parse_args()
    policy = _load_policy(args)
    with open(args.json, "r", encoding="utf-8", errors="strict") as handle:
        data = promote_for_public_output(
            json.load(handle), policy=policy, compatibility_mode=args.compatibility_mode,
        )
    write_text_atomic(args.out, render(data, validated=True, run_dir=Path(args.json).resolve().parent))


if __name__ == "__main__":
    main()
