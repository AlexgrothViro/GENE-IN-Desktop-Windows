#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Frees only incomplete dependency prefixes that prepare.sh set aside as
# runtimes/<id>/env.interrupted.<n>, and Builder prefixes that install-builder.sh
# set aside as runtimes/<id>/builder-env.interrupted.<n>. It never touches apps/<hash> (whose data
# directories are bind mounts of work/), work/ itself or a completed env.
set -euo pipefail
mode="$1"; home="$2"
runtimes="$home/runtimes"
list() {
  [[ -d "$runtimes" && ! -L "$runtimes" ]] || return 0
  # find does not follow links: a linked prefix or parent is never listed.
  find "$runtimes" -mindepth 2 -maxdepth 2 -type d -regextype posix-extended \
    -regex '.*/[a-f0-9]{64}/(builder-)?env\.interrupted\.[0-9]+' -print0
}
case "$mode" in
  measure)
    total=0; count=0
    while IFS= read -r -d '' directory; do
      size="$(du --summarize --bytes -- "$directory" | cut -f1)"
      total=$((total + size)); count=$((count + 1))
    done < <(list)
    printf '%s %s\n' "$total" "$count"
    ;;
  remove)
    [[ -d "$home/work" ]] || { printf '0\n'; exit 0; }
    exec 9>"$home/work/.desktop.lock"
    flock -n 9 || { echo 'Encerre o painel e aguarde a preparação antes de liberar espaço.' >&2; exit 2; }
    count=0
    while IFS= read -r -d '' directory; do
      [[ -d "$directory" && ! -L "$directory" ]] || continue
      rm -rf --one-file-system -- "$directory"
      count=$((count + 1))
    done < <(list)
    printf '%s\n' "$count"
    ;;
  *) exit 2 ;;
esac
