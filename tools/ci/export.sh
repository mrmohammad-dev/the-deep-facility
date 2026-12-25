#!/usr/bin/env bash
# Exports one preset and fails if no file comes out.
#   bash tools/ci/export.sh "<preset>" <output> [--export-release|--export-debug] [godot options]
set -euo pipefail
cd "$(dirname "$0")/../.."

preset="$1"
output="$2"
mode="${3:---export-release}"
if [[ $# -ge 3 ]]; then shift 3; else shift 2; fi

mkdir -p build "$(dirname "$output")"
touch build/.gdignore   # keeps exported files out of Godot's importer
log="build/export-$(basename "$output").log"

godot --headless --path . "$@" "$mode" "$preset" "$output" 2>&1 | tee "$log"

if [[ ! -s "$output" ]]; then
  echo "::error::Godot did not produce $output (see the log above)."
  exit 1
fi
ls -l "$output"
