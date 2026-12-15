# SPDX-License-Identifier: GPL-3.0-or-later
"""Render denominator-explicit recovery and candidate tables from run artifacts."""
from __future__ import annotations

import csv
import gzip
from collections import Counter
from pathlib import Path

try:
    from .common import configure_csv_field_limit
except ImportError:
    from common import configure_csv_field_limit


def rows(path: Path) -> list[dict[str, str]]:
    return list(iter_rows(path))


def iter_rows(path: Path):
    if not path.is_file():
        return
    configure_csv_field_limit()
    opener = gzip.open if path.suffix == ".gz" else Path.open
    with opener(path, "rt", encoding="utf-8", newline="") as handle:
        yield from csv.DictReader(handle, delimiter="\t")


def render_panel_summary(run_dir: Path) -> str:
    comparison = max(
        (row for row in iter_rows(run_dir / "competitive_hits.tsv") if row.get("target_sseqid")),
        key=lambda row: float(row["target_bitscore"]),
        default=None,
    )
    if not comparison:
        return ""
    target, competitor = comparison["target_sseqid"], comparison.get("competitor_sseqid")
    task = comparison.get("task", "blastn")
    target_metric = f'{float(comparison["target_bitscore"]):g} bits, {float(comparison["target_qcov"]):.2%} da sequência consultada'
    lines = [f"Comparação de maior bitscore do alvo ({task}) — `{target}`: {target_metric}."]
    if competitor:
        competitor_metric = f'{float(comparison["competitor_bitscore"]):g} bits, {float(comparison["competitor_qcov"]):.2%} da sequência consultada'
        lines.append(f"Melhor referência competidora nessa comparação — `{competitor}`: {competitor_metric}.")
        if comparison["specificity_status"] == "TARGET_SPECIFIC":
            lines.append("A sequência favorece o alvo pelos critérios do painel.")
        elif comparison["specificity_status"] == "AMBIGUOUS":
            lines.append(f"Revise o alinhamento com `{competitor}` e os rótulos do painel antes de atribuir a sequência.")
    support = max(
        (row for row in iter_rows(run_dir / "read_support.tsv")
         if row.get("reference_id") == target and row.get("unique_templates") not in ("", None)),
        key=lambda row: int(row["unique_templates"]),
        default=None,
    )
    if support:
        locus = support["locus_id"]
        coverage = next((row for row in iter_rows(run_dir / "coverage.tsv")
                         if row.get("reference_id") == target and row.get("locus_id") == locus), {})
        bases = coverage.get("covered_bases_1x") or "NA"
        lines.append(f"Remapeamento — locus `{locus}` com maior suporte no alvo: {support['unique_templates']} templates; {bases} bases cobertas a 1×.")
    return "\n\n".join(lines)


def render_details(run_dir: str | Path, data: dict) -> str:
    root = Path(run_dir)
    support, coverage = iter_rows(root / "read_support.tsv"), iter_rows(root / "coverage.tsv")
    candidates = data.get("candidates", [])
    locus_tasks = {}
    locus_count = 0
    for row in iter_rows(root / "locus_evidence.tsv"):
        locus_count += 1
        locus_tasks.setdefault(row.get("locus_id"), row.get("task", ""))
    hsp_count = eligible_count = rejected_count = 0
    reason_counts = Counter()
    best_by_locus = {}
    hsp_path = root / "hsp_evidence.tsv"
    if not hsp_path.is_file() and (root / "hsp_evidence.tsv.gz").is_file():
        hsp_path = root / "hsp_evidence.tsv.gz"
    if hsp_path.is_file():
        opener = gzip.open if hsp_path.suffix == ".gz" else Path.open
        with opener(hsp_path, "rt", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                hsp_count += 1
                status = row.get("eligible", "").lower()
                if status == "true":
                    eligible_count += 1
                    locus = row.get("locus_id")
                    previous = best_by_locus.get(locus)
                    if previous is None or float(row.get("bitscore") or 0) > float(previous.get("bitscore") or 0):
                        best_by_locus[locus] = row
                elif status == "false":
                    rejected_count += 1
                    reason_counts[row.get("rejection_reason") or "UNSPECIFIED"] += 1
    wanted = {(best_by_locus.get(c.get("locus_id", ""), {}).get("qseqid", ""),
               c.get("reference_id"), locus_tasks.get(c.get("locus_id", ""), ""))
              for c in candidates}
    matched_queries = {}
    assembler_methods, qids, unique_sequences, accessions = set(), set(), set(), set()
    fragment_path = root / "fragment_evidence.tsv"
    if not fragment_path.is_file() and (root / "fragment_evidence.tsv.gz").is_file():
        fragment_path = root / "fragment_evidence.tsv.gz"
    for row in iter_rows(fragment_path):
        for field, values in (("assembly_method", assembler_methods), ("qseqid", qids),
                              ("sequence_sha256", unique_sequences), ("sseqid", accessions)):
            if row.get(field):
                values.add(row[field])
        key = (row.get("qseqid"), row.get("sseqid"), row.get("task"))
        for match in (key, (key[0], key[1], "")):
            if match in wanted and match not in matched_queries:
                matched_queries[match] = {"qlen": row.get("qlen"),
                                          "query_covered_bp": row.get("query_covered_bp")}
    assembler_methods = sorted(assembler_methods)
    class_counts = Counter(row.get("candidate_class", "NOT_EVALUATED") for row in candidates)
    support_counts = Counter(row.get("support_status", "NOT_EVALUATED") for row in support)
    coverage_counts = Counter(
        "AVAILABLE" if row.get("breadth_1x") not in ("", None) else "NOT_EVALUATED"
        for row in coverage
    )
    artifact_refs = f"`{fragment_path.name}`, `{hsp_path.name}`, `locus_evidence.tsv`, `competitive_hits.tsv`, `read_support.tsv` e `coverage.tsv`"
    lines = [
        "## Recuperação e avaliação posterior",
        "",
        "As contagens abaixo mantêm unidades distintas. Um identificador de query, uma sequência distinta, um HSP, um locus e um accession são unidades diferentes.",
        "",
        "| Unidade de contagem | Contagem | Estado ou definição |",
        "|---|---:|---|",
        f"| Identificadores distintos de sequências alinhadas | {len(qids)} | valores distintos de `qseqid` em `{fragment_path.name}` |",
        f"| Sequências distintas | {len(unique_sequences)} | hashes SHA-256 distintos entre fragmentos alinhados |",
        f"| HSPs | {hsp_count} | segmentos de alinhamento na tabela. Elegíveis: {eligible_count}, rejeitados: {rejected_count} |",
        f"| Loci | {locus_count} | linhas de `locus_evidence.tsv` |",
        f"| Identificadores de referência distintos | {len(accessions)} | valores distintos de `sseqid`. A contagem não representa genomas recuperados |",
        f"| Montadores identificados nos alinhamentos | {', '.join(assembler_methods) if assembler_methods else 'Nenhum identificado nas consultas alinhadas'} | campo `assembly_method` das consultas alinhadas |",
        f"| Candidatos retidos para avaliação posterior | {len(candidates)} | o classificador não executa a seleção final |",
        "| Exclusões na seleção final | não avaliado | a seleção não foi executada. Não há contagem de exclusões |",
        "",
        "| Classe de candidato | Contagem |",
        "|---|---:|",
    ]
    for label in ("EXPLORATORY_FRAGMENT", "LOCUS_CANDIDATE", "NOT_EVALUATED"):
        lines.append(f"| {label} | {class_counts.get(label, 0)} |")
    assembly_statuses = Counter(candidate.get("assembly_support", {}).get("status", "NOT_EVALUATED") for candidate in candidates)
    lines.extend(["", "| Suporte por leituras | Loci | Cobertura por leituras | Loci | Concordância entre montadores | Candidatos |", "|---|---:|---|---:|---|---:|"])
    support_names = sorted(support_counts) or ["NOT_EVALUATED"]
    coverage_names = sorted(coverage_counts) or ["NOT_EVALUATED"]
    for i in range(max(len(support_names), len(coverage_names))):
        left = support_names[i] if i < len(support_names) else ""
        right = coverage_names[i] if i < len(coverage_names) else ""
        assembly_name = sorted(assembly_statuses)[i] if i < len(assembly_statuses) else ""
        lines.append(f"| {left} | {support_counts.get(left, 0) if left else ''} | {right} | {coverage_counts.get(right, 0) if right else ''} | {assembly_name} | {assembly_statuses.get(assembly_name, 0) if assembly_name else ''} |")
    lines.extend(["", "HSPs rejeitados por regra:"])
    lines.extend(f"- `{rule}`: {count}" for rule, count in sorted(reason_counts.items()))
    if not reason_counts:
        lines.append("- Nenhum.")
    if data.get("scientific_revision"):
        lines.extend(["", "## Posições distintas com alinhamento na referência", "",
                      "União de posições por referência/segmento, incluindo as duas orientações e todos os perfis de busca. Essas bases podem incluir alinhamentos espúrios; não representam bases virais de origem confirmada.", "",
                      "| Referência | Segmento | Bases alinhadas únicas | Estado |",
                      "|---|---|---:|---|"])
        for reference in data.get("reference_coverage", {}).get("by_reference", []):
            bases = reference.get("aligned_reference_bp")
            bases_cell = "não avaliado" if reference.get("status") == "NOT_EVALUATED" or bases is None else bases
            lines.append(f"| `{reference['reference_id']}` | {reference['segment']} | {bases_cell} | {reference['status']} |")
        lines.extend(["", "Qualificação científica dos candidatos: NOT_EVALUATED. Disponibilidade para revisão não é elegibilidade para confirmação.", "",
                      "| Candidato/locus | Táxon indicado na referência | Atribuição no painel |",
                      "|---|---|---|"])
        for candidate in candidates:
            lines.append(f"| `{candidate.get('locus_id', '')}` | {candidate.get('taxon') or 'não informado'} | {candidate.get('taxonomic_status', 'NOT_EVALUATED')} |")
        lines.extend(["", "PANEL_TAXON_PREFERRED indica preferência entre os hits taxonômicos reportados no painel; não confirma espécie. AMBIGUOUS mantém a atribuição em revisão."])
    lines.extend(["", "## Detalhamento por candidato e região", "", "Identidade e comprimento vêm dos HSPs elegíveis associados ao locus. A cobertura da sequência consultada é a razão entre o número de bases alinhadas e o comprimento da sequência. A cobertura 1×/3× da evidência graduada mede a fração do locus coberta pelas leituras remapeadas nessas profundidades. A pontuação em bits, o valor E e a identidade descrevem o alinhamento. Nenhuma dessas medidas estima a probabilidade de presença na amostra. A tabela apresenta o alinhamento de maior pontuação em bits e não identifica empates. A classe atribuída é provisória. O candidato permanece disponível para revisão.", "", "| Locus | Sequências consultadas | Identificador da referência | Classe | Identidade (%) | Maior alinhamento (pb) | Bases alinhadas / total da consulta | Cobertura da sequência consultada | Especificidade | Suporte | Cobertura por leituras | Concordância de montagem |", "|---|---|---|---|---:|---:|---|---:|---|---|---|---|"])
    for candidate in candidates:
        locus_id = candidate.get("locus_id", "")
        best = best_by_locus.get(locus_id, {})
        best_qid = best.get("qseqid", "")
        locus_task = locus_tasks.get(locus_id, "")
        matched_query = matched_queries.get((best_qid, candidate.get("reference_id"), locus_task), {})
        qlen = int(matched_query.get("qlen") or 0)
        qcovered = matched_query.get("query_covered_bp")
        measured = qlen > 0 and qcovered not in (None, "")
        query_bases = f"{qcovered}/{qlen}" if measured else "NA"
        query_coverage = f"{int(qcovered) / qlen:.2%}" if measured else "NA"
        lines.append(
            f"| `{locus_id}` | `{';'.join(candidate.get('query_ids', []))}` | `{candidate.get('reference_id', '')}` | {candidate.get('candidate_class', 'NOT_EVALUATED')} | {best.get('identity_pct', 'NA')} | {best.get('alignment_length', 'NA')} | {query_bases} | {query_coverage} | {candidate.get('specificity_status', 'NOT_EVALUATED')} | {candidate.get('support', {}).get('status', 'NOT_EVALUATED')} | {candidate.get('coverage', {}).get('status', 'NOT_EVALUATED')} | {candidate.get('assembly_support', {}).get('status', 'NOT_EVALUATED')} |"
        )
    if (root / "candidate_queries.json").is_file():
        candidate_table = root / "candidate_sequences.tsv"
        if not candidate_table.is_file() and (root / "candidate_sequences.tsv.gz").is_file():
            candidate_table = root / "candidate_sequences.tsv.gz"
        lines.extend(["", f"Sequências candidatas para revisão: `candidate_sequences.fa`; alinhamentos e comprimentos: `{candidate_table.name}`; origens e hashes: `candidate_queries.json`.",
                      "A recuperação inclui contigs e reads resgatados. Ocorrências de uma sequência em reads não equivalem a templates independentes nem confirmam origem viral."])
    else:
        lines.append("Os sinais de resgate direto de reads pertencem ao relatório clássico e não são somados aos contigs/loci acima.")
    lines.extend(["", f"Tabelas completas preservadas no bundle: {artifact_refs}.", ""])
    return "\n".join(lines)
