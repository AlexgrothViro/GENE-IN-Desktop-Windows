#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
source_dir="$1"
bundle_dir="$2"
ready_file="$3"
export HOME=/home/genein
for name in data results blastdb db logs; do
  mountpoint -q "$source_dir/$name" || { echo "Montagem de dados ausente: $name" >&2; exit 2; }
done
export GENEIN_WORK_ROOT=/home/genein/work
export GENEIN_CONFIG_FILE="$GENEIN_WORK_ROOT/config/picornavirus.env"
export GENEIN_ENV_BIN="$bundle_dir/env/bin"
export GENEIN_BUNDLE_DIR="$bundle_dir"
export GENEIN_ENV_DIR="$bundle_dir/env"
export TMPDIR="$GENEIN_WORK_ROOT/tmp"
export PATH="$bundle_dir/env/bin:$PATH"
# Entry points add their own script directories. Exporting generic modules
# such as evidence/common.py shadows SPAdes' own common package in children.
export PYTHONPATH="$source_dir/src"
cd "$source_dir"
exec "$bundle_dir/env/bin/python" "$source_dir/desktop/linux/server.py" --ready-file "$ready_file" "${@:4}"
