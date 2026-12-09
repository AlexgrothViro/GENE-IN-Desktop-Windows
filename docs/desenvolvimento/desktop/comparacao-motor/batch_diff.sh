#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Avaliação de controles de lote de cada repositório sobre as próprias execuções (IDs locais).
# Usa as mesmas variáveis de run_all.sh; rode depois dele.
set -uo pipefail
D="${DIFF_DIR:?}"
declare -A REPO=([desktop]="${DESKTOP_REPO:?}" [motor]="${MOTOR_REPO:?}")
declare -A VENV=([desktop]="${DESKTOP_VENV:?}" [motor]="${MOTOR_VENV:?}")
B="$D/batch"; rm -rf "$B"; mkdir -p "$B/qc/results/qc"
for s in POS NEG AMO; do
  printf '{"summary":{"after_filtering":{"total_reads":1000000}}}' > "$B/qc/results/qc/${s}_fastp.json"
done
header='batch_id\tsample_id\trole\tlibrary_mode\tumi_mode\tr1\tr2\texpected_target\n'
manifest() {  # nome, alvo declarado no positivo
  printf "$header" > "$B/$1.tsv"
  printf 'L1\tPOS\tpositive\tshotgun\tnone\tr1\tr2\t%s\n' "$2" >> "$B/$1.tsv"
  printf 'L1\tNEG\tnegative_extraction\tshotgun\tnone\tr1\tr2\t\n' >> "$B/$1.tsv"
  printf 'L1\tAMO\tsample\tshotgun\tnone\tr1\tr2\t\n' >> "$B/$1.tsv"
}
manifest certo GI2_TARGET_VIRUS_tgt
manifest alvo_errado GI2_NEAR_NON_TARGET_VIRUS_near
manifest ideal GI2_TARGET_VIRUS_tgt
printf 'sample_id\trun_id\nPOS\tdiff-local-S1-clean-positive\nNEG\tdiff-local-S3-dirty-negative\nAMO\tdiff-local-S2-dirty-sample\n' > "$B/map_certo.tsv"
cp "$B/map_certo.tsv" "$B/map_alvo_errado.tsv"
# Lote ideal: a amostra tem suporte medido (mesma biblioteca do S1) e o negativo é limpo.
printf 'sample_id\trun_id\nPOS\tdiff-local-S1-clean-positive\nNEG\tdiff-local-S3-dirty-negative\nAMO\tdiff-local-S1-clean-positive\n' > "$B/map_ideal.tsv"
for side in desktop motor; do
  for batch in certo alvo_errado ideal; do
    out="$B/$side-$batch"
    ( cd "${REPO[$side]}" && export PATH="${VENV[$side]}/bin:$PATH" &&
      python3 scripts/evidence/collect_batch_metrics.py --manifest "$B/$batch.tsv" --repo-root "$B/qc" \
        --evidence-root "$D/out/$side/local" --run-map "$B/map_$batch.tsv" --out "$out-metrics.tsv" &&
      python3 scripts/evidence/evaluate_controls.py --manifest "$B/$batch.tsv" \
        --sample-metrics "$out-metrics.tsv" --out "$out-controls.tsv" ) > "$out.log" 2>&1
    echo "$side $batch rc=$?"
  done
  # Aplica os estados do lote "certo" a uma cópia das execuções e lê o veredito final.
  A="$B/apply-$side"; mkdir -p "$A/samples"
  cp -a "$D/out/$side/local/runs/diff-local-S2-dirty-sample" "$A/samples/AMO"
  cp -a "$D/out/$side/local/runs/diff-local-S1-clean-positive" "$A/samples/POS"
  cp -a "$D/out/$side/local/runs/diff-local-S3-dirty-negative" "$A/samples/NEG"
  ( cd "${REPO[$side]}" && PATH="${VENV[$side]}/bin:$PATH" python3 scripts/evidence/apply_control_status.py \
      --statuses "$B/$side-certo-controls.tsv" --evidence-root "$A" \
      --activation-policy config/evidence_activation.json --profiles config/evidence_profiles.json ) > "$A.log" 2>&1
  for s in AMO POS NEG; do
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(sys.argv[2], sys.argv[3], d["control_status"], d["analysis_outcome"], d["evidence_level"])' \
      "$A/samples/$s/sample_evidence.json" "$side" "$s"
  done
done
