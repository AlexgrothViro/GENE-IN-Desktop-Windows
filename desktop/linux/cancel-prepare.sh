#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
# Uso: cancel-prepare.sh OPERACAO [DISTRIBUICAO]
# Sem DISTRIBUICAO, a preparação (prepare.sh); com ela, a instalação do Gene-In Builder
# (install-builder.sh), que registra a operação dentro da própria distribuição.
operation="$1"
[[ "$operation" =~ ^[a-f0-9-]{36}$ ]] || exit 2
record="/var/run/genein-prepare-$operation"
if [[ -n "${2:-}" ]]; then
  [[ -d "$2" && ! -L "$2" ]] || exit 2
  record="$2/.builder-install-$operation"
fi
[[ -f "$record" ]] || exit 0
read -r pid ticks < "$record"
[[ "$pid" =~ ^[0-9]+$ && "$ticks" =~ ^[0-9]+$ ]] || exit 2
[[ -r "/proc/$pid/stat" ]] || exit 0
[[ "$(awk '{print $22}' "/proc/$pid/stat")" == "$ticks" ]] || exit 2
[[ "$(awk '{print $5}' "/proc/$pid/stat")" == "$pid" ]] || exit 2
tr '\0' '\n' < "/proc/$pid/cmdline" | grep -Fxq -- "$operation" || exit 2
kill -TERM -- "-$pid"
