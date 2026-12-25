#!/usr/bin/env bash
# Downloads the pinned Godot editor and, with --templates, its export templates.
#   GODOT_VERSION=4.7.2 bash tools/ci/setup_godot.sh [--templates]
set -euo pipefail

: "${GODOT_VERSION:?set GODOT_VERSION, for example 4.7.2}"
base="https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable"
name="Godot_v${GODOT_VERSION}-stable"
work="${RUNNER_TEMP:-/tmp}/godot"
mkdir -p "$work/bin"

fetch() {
  curl --fail --location --retry 3 --silent --show-error -o "$2" "$1"
}

fetch "$base/${name}_linux.x86_64.zip" "$work/editor.zip"
unzip -q -o "$work/editor.zip" -d "$work/editor"
install -m 755 "$work/editor/${name}_linux.x86_64" "$work/bin/godot"

if [[ "${1:-}" == "--templates" ]]; then
  templates_dir="$HOME/.local/share/godot/export_templates/${GODOT_VERSION}.stable"
  fetch "$base/${name}_export_templates.tpz" "$work/templates.tpz"
  rm -rf "$work/templates" "$templates_dir"
  unzip -q -o "$work/templates.tpz" -d "$work"
  mkdir -p "$(dirname "$templates_dir")"
  mv "$work/templates" "$templates_dir"
  rm "$work/templates.tpz"
fi

echo "$work/bin" >> "${GITHUB_PATH:-/dev/null}"
"$work/bin/godot" --version || true
