#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
mode="$1"; root="$2"; shift 2
cd "$root"
case "$mode" in
  measure)
    # Dereference file/directory links, count aliases, fail on inaccessible/cyclic links.
    exec du --summarize --bytes --dereference --count-links -- "$@"
    ;;
  create)
    destination="$1"; shift
    exec 9>.desktop.lock
    flock -n 9 || { echo 'Encerre o painel antes do backup.' >&2; exit 2; }
    # A dangling link is not a self-contained backup and must not be silently kept.
    broken="$(find -L "$@" -type l -print -quit)"
    [[ -z "$broken" ]] || { printf 'Há um link sem destino; corrija-o antes de exportar o backup: %s\n' "$broken" >&2; exit 2; }
    du --summarize --bytes --dereference --count-links -- "$@" >/dev/null
    partial="$destination.partial"
    identity=''
    cleanup() {
      result=$?
      trap - EXIT
      if (( result != 0 )) && [[ -n "$identity" && ! -L "$partial" && "$(stat -c '%d:%i' -- "$partial" 2>/dev/null || true)" == "$identity" ]]; then
        rm -f -- "$partial" || printf 'Não foi possível remover o parcial desta execução: %s\n' "$partial" >&2
      fi
      exit "$result"
    }
    trap cleanup EXIT
    trap 'exit 130' INT TERM
    (set -o noclobber; : > "$destination.partial")
    identity="$(stat -c '%d:%i' -- "$partial")"
    tar --dereference -cf "$destination.partial" -- "$@"
    ;;
  *) exit 2 ;;
esac
