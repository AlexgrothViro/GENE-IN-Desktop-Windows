#!/usr/bin/env bash
set -euo pipefail
archive="$1"
identity="$2"
runtime_id="$3"
[[ "$identity" =~ ^[a-f0-9]{64}$ ]] || exit 2
[[ "$runtime_id" =~ ^[a-f0-9]{40}$ ]] || exit 2
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl make python3 bzip2 tar gzip coreutils findutils passwd util-linux procps
id genein >/dev/null 2>&1 || useradd --create-home --shell /bin/bash genein
printf '[user]\ndefault=genein\n' > /etc/wsl.conf
source_dir="/home/genein/apps/$identity"
bundle_dir="/home/genein/runtimes/$runtime_id"
work=/home/genein/work
mkdir -p "$source_dir" "$work" "$bundle_dir"
exec 9>"$work/.desktop.lock"
flock -n 9 || { echo 'Feche o Gene-In antes de preparar ou reparar o ambiente.' >&2; exit 2; }
chown genein:genein "$work/.desktop.lock"
if [[ ! -f "$source_dir/.extracted" ]]; then
  tar -xf "$archive" -C "$source_dir" --no-same-owner
  for name in data results blastdb db logs; do
    mkdir -p "$work/$name"
    [[ ! -e "$source_dir/$name" ]] || { echo "Unexpected packaged data: $name" >&2; exit 2; }
    mkdir -p "$source_dir/$name"
  done
  touch "$source_dir/.extracted"
fi
mkdir -p "$work/config" "$work/tmp"
chown -R genein:genein "$source_dir" "$bundle_dir"
chown genein:genein "$work" "$work/config" "$work/tmp"
for name in data results blastdb db logs; do
  chown genein:genein "$work/$name"
  mountpoint -q "$source_dir/$name" || mount --bind "$work/$name" "$source_dir/$name"
done
printf '%s\n' "[INFO] Dados persistentes: $work"
runuser -u genein -- env HOME=/home/genein GENEIN_BUNDLE_DIR="$bundle_dir" bash "$source_dir/bundle/install_wsl.sh"
"$bundle_dir/env/bin/python" -m pip check
for tool in python blastn makeblastdb bowtie2 samtools fastp velveth spades.py mafft; do
  [[ -x "$bundle_dir/env/bin/$tool" ]] || { echo "Missing tool: $tool" >&2; exit 2; }
done
printf '%s\n' "$identity" > "$source_dir/.runtime-ready"
