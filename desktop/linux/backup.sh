#!/usr/bin/env bash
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
    du --summarize --bytes --dereference --count-links -- "$@" >/dev/null
    # A dangling link is not a self-contained backup and must not be silently kept.
    broken="$(find -L "$@" -type l -print -quit)"
    [[ -z "$broken" ]] || { echo 'Há um link sem destino; corrija-o antes de exportar o backup.' >&2; exit 2; }
    (set -o noclobber; : > "$destination.partial")
    tar --dereference -cf "$destination.partial" -- "$@"
    ;;
  *) exit 2 ;;
esac
