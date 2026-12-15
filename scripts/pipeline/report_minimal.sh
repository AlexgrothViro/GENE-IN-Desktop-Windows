#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

SAMPLE=""; CONTIGS=""; BLAST=""; OUT=""; SEARCH_PROFILE=""
SHORT_MODE=""; SHORT_MODE_EXE=""; SHORT_BLAST_FLAG=""; SHORT_BLAST_EXE=""
RESCUE_REQ=""; RESCUE_EXE=""; RESCUE_REASON=""
RESCUE_RAW_TSV=""; ASSEMBLY_METADATA=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sample) SAMPLE="${2:-}"; shift 2 ;;
    --contigs) CONTIGS="${2:-}"; shift 2 ;;
    --blast) BLAST="${2:-}"; shift 2 ;;
    --out) OUT="${2:-}"; shift 2 ;;
    --search-profile) SEARCH_PROFILE="${2:-}"; shift 2 ;;
    --short-fragment-mode) SHORT_MODE="${2:-}"; shift 2 ;;
    --short-fragment-mode-executed) SHORT_MODE_EXE="${2:-}"; shift 2 ;;
    --short-fragment-blast) SHORT_BLAST_FLAG="${2:-}"; shift 2 ;;
    --short-fragment-blast-executed) SHORT_BLAST_EXE="${2:-}"; shift 2 ;;
    --rescue-requested) RESCUE_REQ="${2:-}"; shift 2 ;;
    --rescue-executed) RESCUE_EXE="${2:-}"; shift 2 ;;
    --rescue-reason) RESCUE_REASON="${2:-}"; shift 2 ;;
    --rescue-raw) RESCUE_RAW_TSV="${2:-}"; shift 2 ;;
    --assembly-metadata) ASSEMBLY_METADATA="${2:-}"; shift 2 ;;
    *) echo "[ERRO] arg inválido: $1" >&2; exit 1 ;;
  esac
done
[[ -z "$SAMPLE" || -z "$CONTIGS" || -z "$BLAST" || -z "$OUT" ]] && { echo "[ERRO] uso: --sample --contigs --blast --out" >&2; exit 1; }

# Com --contigs, os contigs ficam fora da pasta canônica da montagem, então o
# chamador informa onde está o metadado; sem ele, procura ao lado dos contigs.
METADATA_FILE="${ASSEMBLY_METADATA:-$(dirname "$CONTIGS")/assembly_metadata.env}"
if [[ -f "$METADATA_FILE" ]]; then
  # User config/generated metadata is resolved at runtime.
  # shellcheck disable=SC1090
  source "$METADATA_FILE"
fi

mkdir -p "$(dirname "$OUT")"
OUT_TMP="${OUT}.tmp.$$"
trap 'rm -f "$OUT_TMP"' EXIT
contig_count=0
max_len=0
if [[ -s "$CONTIGS" ]]; then
  contig_count="$(grep -c '^>' "$CONTIGS" 2>/dev/null || echo 0)"
  max_len="$(awk '
    /^>/ { if (seqlen>max) max=seqlen; seqlen=0; next }
    { seqlen += length($0) }
    END { if (seqlen>max) max=seqlen; print (max+0) }
  ' "$CONTIGS" 2>/dev/null || echo 0)"
fi
hit_count=0
if [[ -s "$BLAST" ]]; then
  hit_count="$(wc -l < "$BLAST" 2>/dev/null || echo 0)"
fi

BLAST_OUTDIR="$(dirname "$OUT")/../blast"
mkdir -p "$BLAST_OUTDIR"
ADJ_TSV="${BLAST_OUTDIR}/${SAMPLE}_adj_identity.tsv"
python3 "$(dirname "$0")/adj_identity.py" --blast "$BLAST" --contigs "$CONTIGS" --out "$ADJ_TSV"
LABELED_TSV="${BLAST_OUTDIR}/${SAMPLE}_labeled_hits.tsv"
python3 "$(dirname "$0")/label_hits.py" "$ADJ_TSV" --out "$LABELED_TSV" > /dev/null
LEGACY_EVIDENCE_JSON="${BLAST_OUTDIR}/${SAMPLE}_legacy_evidence.json"
ADAPTATION_RUN_ID="${EVIDENCE_RUN_ID:-}"
if [[ -z "$ADAPTATION_RUN_ID" ]]; then
  ADAPTATION_RUN_ID="$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
fi
ADAPTATION_ID="report-1.1-${SAMPLE}-${ADAPTATION_RUN_ID}"
python3 "$(dirname "$0")/../evidence/adapt_legacy_evidence.py" --sample "$SAMPLE" --labeled "$LABELED_TSV" \
  --run-id "legacy-${SAMPLE}-${ADAPTATION_RUN_ID}" --adaptation-id "$ADAPTATION_ID" --out "$LEGACY_EVIDENCE_JSON"
python3 "$(dirname "$0")/../evidence/export_evidence.py" --json "$LEGACY_EVIDENCE_JSON" \
  --compatibility-mode explicit_legacy_adaptation \
  --out "${BLAST_OUTDIR}/${SAMPLE}_legacy_evidence_report.md"
top_adj_summary=""
if [[ -s "$ADJ_TSV" ]]; then
  top_adj_summary="$(python3 "$(dirname "$0")/select_best_adjusted_hit.py" "$ADJ_TSV")"
fi

# ---------------------------------------------------------------------------
# Exportação FASTA dos contigs candidatos para revisão humana
# ---------------------------------------------------------------------------
HIT_CONTIGS_FA="${BLAST_OUTDIR}/${SAMPLE}_hit_contigs.fa"
HIT_CONTIGS_SUMMARY="${BLAST_OUTDIR}/${SAMPLE}_hit_contigs_summary.tsv"

# Captura a saída do script para extrair as variáveis de estatística
# O script nunca retorna código != 0 em caso de "sem hits" — apenas cria arquivos vazios
export_output=""
export_output="$(python3 "$(dirname "$0")/export_hit_contigs.py" \
  --labeled  "$LABELED_TSV" \
  --contigs  "$CONTIGS" \
  --sample   "$SAMPLE" \
  --out-dir  "$BLAST_OUTDIR" \
  --classes  ALL \
  --min-len  0 2>/dev/null)" || true

# Parse das variáveis de estatística emitidas pelo script Python
_ec_count=0;   _ec_strong=0; _ec_moderate=0
_ec_strong=0;  _ec_strong_div=0; _ec_moderate=0
_ec_weak=0;    _ec_review=0;     _ec_refs=0
_ec_min=0;     _ec_median=0;     _ec_max=0; _ec_n50=0
_ec_missing=0
_ec_canonical=0

while IFS= read -r line; do
  case "$line" in
    EXPORT_HIT_CONTIGS_COUNT=*)            _ec_count="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_STRONG=*)           _ec_strong="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_STRONG_DIVERGENT=*) _ec_strong_div="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_MODERATE=*)         _ec_moderate="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_WEAK=*)             _ec_weak="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_REVIEW=*)           _ec_review="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_CANONICAL_CLAIM_COUNT=*) _ec_canonical="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_REFS=*)             _ec_refs="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_MIN=*)              _ec_min="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_MEDIAN=*)           _ec_median="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_MAX=*)              _ec_max="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_N50=*)              _ec_n50="${line#*=}" ;;
    EXPORT_HIT_CONTIGS_MISSING_IN_FASTA=*) _ec_missing="${line#*=}" ;;
  esac
done <<< "$export_output"

SELECTION_SUMMARY="${BLAST_OUTDIR}/${SAMPLE}_selection_summary.json"
_sel_assembly=0; _sel_sequences=0; _sel_qids=0; _sel_hsps=0; _sel_accessions=0
_sel_exported=0; _sel_pending=0; _sel_class=0; _sel_length=0; _sel_no_hit=0
if [[ -s "$SELECTION_SUMMARY" ]]; then
  mapfile -t _selection_values < <(python3 - "$SELECTION_SUMMARY" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
counts = data.get("counts_by_disposition", {})
for value in (
    data.get("assembly_contigs", 0), data.get("distinct_assembly_sequences", 0),
    data.get("blast_query_ids", 0), data.get("labeled_hit_rows", 0),
    data.get("distinct_hit_accessions", 0), counts.get("EXPORTED", 0),
    counts.get("PENDING_MISSING_CONTIG", 0), counts.get("EXCLUDED_CLASS_FILTER", 0),
    counts.get("EXCLUDED_LENGTH_FILTER", 0), counts.get("NO_BLAST_HIT", 0),
):
    print(int(value))
PY
  )
  _sel_assembly="${_selection_values[0]:-0}"; _sel_sequences="${_selection_values[1]:-0}"
  _sel_qids="${_selection_values[2]:-0}"; _sel_hsps="${_selection_values[3]:-0}"
  _sel_accessions="${_selection_values[4]:-0}"; _sel_exported="${_selection_values[5]:-0}"
  _sel_pending="${_selection_values[6]:-0}"; _sel_class="${_selection_values[7]:-0}"
  _sel_length="${_selection_values[8]:-0}"; _sel_no_hit="${_selection_values[9]:-0}"
fi

# ---------------------------------------------------------------------------
# Geração do relatório Markdown
# ---------------------------------------------------------------------------
# Perfil de busca (GEN-013): o relatório mínimo declara qual perfil rodou.
# O manifesto é opcional — sem ele o relatório sai exatamente como antes.
SEARCH_PROFILE_SECTION=""
if [[ -n "$SEARCH_PROFILE" && -s "$SEARCH_PROFILE" ]]; then
  SEARCH_PROFILE_SECTION="$(python3 - "$SEARCH_PROFILE" <<'PY' || true
import json, sys

# O relatório é UTF-8; não deixe o console do host escolher a codificação.
sys.stdout.reconfigure(encoding="utf-8")

try:
    with open(sys.argv[1], "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
except (OSError, ValueError):
    raise SystemExit(0)

profiles = manifest.get("profiles", {})
labels = {
    "A": "contigs vs banco direcionado (padrão público)",
    "B": "painel competitivo (perfil explícito)",
    "C": "fragmentos curtos + blastn-short no mesmo banco (perfil explícito)",
}
print("## Perfil de busca")
print()
print(f"- **Identidade:** `{manifest.get('identity', '')}`")
print(f"- **Perfis selecionados no manifesto:** {manifest.get('selected', '')}")
print("- Seleção no manifesto não significa que o braço curto ou o resgate tenham executado.")
requested = manifest.get("requested") or "nenhum (padrão público)"
print(f"- **Perfis pedidos no run:** {requested}")
print()
print("| Perfil | Ativo | Flags |")
print("|---|---|---|")
for key in ("A", "B", "C"):
    entry = profiles.get(key, {})
    active = "Sim" if entry.get("active") else "Não"
    print(f"| {key} — {labels[key]} | {active} | `{entry.get('flags', '')}` |")
print()

def cell(value):
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).replace("|", "\\|").replace("`", "\\`").replace("\n", " ")

def flatten(value, prefix=""):
    if isinstance(value, dict):
        rows = []
        for name, item in sorted(value.items()):
            rows.extend(flatten(item, f"{prefix}.{name}" if prefix else name))
        return rows
    return [(prefix, value)]

identity = manifest.get("build_identity", {})
print("### Identidade do programa\n")
print("| Componente | Versão | Commit |")
print("|---|---|---|")
for key, label in (("desktop", "Desktop"), ("engine", "Motor")):
    item = identity.get(key, {})
    print(f"| {label} | {cell(item.get('version', 'não avaliado'))} | {cell(item.get('commit', 'não avaliado'))} |")
if identity.get("engine", {}).get("upstream_base_commit"):
    print(f"\n- Commit-base upstream do motor: `{cell(identity['engine']['upstream_base_commit'])}`")
print(f"\n- SHA-256 da configuração efetiva: `{cell(manifest.get('resolved_config_sha256') or 'não avaliado')}`")

databases = manifest.get("database_identities", {})
if not databases:
    database = manifest.get("database_identity", {})
    databases = {"primary": database} if database else {}
if databases:
    print("\n### Banco efetivamente utilizado\n")
    parameter_origins = manifest.get("parameter_origins", {})
    labels = {"primary": "Banco principal", "composite": "Banco competitivo"}
    for key, database in sorted(databases.items()):
        print(f"#### {labels.get(key, key)}\n")
        origin_key = "database" if key == "primary" else "composite_database"
        origin = parameter_origins.get(origin_key, "não registrado")
        origin_labels = {
            "user_cli": "alterado pelo usuário (interface/CLI)",
            "user_environment": "alterado pelo usuário (ambiente)",
            "user_config": "alterado pelo usuário (configuração)",
            "default": "padrão",
            "not_applicable": "não aplicável",
        }
        print(f"- Prefixo BLAST: `{cell(database.get('blast_db', 'não avaliado'))}`")
        print(f"- Origem da seleção: `{cell(origin_labels.get(origin, origin))}`")
        print(f"- Geração: `{cell(database.get('generation_id', 'não avaliado'))}`")
        print(f"- SHA-256 do manifesto: `{cell(database.get('manifest_sha256', 'não avaliado'))}`")
        print(f"- SHA-256 do conjunto de índices: `{cell(database.get('index_set_sha256', 'não avaliado'))}`")
        files = database.get("index_files", {})
        if files:
            print("\n| Arquivo do índice | Tamanho | SHA-256 |")
            print("|---|---:|---|")
            for name, details in sorted(files.items()):
                print(f"| `{cell(name)}` | {cell(details.get('size', 'não avaliado'))} | `{cell(details.get('sha256', 'não avaliado'))}` |")

parameters = manifest.get("effective_parameters", {})
if parameters:
    origins = dict(flatten(manifest.get("parameter_origins", {})))
    labels = {
        "user_cli": "alterado pelo usuário (interface/CLI)",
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
    }
    print("\n### Parâmetros efetivos\n")
    print("| Parâmetro | Valor efetivo | Origem |")
    print("|---|---|---|")
    for name, value in flatten(parameters):
        origin = origins.get(name, origins.get(name.rsplit(".", 1)[0], "não registrado"))
        print(f"| `{cell(name)}` | {cell(value)} | {cell(labels.get(origin, origin))} |")
    print()
print(f"_Manifesto do perfil de busca: `{sys.argv[1]}`_")
print()
print("## Banco desta execução")
print()
database = profiles.get("A", {}).get("database", {}) if isinstance(profiles.get("A"), dict) else {}
if not isinstance(database, dict):
    database = {}
configured = str(database.get("db") or "").strip()
effective = str(database.get("blast_db") or "").strip()
print(f"- Banco configurado (nome DB no manifesto): {configured or 'não verificado'}")
print(f"- Banco efetivo (caminho BLAST_DB no manifesto): {effective or 'não verificado'}")
print("- O nome configurado e o caminho efetivo são campos distintos.")
print(f"- Geração: {database.get('generation_id') or 'não verificado'}")
print(f"- SHA-256 do FASTA fonte: {database.get('source_fasta_sha256') or 'não verificado'}")
manifest_entry = database.get("manifest") if isinstance(database.get("manifest"), dict) else {}
manifest_path = str(manifest_entry.get("path") or "")
taxonomy = ""
accession = ""
manifest_sha = ""
if manifest_path:
    from pathlib import Path
    manifest_file = Path(manifest_path)
    if manifest_file.is_file():
        raw = manifest_file.read_bytes()
        manifest_sha = __import__("hashlib").sha256(raw).hexdigest()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            payload = {}
        if isinstance(payload, dict):
            source = payload.get("source_fasta") if isinstance(payload.get("source_fasta"), dict) else {}
            for key in ("taxonomy", "taxon", "organism"):
                text = str(payload.get(key) or source.get(key) or "").strip()
                if text:
                    taxonomy = text
                    break
            for key in ("accession_version", "accession.version", "accession"):
                text = str(payload.get(key) or source.get(key) or "").strip()
                if text:
                    accession = text
                    break
print(f"- SHA-256 do manifesto de geração: {manifest_sha or 'não verificado'}")
print(f"- Taxonomia: {taxonomy or 'não registrada no manifesto (não inferida)'}")
print(f"- accession.version: {accession or 'não verificado'}")
PY
)"
fi

{
  echo "# Gene-In Desktop — Síntese da amostra $SAMPLE"
  echo
  echo "Aplicativo 0.2.1 · Motor incorporado 2.1.1+desktop.0.2.1"
  echo
  echo "> **Interpretação.** Os candidatos requerem revisão humana. A similaridade, por si só, não estabelece presença, origem ou espécie. A ausência de candidatos não exclui a presença do alvo."
  echo ">"
  echo "> **Em espera.** Permanecem em revisão a distinção entre cobertura local e genômica, a distinção entre similaridade compartilhada e sinal específico em múltiplas regiões e a avaliação de controles com suporte zero."
  echo ">"
  echo "> **Em desenvolvimento.** Remapeamento e comparação competitiva (decoy). O registro de uso desses recursos descreve a execução. Ainda não há estimativa de desempenho para esta versão em amostras reais."
  echo
  echo "> Uso em pesquisa e triagem bioinformática. Não é diagnóstico clínico. A interpretação requer evidência independente."
  echo
  if [[ -n "$SEARCH_PROFILE_SECTION" ]]; then
    echo "$SEARCH_PROFILE_SECTION"
    echo
  else
    echo "## Banco desta execução"
    echo
    echo "- Banco configurado (nome DB no manifesto): não verificado"
    echo "- Banco efetivo (caminho BLAST_DB no manifesto): não verificado"
    echo "- O nome configurado e o caminho efetivo são campos distintos."
    echo "- Geração: não verificado"
    echo "- SHA-256 do FASTA fonte: não verificado"
    echo "- SHA-256 do manifesto de geração: não verificado"
    echo "- Taxonomia: não registrada no manifesto (não inferida)"
    echo "- accession.version: não verificado"
    echo
  fi
  arm_line() {
    local name="$1" requested="$2" executed="$3" reason="$4"
    if [[ -z "$requested" || -z "$executed" ]]; then
      echo "- ${name}: não verificado. ${reason:-O fluxo não informou solicitação nem execução.}"
    elif [[ "$executed" == "true" ]]; then
      echo "- ${name}: executado. ${reason}"
    elif [[ "$requested" == "false" ]]; then
      echo "- ${name}: skipped. ${reason:-Não solicitado nesta execução.}"
    else
      echo "- ${name}: solicitado e não executado. ${reason}"
    fi
  }
  echo "## Fragmentos curtos e leituras recuperadas"
  echo
  arm_line "Modo de fragmento curto" "$SHORT_MODE" "$SHORT_MODE_EXE" "observação do fluxo 1.1 nesta execução"
  arm_line "BLAST curto" "$SHORT_BLAST_FLAG" "$SHORT_BLAST_EXE" "observação do fluxo 1.1 nesta execução"
  arm_line "Resgate de reads" "$RESCUE_REQ" "$RESCUE_EXE" "$RESCUE_REASON"
  echo
  echo "## Montagem de sequências"
  assembler_requested_label="${ASSEMBLER_REQUESTED:-desconhecido}"
  assembler_used_label="${ASSEMBLER_USED:-desconhecido}"
  if [[ "$assembler_requested_label" == "provided" ]]; then
    assembler_requested_label="contigs fornecidos (--contigs)"
  elif [[ "$assembler_requested_label" == "builder" ]]; then
    assembler_requested_label="Gene-In Builder (saída importada)"
  fi
  if [[ "$assembler_used_label" == "provided" ]]; then
    assembler_used_label="montagem externa, feita fora do Gene-In"
  elif [[ "$assembler_used_label" == "builder" ]]; then
    assembler_used_label="Gene-In Builder (saída importada)"
  elif [[ "$assembler_used_label" == builder:* ]]; then
    assembler_used_label="Gene-In Builder ${assembler_used_label#builder:} (saída importada)"
  fi
  echo "- Montador requisitado: ${assembler_requested_label}"
  echo "- Montador utilizado: ${assembler_used_label}"
  echo "- Procedimento alternativo acionado: $([[ ${ASSEMBLY_FALLBACK:-0} -eq 1 ]] && echo "Sim" || echo "Não")"
  echo "- Tipo de falha de montagem: ${ASSEMBLY_FAILURE_TYPE:-Nenhuma}"
  echo "- Total de contigs: ${contig_count}"
  echo "- Comprimento do maior contig (pb): ${max_len}"
  if [[ -z "${RESCUE_TRIGGERED+x}" ]]; then
    echo "- Resgate de leituras (Read-level): não verificado (RESCUE_TRIGGERED não foi informado a este relatório)"
  elif [[ "${RESCUE_TRIGGERED}" -eq 1 ]]; then
    echo "- Recuperação direta de leituras acionada: sim, conforme RESCUE_TRIGGERED desta execução"
  else
    echo "- Recuperação direta de leituras acionada: não, conforme RESCUE_TRIGGERED desta execução"
  fi
  echo
  echo "## Alinhamentos BLAST no banco de referência selecionado"
  echo "- Segmentos de alinhamento (HSPs): ${hit_count} (uma sequência pode gerar vários segmentos e alinhar-se a mais de uma referência)"
  if [[ -n "$top_adj_summary" ]]; then
    echo "- Melhor identidade ajustada: ${top_adj_summary}"
  fi
  echo
  echo "### Até cinco alinhamentos com maior identidade ajustada (adj_identity)"
  if [[ -s "$BLAST" ]]; then
    echo
    echo "|qseqid|sseqid|pident|length|qlen|aln_cov|adj_identity|evidence_class|risk_note|evalue|bitscore|"
    echo "|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|"
    # Replace | inside sseqid field with / to avoid breaking Markdown table columns
    mapfile -t _top5 < <(tail -n +2 "$LABELED_TSV" | sort -t$'\t' -k9,9gr)
    if [[ ${#_top5[@]} -gt 0 ]]; then
      printf '%s\n' "${_top5[@]:0:5}" | awk -F'\t' '{
        gsub(/\|/, "/", $2)
        printf "|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|\n",$1,$2,$3,$4,$7,$8,$9,$10,$11,$5,$6
      }'
    fi
  else
    echo "_O arquivo de resultados do BLAST não contém alinhamentos._"
  fi
  echo

  echo "## Recuperação, exportação e avaliação posterior"
  echo
  echo "| Unidade/etapa | Contagem | Definição |"
  echo "|---|---:|---|"
  echo "| Contigs montados | ${_sel_assembly} | identificadores no arquivo FASTA |"
  echo "| Sequências distintas | ${_sel_sequences} | SHA-256 das sequências montadas |"
  echo "| Sequências consultadas com alinhamento BLAST | ${_sel_qids} | identificadores qseqid distintos na tabela TSV |"
  echo "| HSPs tabulados | ${_sel_hsps} | linhas do BLAST de origem |"
  echo "| Identificadores de referência distintos | ${_sel_accessions} | valores distintos de sseqid, sem equivalência com o número de genomas |"
  echo "| Contigs exportados | ${_sel_exported} | após a seleção do melhor alinhamento e a aplicação dos filtros |"
  echo "| Pendentes por sequência ausente | ${_sel_pending} | alinhamento registrado, mas identificador ausente no FASTA da montagem |"
  echo "| Excluídos por classe | ${_sel_class} | regra CLASS-FILTER |"
  echo "| Excluídos por comprimento | ${_sel_length} | regra MIN-LENGTH-FILTER |"
  echo "| Contigs sem alinhamento | ${_sel_no_hit} | registrados como NO_BLAST_HIT na tabela de seleção |"
  echo
  echo "- **Critério de seleção do alinhamento:** classe, identidade ajustada, bitscore, cobertura da sequência consultada e e-value, nessa ordem."
  echo "- **Filtros deste relatório:** todas as classes (ALL), sem exclusão por comprimento. A classe REVIEW permanece registrada para revisão humana e não entra no conjunto exportado como candidato principal."
  echo "- **Seleção final para interpretação:** não executada por este relatório; o arquivo FASTA reúne candidatos para revisão."
  echo "- **Registro completo da seleção:** \`${BLAST_OUTDIR}/${SAMPLE}_selection_ledger.tsv\`; resumo: \`${SELECTION_SUMMARY}\`. Loci não são calculados pelo relatório clássico; consulte a tabela Evidence V2 quando disponível."
  echo

  echo "## Contigs candidatos para revisão humana e exportação em FASTA"
  echo
  echo "Os contigs abaixo são candidatos de alinhamento no banco selecionado. Esses alinhamentos não estabelecem a identidade nem a presença do alvo na amostra."
  echo "Bitscore, identidade e e-value ranqueiam alinhamentos. Não são probabilidade."
  echo "O conjunto exportado para revisão humana reúne classes internas de compatibilidade. O código interno não é exibido neste texto; a coluna correspondente permanece só na tabela para leitura por programa."
  echo
  if [[ "${_ec_count}" -gt 0 ]] 2>/dev/null; then
    echo "- **Arquivo FASTA:** \`${HIT_CONTIGS_FA}\`"
    echo "- **Tabela de síntese (TSV):** \`${HIT_CONTIGS_SUMMARY}\`"
    echo "- **Total de contigs exportados:** ${_ec_count}"
    echo "- **Referências distintas no banco selecionado:** ${_ec_refs}"
    echo
    echo "### Leitura dos contigs exportados"
    echo
    echo "A coluna confidence_tier do TSV é código interno de máquina. A leitura abaixo não repete esse código."
    echo
    echo "| Leitura | Contigs |"
    echo "|---|---:|"
    echo "| Candidato para revisão humana | ${_ec_canonical} |"
    _ec_audit=0
    [[ "${_ec_weak}" =~ ^[0-9]+$ ]] && _ec_audit=$((_ec_audit + _ec_weak))
    [[ "${_ec_review}" =~ ^[0-9]+$ ]] && _ec_audit=$((_ec_audit + _ec_review))
    echo "| Candidato para auditoria humana | ${_ec_audit} |"
    echo "- **Contigs candidatos para revisão humana neste conjunto:** ${_ec_canonical}"
    if [[ "${_ec_review}" -gt 0 ]] 2>/dev/null; then
      echo
      echo "> **Nota:** a classe REVIEW permanece para auditoria humana."
      echo "> Ela não substitui outro contig do mesmo conjunto."
      echo "> A coluna de compatibilidade fica em \`${HIT_CONTIGS_SUMMARY}\` para programas;"
      echo "> este relatório não a usa como alegação biológica."
    fi
    echo
    echo "### Comprimento dos contigs exportados (pb)"
    echo
    echo "| Mínimo | Mediana | Máximo | N50 |"
    echo "|---:|---:|---:|---:|"
    echo "| ${_ec_min} | ${_ec_median} | ${_ec_max} | ${_ec_n50} |"
    if [[ "${_ec_missing}" -gt 0 ]] 2>/dev/null; then
      echo
      echo "> **Atenção:** ${_ec_missing} contig(s) presentes no labeled_hits.tsv não foram"
      echo "> localizados no contigs.fa e foram omitidos do FASTA. Verifique se o assembly"
      echo "> e o resultado BLAST correspondem à mesma execução."
    fi
    echo
    echo "> O arquivo FASTA contém os contigs candidatos e as métricas calculadas para o banco selecionado."
  else
    echo "_Nenhum contig candidato foi exportado para revisão humana nesta amostra._"
    echo "- **Contigs candidatos para revisão humana neste conjunto:** 0"
    echo "- Este 0 é a contagem de contigs no FASTA exportado nesta execução. Não é métrica indisponível e não afirma que o alvo esteja fora da amostra."
    if [[ -f "$HIT_CONTIGS_FA" ]]; then
      echo
      echo "_(Arquivo FASTA vazio gerado em: \`${HIT_CONTIGS_FA}\`)_"
    fi
  fi
  RESCUE_TSV="${BLAST_OUTDIR}/${SAMPLE}_read_level_candidates.tsv"
  RESCUE_DECISIONS="${RESCUE_TSV}.decisions.tsv"
  [[ -f "${RESCUE_DECISIONS}.gz" ]] && RESCUE_DECISIONS="${RESCUE_DECISIONS}.gz"
  RESCUE_PROVENANCE="${RESCUE_TSV}.provenance.json"
  if [[ -s "$RESCUE_RAW_TSV" || -s "$RESCUE_TSV" ]]; then
    n_reads=$(tail -n +2 "$RESCUE_TSV" | wc -l | tr -d ' ')
    raw_read_hsps="não registrado"
    if [[ -s "$RESCUE_PROVENANCE" ]]; then
      raw_read_hsps=$(python3 - "$RESCUE_PROVENANCE" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as handle:
    value = json.load(handle).get("input_alignment_rows")
print(value if isinstance(value, int) else "não registrado")
PY
)
    fi
    echo "## Leituras recuperadas diretamente, apresentadas separadamente dos contigs e das regiões"
    echo
    echo "- Alinhamentos BLAST brutos: ${raw_read_hsps}"
    echo "- Identificadores selecionados após a filtragem: ${n_reads}"
    echo "- Critérios: identidade ≥90%; e-value ≤1e-5; alinhamento ≥80 pb ou ≥80% da sequência consultada. Regra de desempate: maior bitscore por qseqid."
    echo "- Ledger de todos os alinhamentos aceitos/rejeitados: \`${RESCUE_DECISIONS}\`"
    echo "- Proveniência e contagens por decisão: \`${RESCUE_PROVENANCE}\`"
    if [[ -s "$RESCUE_PROVENANCE" ]]; then
      python3 - "$RESCUE_PROVENANCE" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
for status, count in sorted(data.get("counts_by_disposition", {}).items()):
    print(f"- {status}: {count} alinhamento(s)")
PY
    fi
    echo
    if [[ $n_reads -gt 0 ]]; then
      echo "> [!NOTE]"
      echo "> Os alinhamentos das leituras são apresentados separadamente da montagem e não estabelecem a origem biológica."
      echo
      echo "- **Total de leituras recuperadas:** ${n_reads}"
      echo "- **Arquivo de candidatos:** \`${RESCUE_TSV}\`"
      echo
      echo "### Até cinco leituras candidatas com maior pontuação de alinhamento (bitscore)"
      echo
      echo "|qseqid|sseqid|pident|length|qlen|aln_cov|adj_identity|evidence_class|evalue|bitscore|"
      echo "|---|---:|---:|---:|---:|---:|---:|---|---:|---:|"
      mapfile -t _rescue_top5 < <(tail -n +2 "$RESCUE_TSV" | sort -t$'\t' -k6,6nr)
      if [[ ${#_rescue_top5[@]} -gt 0 ]]; then
        printf '%s\n' "${_rescue_top5[@]:0:5}" | awk -F'\t' '{
          gsub(/\|/, "/", $2)
          printf "|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|\n",$1,$2,$3,$4,$7,$8,$9,$10,$5,$6
        }'
      fi
      echo
    fi
  fi

  echo "_Arquivos intermediários: \`${ADJ_TSV}\`, \`${LABELED_TSV}\`_"
} > "$OUT_TMP"
mv -f "$OUT_TMP" "$OUT"

echo "[OK] Relatório: $OUT"
echo "[OK] TSVs intermediários: $ADJ_TSV | $LABELED_TSV"
echo "[OK] Arquivo FASTA de candidatos: $HIT_CONTIGS_FA (${_ec_count} contig(s))"
