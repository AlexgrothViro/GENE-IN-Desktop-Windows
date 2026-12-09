#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Painel de cada aplicativo abrindo as execuções do outro (e as próprias, como controle).
# Usa as variáveis de run_all.sh; rode depois dele. Cria worktrees descartáveis em
# $DIFF_DIR/painel e não toca nas cópias de trabalho dos dois repositórios.
set -euo pipefail
D="${DIFF_DIR:?}"; HERE="$(cd "$(dirname "$0")" && pwd)"
declare -A REPO=([desktop]="${DESKTOP_REPO:?}" [motor]="${MOTOR_REPO:?}")
declare -A PY=([desktop]="${DESKTOP_VENV:?}/bin/python" [motor]="${MOTOR_VENV:?}/bin/python")
P="$D/painel"; mkdir -p "$P"
cleanup() { for side in desktop motor; do git -C "${REPO[$side]}" worktree remove --force "$P/$side" 2>/dev/null || true; done; }
trap cleanup EXIT
for side in desktop motor; do
  git -C "${REPO[$side]}" worktree add -q --detach "$P/$side" HEAD
done
# O servidor do aplicativo lê DESKTOP_BUILD.json, gerado no empacotamento.
( cd "$P/desktop" && python3 -c 'import json,subprocess; h=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(); json.dump({"desktop_commit":h,"desktop_version":json.load(open("desktop/package.json"))["version"],"upstream_commit":h},open("DESKTOP_BUILD.json","w"),indent=2)' )
load() {  # leitor produtor
  rm -rf "$P/$1/results/evidence"
  for db in local ncbi; do for part in state runs; do
    mkdir -p "$P/$1/results/evidence/$part"; cp -a "$D/out/$2/$db/$part/." "$P/$1/results/evidence/$part/"
  done; done
}
runs=(diff-local-S1-clean-positive diff-local-S2-dirty-sample diff-ncbi-S7-non-target-best)
for reader in desktop motor; do
  for producer in desktop motor; do
    load "$reader" "$producer"
    "${PY[$reader]}" "$HERE/painel_api.py" "$P/$reader" "$D/out/$producer" > "$P/api_${reader}_le_${producer}.json"
    load "$reader" "$producer"
    node "$HERE/painel_navegador.js" "${PY[$reader]}" "$P/$reader" "${reader}_le_${producer}" "$P" "${runs[@]}" > "$P/nav_${reader}_le_${producer}.json"
    python3 - "$P/api_${reader}_le_${producer}.json" "$P/nav_${reader}_le_${producer}.json" <<'PY'
import collections, json, sys
api, nav = (json.load(open(path)) for path in sys.argv[1:3])
status = collections.Counter(run.get("status", "EXCEÇÃO") for run in api["runs"])
errors = collections.Counter(e for run in api["runs"] for e in run.get("errors", []))
tables = sum(1 for run in api["runs"] if run.get("datasets"))
problems = sorted({p for run in nav.get("runs", []) for p in run["problems"]})
pages = nav.get("runs", [])
downloads = sorted({f"{r['fragmentDownload']['status']} {r['fragmentDownload']['contentType']}" for r in pages})
print(f"{nav.get('label')}: {dict(status)}; tabelas lidas em {tables}/{len(api['runs'])}; "
      f"navegador: {len(pages)} páginas, problemas {problems or 'nenhum'}; "
      f"'A análise não concluiu' em {sum(r['analysisNotFinished'] for r in pages)}, "
      f"'Arquivos não validados' em {sum(r['unvalidatedFiles'] for r in pages)}; download de fragmentos: {downloads}")
for error, count in errors.most_common(3):
    print(f"  {count}× {error}")
PY
  done
done
