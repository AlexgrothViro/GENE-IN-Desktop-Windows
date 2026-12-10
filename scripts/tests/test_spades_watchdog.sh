#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Watchdog opcional do SPAdes/metaSPAdes (achado #21 do parecer de 10/12/2026).
# GENEIN_SPADES_TIMEOUT_SECONDS vazio ou 0 (padrão): comportamento de antes, sem limite.
# Com N > 0: ao passar de N s, o SPAdes e os processos filhos são encerrados e o script
# sai com 124 e uma mensagem clara. spades.py falso que dorme; não é benchmark.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"
TMP_DIR="$(mktemp -d /tmp/genein-spades-watchdog.XXXXXX)"
trap 'rm -rf "$TMP_DIR"' EXIT
mkdir -p "$TMP_DIR/bin"

python3 - "$TMP_DIR" <<'PY'
from pathlib import Path
import gzip
import sys

out = Path(sys.argv[1])
for mate in (1, 2):
    with gzip.open(out / f"R{mate}.fastq.gz", "wt", encoding="ascii") as handle:
        handle.write(f"@pair/{mate}\n{'ACGT' * 37}AC\n+\n{'I' * 150}\n")
PY

# spades.py falso: dorme FAKE_SLEEP s com um filho (como spades-core) e grava o PID do filho.
cat >"$TMP_DIR/bin/spades.py" <<'FAKE_SPADES'
#!/usr/bin/env bash
set -euo pipefail
out=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    -o) out="$2"; shift 2 ;;
    *) shift ;;
  esac
done
sleep "${FAKE_SLEEP:-0}" &
echo $! > "$FAKE_CHILD_PID"
wait
mkdir -p "$out"
printf '>long\n%s\n' "$(printf 'A%.0s' {1..300})" > "$out/contigs.fasta"
FAKE_SPADES
chmod +x "$TMP_DIR/bin/spades.py"

fail() { echo "FAIL: $*" >&2; exit 1; }
# Vivo = existe e não é zumbi. Um filho encerrado e reparentado ao init fica <defunct> até ser
# recolhido; sob carga isso passa de 1 s e kill -0 ainda responde (falso "ficou rodando").
alive() { local state; state="$(ps -o stat= -p "$1" 2>/dev/null)" || return 1; [[ -n "$state" && "$state" != Z* ]]; }

# run_wrapper <script> <case> <sleep> [timeout]
run_wrapper() {
  local script="$1" case_dir="$2" sleep_s="$3" limit="${4-}"
  local -a extra=()
  [[ "$script" == spades.sh ]] && extra=(spades)
  set +e
  env PATH="$TMP_DIR/bin:$PATH" PIPELINE_CONFIG_LOADED=1 \
    R1="$TMP_DIR/R1.fastq.gz" R2="$TMP_DIR/R2.fastq.gz" \
    ASSEMBLY_DIR="$TMP_DIR/$case_dir" GENEIN_WORK_ROOT="$TMP_DIR/$case_dir/work" \
    FAKE_SLEEP="$sleep_s" FAKE_CHILD_PID="$TMP_DIR/$case_dir.child" \
    ${limit:+GENEIN_SPADES_TIMEOUT_SECONDS="$limit"} \
    bash "scripts/pipeline/assemblers/$script" WATCH 1 "" "${extra[@]}" >"$TMP_DIR/$case_dir.log" 2>&1
  local rc=$?
  set -e
  return "$rc"
}

for script in spades.sh metaspades.sh; do
  name="${script%.sh}"
  # 1. Sem variável: o SPAdes que demora 3 s conclui (padrão desligado, comportamento preservado).
  rc=0; run_wrapper "$script" "${name}_default" 3 || rc=$?
  [[ $rc -eq 0 ]] || { cat "$TMP_DIR/${name}_default.log" >&2; fail "$script sem limite deveria concluir (saiu $rc)"; }
  grep -q "tempo-limite" "$TMP_DIR/${name}_default.log" && fail "$script sem limite não pode citar tempo-limite"
  # 2. Limite 0 também é desligado.
  rc=0; run_wrapper "$script" "${name}_zero" 1 0 || rc=$?
  [[ $rc -eq 0 ]] || fail "$script com limite 0 deveria concluir (saiu $rc)"
  # 3. Limite de 2 s com SPAdes travado (60 s): encerra, sai 124, mensagem clara, sem filho órfão.
  start=$SECONDS
  rc=0; run_wrapper "$script" "${name}_hang" 60 2 || rc=$?
  elapsed=$((SECONDS - start))
  [[ $rc -eq 124 ]] || { cat "$TMP_DIR/${name}_hang.log" >&2; fail "$script travado deveria sair 124 (saiu $rc)"; }
  (( elapsed < 30 )) || fail "$script: watchdog demorou ${elapsed}s"
  grep -q "tempo-limite de 2 s" "$TMP_DIR/${name}_hang.log" || fail "$script: mensagem do tempo-limite ausente"
  grep -q "GENEIN_SPADES_TIMEOUT_SECONDS" "$TMP_DIR/${name}_hang.log" || fail "$script: mensagem não nomeia a variável"
  child="$(cat "$TMP_DIR/${name}_hang.child")"
  sleep 1
  if alive "$child"; then kill "$child"; fail "$script: processo filho do SPAdes ficou rodando"; fi
  [[ ! -s "$TMP_DIR/${name}_hang/WATCH_${name}/contigs.fasta" ]] || fail "$script: publicou contigs após o tempo-limite"
  # 4. Valor inválido é recusado antes de rodar.
  rc=0; run_wrapper "$script" "${name}_bad" 0 abc || rc=$?
  [[ $rc -ne 0 && $rc -ne 124 ]] || fail "$script: valor inválido deveria ser recusado (saiu $rc)"
  grep -q "GENEIN_SPADES_TIMEOUT_SECONDS" "$TMP_DIR/${name}_bad.log" || fail "$script: recusa sem nomear a variável"
  # 5. Número grande demais (estouraria a aritmética do bash e viraria limite negativo) é recusado.
  rc=0; run_wrapper "$script" "${name}_huge" 0 9223372036854775808 || rc=$?
  [[ $rc -ne 0 && $rc -ne 124 ]] || fail "$script: valor grande demais deveria ser recusado (saiu $rc)"
  grep -q "GENEIN_SPADES_TIMEOUT_SECONDS" "$TMP_DIR/${name}_huge.log" || fail "$script: recusa do valor grande sem nomear a variável"
done
echo "[OK] watchdog do SPAdes: desligado por padrão; com limite encerra a árvore e sai 124"
