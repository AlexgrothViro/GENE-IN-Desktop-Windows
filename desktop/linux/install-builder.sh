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
micromamba="$HOME/.local/bin/micromamba"
[[ -s "$lock" && -d "$builder_source/src" ]] || { echo 'Pacote do Builder ausente nesta instalação.' >&2; exit 2; }
[[ -x "$micromamba" ]] || { echo "micromamba não encontrado em $micromamba. Repare o ambiente do Gene-In." >&2; exit 2; }

# Um prefixo interrompido fica guardado, nunca apagado em silêncio.
if [[ -e "$target" && ! -x "$target/bin/minimap2" ]]; then
  mv "$target" "$target.interrupted.$(date +%s%N)"
fi

if [[ ! -f "$target/.builder-ready" ]]; then
  echo '[INFO] Baixando MEGAHIT 1.2.9 e minimap2 2.28 (cerca de 220 MB). O ambiente do Gene-In não é alterado.'
  MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}" \
    "$micromamba" create --yes --prefix "$target" --file "$lock"
  # O Builder é Python puro e sem dependências: instala sem tocar na rede.
  "$target/bin/python" -m pip install --no-build-isolation --no-deps --no-index "$builder_source"
  touch "$target/.builder-ready"
fi

for tool in genein-builder minimap2 megahit; do
  [[ -x "$target/bin/$tool" ]] || { echo "Ferramenta ausente no ambiente do Builder: $tool" >&2; exit 2; }
done

# Confere a versão e o contrato pelo próprio adaptador, sem montar sequências.
GENEIN_BUILDER_BIN="$target/bin/genein-builder" PATH="$target/bin:$PATH" \
  "$bundle_dir/env/bin/python" "$source_dir/scripts/pipeline/assemblers/builder_adapter.py" check
echo '[OK] Gene-In Builder disponível como opção de montador no painel.'
