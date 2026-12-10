#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Cria o ambiente separado do montador opcional Gene-In Builder, dentro da
# distribuição do Desktop. Não altera o ambiente científico principal: o
# Builder, o MEGAHIT e o minimap2 ficam num prefixo próprio, criado só quando
# o usuário pede o Builder. Repetir o comando é seguro.
#
# Uso: install-builder.sh FONTE DISTRIBUICAO [OPERACAO]
# OPERACAO (UUID) registra este processo em DISTRIBUICAO/.builder-install-OPERACAO,
# para que cancel-prepare.sh OPERACAO DISTRIBUICAO possa encerrá-lo (botão Cancelar).
#
# Códigos: 0 pronto; 2 ambiente ou pacote ausente; 3 sem espaço; 4 outra instalação
# em andamento; 5 falha no download; 130 cancelada; outro: falha na instalação.
set -euo pipefail
source_dir="$1"
bundle_dir="$2"
operation="${3:-}"
[[ -d "$source_dir" && -d "$bundle_dir" ]] || { echo 'Ambiente do Gene-In ausente. Prepare o Gene-In antes do Builder.' >&2; exit 2; }
[[ -z "$operation" || "$operation" =~ ^[a-f0-9-]{36}$ ]] || { echo 'Operação inválida.' >&2; exit 2; }

builder_source="$source_dir/third_party/genein-builder"
lock="$source_dir/third_party/builder-env.linux-64.explicit.txt"
target="$bundle_dir/builder-env"
micromamba="$bundle_dir/bin/micromamba"
[[ -s "$lock" && -d "$builder_source/src" ]] || { echo 'Pacote do Builder ausente nesta instalação.' >&2; exit 2; }
[[ -x "$micromamba" ]] || { echo "micromamba não encontrado em $micromamba. Repare o ambiente do Gene-In." >&2; exit 2; }
expected="$(sed -n 's/^__version__ = "\([^"]*\)"$/\1/p' "$builder_source/src/genein_builder/__init__.py" 2>/dev/null || true)"
[[ -n "$expected" ]] || { echo 'Versão do Gene-In Builder incluído não encontrada.' >&2; exit 2; }

exec {lock_fd}>"$bundle_dir/.builder-install.lock"
if ! flock -n "$lock_fd"; then
  echo 'Já existe uma instalação do Gene-In Builder em andamento. Aguarde o fim dela.' >&2
  exit 4
fi

record=""
replaced=""
finish() {
  local code=$?
  [[ -z "$record" ]] || rm -f -- "$record"
  if [[ -n "$replaced" && -d "$replaced" ]]; then
    # Update that did not finish: the previous, working Builder comes back.
    if [[ -e "$target" ]]; then
      mv -- "$target" "$target.interrupted.$(date +%s%N)"
    fi
    mv -- "$replaced" "$target"
    echo 'A atualização não terminou; o Gene-In Builder anterior continua instalado.' >&2
  fi
  exit "$code"
}
trap finish EXIT
trap 'echo "Instalação do Gene-In Builder cancelada." >&2; exit 130' TERM INT HUP
if [[ -n "$operation" ]]; then
  record="$bundle_dir/.builder-install-$operation"
  printf '%s %s\n' "$$" "$(awk '{print $22}' "/proc/$$/stat")" > "$record"
fi

installed_version() {
  local tool
  for tool in genein-builder minimap2 megahit; do
    [[ -x "$target/bin/$tool" ]] || { echo "Ferramenta ausente no ambiente do Builder: $tool" >&2; return 2; }
  done
  GENEIN_BUILDER_BIN="$target/bin/genein-builder" PATH="$target/bin:$PATH" \
    "$bundle_dir/env/bin/python" "$source_dir/scripts/pipeline/assemblers/builder_adapter.py" check |
    sed -n 's/.*"version": *"\([^"]*\)".*/\1/p'
}

if [[ -f "$target/.builder-ready" ]] && current="$(installed_version)" && [[ -n "$current" ]]; then
  if [[ "$current" == "$expected" ]]; then
    echo "[OK] Gene-In Builder $current disponível como opção de montador no painel."
    exit 0
  fi
  echo "[INFO] Atualizando o Gene-In Builder $current para a versão incluída ($expected)."
  replaced="$target.replaced.$(date +%s%N)"
  mv -- "$target" "$replaced"
elif [[ -e "$target" ]]; then
  # Preserve a preparação incompleta ou incompatível para diagnóstico.
  mv -- "$target" "$target.interrupted.$(date +%s%N)"
fi

# The separate environment takes about 1 GB once extracted, plus the package cache (~2 GiB in all).
needed_gib="${GENEIN_BUILDER_MIN_FREE_GIB:-2}"
free_gib="$(df -Pk -- "$bundle_dir" 2>/dev/null | awk 'NR == 2 {printf "%d\n", $4 / 1048576}')"
if [[ -n "$free_gib" ]] && (( free_gib < needed_gib )); then
  echo "Espaço insuficiente para instalar o Gene-In Builder: ${free_gib} GB livres no disco do ambiente, são necessários cerca de ${needed_gib} GB. Use o botão Liberar espaço ou libere espaço no disco e tente de novo." >&2
  exit 3
fi

echo '[INFO] Preparando o ambiente separado do Gene-In Builder.'
# Same package cache as the scientific environment (install_wsl.sh): nothing goes to ~/micromamba.
download_log="$(mktemp "$bundle_dir/.builder-download.XXXXXX")"
if ! MAMBA_ROOT_PREFIX="$bundle_dir/mamba" "$micromamba" create --yes --prefix "$target" --file "$lock" \
    2> >(tee "$download_log" >&2); then
  wait  # tee flushes the last lines before they are read
  if grep -Eiq 'resolve host|could not connect|connection (refused|reset|timed out)|network is unreachable|temporary failure in name resolution|timed out|ssl|curl error|download error' "$download_log"; then
    echo 'Não foi possível baixar os pacotes do Gene-In Builder. Verifique a conexão com a internet e tente de novo; o ambiente principal do Gene-In não foi alterado.' >&2
  else
    echo 'A criação do ambiente do Gene-In Builder falhou; o ambiente principal do Gene-In não foi alterado. Salve o diagnóstico se o erro se repetir.' >&2
  fi
  rm -f -- "$download_log"
  exit 5
fi
rm -f -- "$download_log"
"$target/bin/python" -m pip install --no-build-isolation --no-deps --no-index "$builder_source"
current="$(installed_version)"
[[ "$current" == "$expected" ]] || { echo "Gene-In Builder instalado responde $current; esperado $expected." >&2; exit 1; }
touch "$target/.builder-ready"
if [[ -n "$replaced" ]]; then
  rm -rf --one-file-system -- "$replaced"
  replaced=""
fi
echo "[OK] Gene-In Builder $current disponível como opção de montador no painel."
