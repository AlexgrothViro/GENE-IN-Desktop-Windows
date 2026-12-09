#!/usr/bin/env bash
set -euo pipefail

# ── Funções padronizadas de log ──────────────────────────────────────────────
# Formato: [NÍVEL] [ETAPA] [AMOSTRA] — descrição — ação sugerida
#
# Identificadores de etapa (sem acento):
#   QC_PREFLIGHT, DATABASE_PREFLIGHT, QC_FASTP, HOST_FILTER, ASSEMBLY, RESCUE_READS,
#   BLAST, CLASSIFICACAO, REPORT, DASHBOARD
#
# Níveis: FATAL (interrompe), RECUPERADO (fallback), AVISO (não fatal), INFO

log_context()   { printf '%s' "${PIPELINE_ETAPA:+[${PIPELINE_ETAPA}] }${SAMPLE_NAME:+[${SAMPLE_NAME}]}"; }
log_fatal()     { echo "[FATAL]      $(log_context) — $*" >&2; exit 1; }
log_recovered() { echo "[RECUPERADO] $(log_context) — $*"; }
log_warning()   { echo "[AVISO]      $(log_context) — $*" >&2; }
log_info()      { echo "[INFO]       $(log_context) — $*"; }

# Aliases para compatibilidade com código existente (run_assembly_router.sh, etc.)
log_error() { log_fatal "$@"; }
log_warn()  { log_warning "$@"; }

resolve_path() {
  local path="$1"
  if [[ "$path" == /* ]]; then
    echo "$path"
  else
    echo "${REPO_ROOT}/${path}"
  fi
}

check_file() {
  if [[ ! -s "$1" ]]; then
    log_error "Arquivo não encontrado ou vazio: $1"
  fi
}

# BLAST+'s own -db argument parser reads its value as a whitespace-separated
# list of database names, so a single path containing spaces is otherwise
# misread as multiple databases. Wrapping the value in embedded literal
# quotes (part of the string BLAST+ receives, not shell quoting, which
# already preserves the path intact) makes it keep the whole path as one
# database name.
blast_db_arg() {
  local database="$1"
  if [[ "$database" == -* || "$database" == *[\"\'$'\n'$'\r']* ]]; then
    echo "[ERRO] Prefixo de banco BLAST inválido (começa com '-' ou contém aspas/quebra de linha): ${database}" >&2
    return 1
  fi
  if [[ "$database" == *[[:space:]]* ]]; then
    printf '"%s"' "$database"
  else
    printf '%s' "$database"
  fi
}

# Validate the database through the BLAST+ public interface instead of
# assuming a particular on-disk layout. This accepts both traditional
# single-volume databases and v5 aliases promoted to immutable generations.
validate_blast_database() {
  local database="$1"
  command -v blastdbcmd >/dev/null 2>&1 || return 127
  blastdbcmd -db "$(blast_db_arg "$database")" -info >/dev/null 2>&1
}

check_blast_database() {
  local database="$1"
  command -v blastdbcmd >/dev/null 2>&1 || \
    log_error "blastdbcmd não encontrado no PATH; instale BLAST+ antes de validar o banco."
  validate_blast_database "$database" || \
    log_error "Banco BLAST ausente, incompleto ou ilegível no prefixo: $database"
}

# Read the sequence count from the staged index, not its exit status alone.
check_blast_record_count() {
  local prefix="$1" expected="$2" info count
  info="$(LC_ALL=C blastdbcmd -db "$(blast_db_arg "$prefix")" -info)" || return 1
  count="$(awk -F ';' '$1 ~ /^[[:space:]]*[0-9][0-9,]*[[:space:]]+sequences?[[:space:]]*$/ {
    sub(/^[[:space:]]*/, "", $1); sub(/[[:space:]].*$/, "", $1); gsub(/,/, "", $1); print $1; exit
  }' <<<"$info")"
  if [[ "$count" != "$expected" ]]; then
    log_warning "Contagem do índice BLAST: ${count:-indisponível}; contagem esperada: ${expected}."
    return 1
  fi
  log_info "Índice BLAST conferido com ${count} registros."
}

# The caller passes an unpublished FASTA path. Both its bytes and its receipt
# are ready only once one complete attempt matches its own search snapshot.
# Exit status: 0 verified; 1 download not verified; 3 no records; 4 above
# max_count (the count is written to "${output}.count"); 5 no attempt obtained
# a search count.
fetch_ncbi_fasta() (
  local output="$1" ncbi_db="$2" query="$3" retmax="${4:-}" max_count="${5:-}"
  local retries="${EDIRECT_RETRIES:-3}" delay="${EDIRECT_RETRY_DELAY:-5}"
  local attempt count reported scratch counted=0
  local helper="${BASH_SOURCE[0]%/*}/ncbi_reference.py"
  local -a fetch_args=(-format fasta)

  [[ "$retries" =~ ^[1-9][0-9]*$ ]] || log_error "EDIRECT_RETRIES invalido: $retries (use um inteiro >= 1)"
  [[ "$delay" =~ ^[0-9]+$ ]] || log_error "EDIRECT_RETRY_DELAY invalido: $delay (use segundos inteiros >= 0)"
  [[ -z "$retmax" || "$retmax" =~ ^[1-9][0-9]*$ ]] || log_error "Limite de download deve ser um inteiro positivo."
  [[ -z "$max_count" || "$max_count" =~ ^[1-9][0-9]*$ ]] || log_error "DB_MAX_SEQUENCES deve ser um inteiro positivo."
  [[ -z "$retmax" ]] || fetch_args+=(-stop "$retmax")

  scratch="$(mktemp -d "${output}.edirect.XXXXXX")" || return 1
  trap 'rm -f -- "$scratch/search.xml" "$scratch/errors"; rmdir -- "$scratch"' EXIT
  for ((attempt = 1; attempt <= retries; attempt++)); do
    rm -f -- "$output" "${output}.ncbi.json"
    log_info "EDirect tentativa ${attempt}/${retries} (db=${ncbi_db})..."
    if esearch -db "$ncbi_db" -query "$query" > "$scratch/search.xml" 2> "$scratch/errors" &&
        count="$(python3 "$helper" count "$scratch/search.xml")"; then
      counted=1
      log_info "A consulta encontrou ${count} registros no NCBI."
      if [[ "$count" == 0 ]]; then
        log_warning 'A consulta do NCBI não encontrou registros.'
        return 3
      fi
      if [[ -n "$max_count" ]] && (( count > max_count )); then
        log_warning "A consulta tem ${count} registros, acima do limite ${max_count}. Confira DB_RETMAX ou a consulta."
        printf '%s\n' "$count" > "${output}.count"
        return 4
      fi
      if efetch "${fetch_args[@]}" < "$scratch/search.xml" > "$output" 2>> "$scratch/errors" &&
          ! grep -Eiq '^[[:space:]]*(ERROR:|curl:[[:space:]]*\([1-9][0-9]*\))' "$scratch/errors" &&
          reported="$(python3 "$helper" record "$output" "$ncbi_db" "$query" "$retmax" "$count")"; then
        log_info "FASTA conferido com ${reported} registros."
        return 0
      fi
    fi
    rm -f -- "$output" "${output}.ncbi.json"
    if grep -Eiq '^[[:space:]]*(ERROR:|curl:[[:space:]]*\([1-9][0-9]*\))' "$scratch/errors"; then
      log_warning 'EDirect registrou falha na consulta ou na transferência. A resposta não foi aceita.'
    else
      log_warning 'EDirect não entregou um FASTA verificável.'
    fi
    if (( attempt < retries )); then
      log_info "Aguardando ${delay}s antes de repetir o download..."
      sleep "$delay"
    fi
  done
  (( counted )) || return 5
  return 1
)
