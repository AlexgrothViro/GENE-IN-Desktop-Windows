#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
source_dir="$1"
[[ "$source_dir" =~ ^/home/genein/apps/[a-f0-9]{64}$ ]] || exit 2
[[ -f "$source_dir/.runtime-ready" ]] || exit 2
for name in data results blastdb db logs; do
  mountpoint -q "$source_dir/$name" || mount --bind "/home/genein/work/$name" "$source_dir/$name"
done
