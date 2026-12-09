#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Cria o ambiente separado do montador opcional Gene-In Builder, dentro da
# distribuição do Desktop. Não altera o ambiente científico principal: o
# Builder, o MEGAHIT e o minimap2 ficam num prefixo próprio, criado só quando
# o usuário pede o Builder. Repetir o comando é seguro.
set -euo pipefail
source_dir="$1"
bundle_dir="$2"
[[ -d "$source_dir" && -d "$bundle_dir" ]] || { echo 'Ambiente do Gene-In ausente. Prepare o Gene-In antes do Builder.' >&2; exit 2; }

builder_source="$source_dir/third_party/genein-builder"
lock="$source_dir/third_party/builder-env.linux-64.explicit.txt"
target="$bundle_dir/builder-env"
micromamba="$bundle_dir/bin/micromamba"
[[ -s "$lock" && -d "$builder_source/src" ]] || { echo 'Pacote do Builder ausente nesta instalação.' >&2; exit 2; }
[[ -x "$micromamba" ]] || { echo "micromamba não encontrado em $micromamba. Repare o ambiente do Gene-In." >&2; exit 2; }

exec {lock_fd}>"$bundle_dir/.builder-install.lock"
flock "$lock_fd"

verify_builder() {
  local tool
  for tool in genein-builder minimap2 megahit; do
    [[ -x "$target/bin/$tool" ]] || { echo "Ferramenta ausente no ambiente do Builder: $tool" >&2; return 2; }
  done
  GENEIN_BUILDER_BIN="$target/bin/genein-builder" PATH="$target/bin:$PATH" \
    "$bundle_dir/env/bin/python" "$source_dir/scripts/pipeline/assemblers/builder_adapter.py" check
}

if [[ -f "$target/.builder-ready" ]] && verify_builder; then
  echo '[OK] Gene-In Builder disponível como opção de montador no painel.'
  exit 0
fi

# Preserve a preparação incompleta ou incompatível para diagnóstico.
if [[ -e "$target" ]]; then
  mv "$target" "$target.interrupted.$(date +%s%N)"
fi

echo '[INFO] Preparando o ambiente separado do Gene-In Builder.'
MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}" \
  "$micromamba" create --yes --prefix "$target" --file "$lock"
"$target/bin/python" -m pip install --no-build-isolation --no-deps --no-index "$builder_source"
verify_builder
touch "$target/.builder-ready"
echo '[OK] Gene-In Builder disponível como opção de montador no painel.'
