#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Conversão FASTQ -> FASTA do resgate com cabeçalhos do SRA (@SRR.spot spot length=N).
# Motor antigo: trecho AWK de scripts/pipeline/sample_steps.sh (cat_fastq_to_fasta) na revisão
# MOTOR_OLD_REF (padrão 457873e, antes da correção), conferido antes de rodar.
# Motor atual e Desktop: scripts/pipeline/rescue_fastq_to_fasta.py de cada repositório.
set -euo pipefail
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
for i in 1 2 3 11 12; do
  s="$(python3 -c "import random,sys; r=random.Random(int(sys.argv[1])); print(''.join(r.choice('ACGT') for _ in range(60)))" "$i")"
  q="$(printf 'I%.0s' $(seq 60))"
  printf '@SRR35877151.%s %s length=60\n%s\n+\n%s\n' "$i" "$i" "$s" "$q" >> "$W/R1.fq"
  printf '@SRR35877151.%s %s length=60\n%s\n+\n%s\n' "$i" "$i" "$(rev <<<"$s")" "$q" >> "$W/R2.fq"
done
git -C "${MOTOR_REPO:?}" show "${MOTOR_OLD_REF:-457873e}:scripts/pipeline/sample_steps.sh" \
  | grep -qF 'if (mate != "" && id !~ /(\/[12]|[.][12])$/) id=id "/" mate'
conv() { awk -v mate="$2" 'NR%4==1{header=$0; sub(/^@/, "", header); split(header, parts, /[[:space:]]+/); id=parts[1]; rest=substr(header, length(id) + 1); if (mate != "" && id !~ /(\/[12]|[.][12])$/) id=id "/" mate; print ">" id rest} NR%4==2{print}' "$1"; }
{ conv "$W/R1.fq" 1; conv "$W/R2.fq" 2; } > "$W/motor_antigo.fa"
python3 "${MOTOR_REPO}/scripts/pipeline/rescue_fastq_to_fasta.py" --r1 "$W/R1.fq" --r2 "$W/R2.fq" --out "$W/motor.fa"
python3 "${DESKTOP_REPO:?}/scripts/pipeline/rescue_fastq_to_fasta.py" --r1 "$W/R1.fq" --r2 "$W/R2.fq" --out "$W/desktop.fa"
cmp -s "$W/motor.fa" "$W/desktop.fa" && echo "motor atual e desktop: FASTA idênticos" || echo "motor atual e desktop: FASTA diferentes"
for side in motor_antigo motor desktop; do
  echo "$side: $(grep -c '>' "$W/$side.fa") registros, $(grep '>' "$W/$side.fa" | sort -u | wc -l) cabeçalhos únicos"
done
