#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Roda cada cenário pela etapa de evidência (scripts/evidence/run.sh) do Desktop e do Motor,
# com as mesmas entradas. Variáveis: DIFF_DIR (saída), DESKTOP_REPO, MOTOR_REPO,
# DESKTOP_VENV e MOTOR_VENV (ambiente Python com o pacote genein de cada repositório),
# BLAST_BIN (pasta do BLAST+ 2.17.0 fixado pelo ambiente). Bowtie2 e samtools no PATH.
set -uo pipefail
D="${DIFF_DIR:?}"
declare -A REPO=([desktop]="${DESKTOP_REPO:?}" [motor]="${MOTOR_REPO:?}")
declare -A VENV=([desktop]="${DESKTOP_VENV:?}" [motor]="${MOTOR_VENV:?}")
rm -rf "$D/out"
for side in desktop motor; do
  for db in local ncbi; do
    for q in "$D"/in/queries/*.fa; do
      name="$(basename "$q" .fa)"
      root="$D/out/$side/$db"
      mkdir -p "$root"
      args=(--sample "$name" --queries "$q" --composite-db "$D/in/db/$db/blast/panel"
            --subject-labels "$D/in/db/$db/labels.tsv"
            --profiles "${REPO[$side]}/config/evidence_profiles.json"
            --evidence-root "$root" --run-id "diff-$db-${name//_/-}" --threads 2)
      case "$name" in
        S1_*) args+=(--panel-fasta "$D/in/db/$db/panel.fa" --panel-index "$D/in/db/$db/bowtie2/panel"
                     --r1 "$D/in/reads/S1_R1.fq" --r2 "$D/in/reads/S1_R2.fq" --library-mode shotgun) ;;
        S3_*) args+=(--role negative_extraction --panel-fasta "$D/in/db/$db/panel.fa"
                     --panel-index "$D/in/db/$db/bowtie2/panel"
                     --r1 "$D/in/reads/NEG_R1.fq" --r2 "$D/in/reads/NEG_R2.fq" --library-mode shotgun) ;;
      esac
      ( cd "${REPO[$side]}" && PATH="${VENV[$side]}/bin:${BLAST_BIN:?}:$PATH" \
          bash scripts/evidence/run.sh "${args[@]}" ) > "$root/$name.log" 2>&1
      echo "$side $db $name rc=$?"
    done
  done
done
