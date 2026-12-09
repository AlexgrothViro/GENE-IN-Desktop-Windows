#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
REPO_ROOT="$(cd "$SCRIPTS_ROOT/.." && pwd)"
INCOMING_REF_FASTA="${REF_FASTA:-}"

CONFIG_FILE="${REPO_ROOT}/config/picornavirus.env"
LEGACY_CONFIG="${REPO_ROOT}/config.env"
if [[ -f "${CONFIG_FILE}" ]]; then
  # User config/generated metadata is resolved at runtime.
  # shellcheck disable=SC1090
  source "${CONFIG_FILE}"
elif [[ -f "${LEGACY_CONFIG}" ]]; then
  # User config/generated metadata is resolved at runtime.
  # shellcheck disable=SC1090
  source "${LEGACY_CONFIG}"
fi

source "${SCRIPTS_ROOT}/lib/common.sh"

if [[ $# -ne 1 ]]; then
  log_error "Uso: $0 <saida_fasta> (ex.: data/ref/ptv_db.fa)"
fi

OUT_FASTA="$1"
OUT_DIR="$(dirname "$OUT_FASTA")"

if [[ -n "$INCOMING_REF_FASTA" ]]; then
  python3 "$SCRIPTS_ROOT/lib/input_validation.py" fasta "$OUT_FASTA"
  log_info "Usando o FASTA local informado: $OUT_FASTA"
  exit 0
fi

mkdir -p "$OUT_DIR"

QUERY='"Teschovirus"[Organism]'
if python3 "$SCRIPTS_ROOT/lib/ncbi_reference.py" cached "$OUT_FASTA" nucleotide "$QUERY" "" >/dev/null; then
  log_info "Reutilizando FASTA com recibo de download verificado: $OUT_FASTA"
  exit 0
fi

have_edirect() {
  command -v esearch >/dev/null 2>&1 && command -v efetch >/dev/null 2>&1
}

if ! have_edirect; then
  cat >&2 <<'EOF'
ERRO: EDirect (esearch/efetch) não encontrado no PATH.
`esearch` e `efetch` fazem parte do pacote EDirect.
No Ubuntu/WSL, instale com:
  sudo apt update && sudo apt install -y ncbi-entrez-direct
Alternativa sem download NCBI: forneça um FASTA local em:
  data/ref/ptv.fa
(compat legado também aceito em: data/ref/ptv_db.fa)
EOF
  exit 1
fi

log_info "Baixando a referência da demonstração do NCBI."
staging="$(mktemp "${OUT_FASTA}.download.XXXXXX")"
trap 'rm -f -- "$staging" "${staging}.ncbi.json"' EXIT
if ! fetch_ncbi_fasta "$staging" nucleotide "$QUERY"; then
  log_error "Download da referência da demonstração não validado. O FASTA anterior foi preservado."
fi
mv -f -- "$staging" "$OUT_FASTA"
mv -f -- "${staging}.ncbi.json" "${OUT_FASTA}.ncbi.json"
log_info "FASTA validado em $OUT_FASTA"
