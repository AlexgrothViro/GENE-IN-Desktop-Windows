#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
archive="$1"
identity="$2"
runtime_id="$3"
operation="$4"
[[ "$operation" =~ ^[a-f0-9-]{36}$ ]] || exit 2
operation_file="/var/run/genein-prepare-$operation"
printf '%s %s\n' "$$" "$(awk '{print $22}' /proc/$$/stat)" > "$operation_file"
trap 'rm -f "$operation_file"' EXIT
trap 'exit 130' TERM INT
[[ "$identity" =~ ^[a-f0-9]{64}$ ]] || exit 2
[[ "$runtime_id" =~ ^[a-f0-9]{64}$ ]] || exit 2
export DEBIAN_FRONTEND=noninteractive
work=/home/genein/work
mkdir -p "$work"
exec 9>"$work/.desktop.lock"
flock -n 9 || { echo 'Há uma preparação ou sessão ativa. Aguarde ou encerre o Gene-In.' >&2; exit 2; }
# A previous marker does not prove the current package contract is satisfied.
missing_system=0
for tool in gcc git make python3 curl bzip2 tar gzip flock runuser ps; do
  command -v "$tool" >/dev/null 2>&1 || missing_system=1
done
if [[ ! -f /etc/genein-system-ready ]] || (( missing_system )); then
  if ! apt-get update --error-on=any; then
    printf '%s\n' '[ERRO] O WSL não conseguiu atualizar o índice de pacotes do Ubuntu. Verifique a conexão de rede no WSL e tente Preparar / reparar novamente. Consulte o diagnóstico para ver o erro do APT.' >&2
    exit 2
  fi
  apt-get install -y ca-certificates curl gcc git make python3 bzip2 tar gzip coreutils findutils passwd util-linux procps
  dpkg-query -W -f='${Package}\t${Version}\n' > /etc/genein-system-packages.tsv
  touch /etc/genein-system-ready
fi
id genein >/dev/null 2>&1 || useradd --create-home --shell /bin/bash genein
chown genein:genein /home/genein
runuser -u genein -- test -w /home/genein
printf '[user]\ndefault=genein\n' > /etc/wsl.conf
source_dir="/home/genein/apps/$identity"
bundle_dir="/home/genein/runtimes/$runtime_id"
mkdir -p "$source_dir" "$work" "$bundle_dir"
chown genein:genein "$work/.desktop.lock"
if [[ ! -f "$source_dir/.extracted" ]]; then
  [[ "$(sha256sum "$archive" | cut -d' ' -f1)" == "$identity" ]] || exit 2
  # Extraction has no user data yet; repeating it after interruption is safe.
  tar -xf "$archive" -C "$source_dir" --no-same-owner
  for name in data results blastdb db logs; do
    mkdir -p "$work/$name"
    mkdir -p "$source_dir/$name"
  done
  find "$source_dir" \( -path "$source_dir/data" -o -path "$source_dir/results" -o -path "$source_dir/blastdb" -o -path "$source_dir/db" -o -path "$source_dir/logs" \) -prune -o -exec chown -h genein:genein {} +
  touch "$source_dir/.extracted"
fi
mkdir -p "$work/config" "$work/tmp"
chown genein:genein "$bundle_dir"
chown genein:genein "$work" "$work/config" "$work/tmp"
for name in data results blastdb db logs; do
  chown genein:genein "$work/$name"
  mountpoint -q "$source_dir/$name" || mount --bind "$work/$name" "$source_dir/$name"
done
printf '%s\n' "[INFO] Dados persistentes: $work"
if [[ ! -f "$bundle_dir/.ready" ]]; then
  if [[ -e "$bundle_dir/env" ]]; then
    # Never relocate a successful Conda prefix; quarantine only an incomplete one.
    mv "$bundle_dir/env" "$bundle_dir/env.interrupted.$(date +%s%N)"
  fi
  # The app already refused under 4 GB before preparing (desktop/space.cjs); keep the same floor here.
  runuser -u genein -- env HOME=/home/genein GENEIN_BUNDLE_DIR="$bundle_dir" GENEIN_ENV_MIN_FREE_GIB=4 bash "$source_dir/bundle/install_wsl.sh"
  # Freeze the core package; later desktop code is selected by PYTHONPATH.
  # A reusable dependency prefix must not contain an editable link to apps/<hash>.
  runuser -u genein -- env HOME=/home/genein "$bundle_dir/env/bin/python" -m pip install --no-build-isolation --no-deps --force-reinstall "$source_dir"
fi
"$bundle_dir/env/bin/python" -m pip check
for tool in python blastn makeblastdb bowtie2 samtools fastp velveth spades.py metaspades.py mafft; do
  [[ -x "$bundle_dir/env/bin/$tool" ]] || { echo "Missing tool: $tool" >&2; exit 2; }
done
if [[ ! -x "$bundle_dir/env/bin/iqtree" && ! -x "$bundle_dir/env/bin/iqtree2" && ! -x "$bundle_dir/env/bin/iqtree3" ]]; then
  echo 'IQ-TREE ausente.' >&2; exit 2
fi
"$bundle_dir/env/bin/python" "$source_dir/bundle/verify_environment.py" "$bundle_dir/env" "$source_dir/environment.linux-64.explicit.txt"
runuser -u genein -- env HOME=/home/genein "$bundle_dir/env/bin/python" "$source_dir/desktop/linux/preflight.py" "$source_dir" "$bundle_dir"
touch "$bundle_dir/.ready"
printf '%s\n' "$identity" > "$source_dir/.runtime-ready"
