#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Watchdog opcional do SPAdes e do metaSPAdes (achado #21 do parecer de 10/12/2026).
#
# GENEIN_SPADES_TIMEOUT_SECONDS vazio ou 0 (padrão): o comando roda como antes, sem limite.
# Com N > 0: passados N segundos, o comando e os processos filhos recebem TERM (e KILL
# 10 s depois, se ainda vivos) e a função devolve 124 com uma mensagem que diz o que
# aconteceu e o que fazer. Ligar um padrão é decisão do autor; o valor depende do
# tamanho da amostra e da máquina.
#
# O comando continua no mesmo grupo de processos do script: o cancelamento de um
# trabalho (killpg) chega ao SPAdes como antes. Não usa `timeout`, que cria outro grupo.

GENEIN_SPADES_TIMEOUT_CODE=124

genein_spades_timeout_seconds() {
  local value="${GENEIN_SPADES_TIMEOUT_SECONDS:-}"
  [[ -z "$value" ]] && { printf '0\n'; return 0; }
  if ! [[ "$value" =~ ^[0-9]+$ ]]; then
    echo "[ERRO] GENEIN_SPADES_TIMEOUT_SECONDS deve ser um número inteiro de segundos (0 desliga): '$value'." >&2
    return 2
  fi
  # Até 9 algarismos (mais de 31 anos): acima disso a aritmética do bash estoura e o limite
  # viraria negativo, encerrando o SPAdes na hora.
  local digits="${value#"${value%%[!0]*}"}"
  if [[ "$digits" =~ ^[0-9]{10,}$ ]]; then
    echo "[ERRO] GENEIN_SPADES_TIMEOUT_SECONDS grande demais: '$value'. Use até 999999999 segundos (0 desliga)." >&2
    return 2
  fi
  printf '%d\n' "$((10#$value))"
}

_genein_descendants() {
  local child
  for child in $(pgrep -P "$1" 2>/dev/null); do
    _genein_descendants "$child"
    printf '%s\n' "$child"
  done
}

_genein_signal_tree() {
  local signal="$1" root="$2" pid
  for pid in $(_genein_descendants "$root") "$root"; do
    kill "-$signal" "$pid" 2>/dev/null || true
  done
}

# genein_run_with_watchdog LABEL comando [args...]
genein_run_with_watchdog() {
  local label="$1"; shift
  local limit
  limit="$(genein_spades_timeout_seconds)" || return 2
  if (( limit == 0 )); then
    "$@"
    return
  fi
  "$@" &
  local pid=$! start=$SECONDS rc=0
  while kill -0 "$pid" 2>/dev/null; do
    if (( SECONDS - start >= limit )); then
      echo "[ERRO] ${label} excedeu o tempo-limite de ${limit} s (GENEIN_SPADES_TIMEOUT_SECONDS) e foi encerrado." \
        "Isso costuma indicar travamento de disco ou memória no WSL. Confira o log do montador;" \
        "para amostras grandes, aumente o limite ou use 0 para desligá-lo." >&2
      _genein_signal_tree TERM "$pid"
      local grace=$SECONDS
      while kill -0 "$pid" 2>/dev/null && (( SECONDS - grace < 10 )); do sleep 1; done
      _genein_signal_tree KILL "$pid"
      wait "$pid" 2>/dev/null || true
      return "$GENEIN_SPADES_TIMEOUT_CODE"
    fi
    sleep 1
  done
  wait "$pid" || rc=$?
  return "$rc"
}
