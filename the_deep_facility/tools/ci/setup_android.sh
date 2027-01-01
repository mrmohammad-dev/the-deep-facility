#!/usr/bin/env bash
# Tells headless Godot where the Android SDK and JDK are and makes a debug key if there is none.
# Run it after the first import, so Godot does not overwrite the editor settings.
set -euo pipefail

: "${GODOT_VERSION:?}" "${ANDROID_HOME:?}" "${JAVA_HOME:?}"

keystore="$HOME/.android/debug.keystore"
if [[ ! -f "$keystore" ]]; then
  mkdir -p "$(dirname "$keystore")"
  keytool -genkeypair -noprompt -keystore "$keystore" -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Android Debug,O=Android,C=US"
fi

settings="$HOME/.config/godot/editor_settings-${GODOT_VERSION%.*}.tres"
mkdir -p "$(dirname "$settings")"
if [[ ! -f "$settings" ]]; then
  printf '[gd_resource type="EditorSettings" format=3]\n\n[resource]\n' > "$settings"
fi
sed -i '\#^export/android/\(android_sdk_path\|java_sdk_path\|debug_keystore\|debug_keystore_user\|debug_keystore_pass\) =#d' "$settings"
cat >> "$settings" <<SETTINGS
export/android/android_sdk_path = "$ANDROID_HOME"
export/android/java_sdk_path = "$JAVA_HOME"
export/android/debug_keystore = "$keystore"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
SETTINGS

{
  echo "GODOT_ANDROID_KEYSTORE_DEBUG_PATH=$keystore"
  echo "GODOT_ANDROID_KEYSTORE_DEBUG_USER=androiddebugkey"
  echo "GODOT_ANDROID_KEYSTORE_DEBUG_PASSWORD=android"
} >> "${GITHUB_ENV:-/dev/null}"
