#!/usr/bin/env bash
set -euo pipefail

# Headless Godot 4.5.2 Android APK exporter + integrity verifier for Palestine AR Go.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_DIR="${REPO_ROOT}/GodotProject"
APK_PATH="${REPO_ROOT}/releases/PalestineARGo.apk"
GODOT_BIN="${GODOT_BIN:-$(command -v godot || echo "$HOME/.local/godot/godot")}"

if [[ ! -x "${GODOT_BIN}" ]]; then
  echo "[ERROR] Godot 4.5.2 binary not found. Set GODOT_BIN=/path/to/godot."
  exit 1
fi

mkdir -p "${REPO_ROOT}/releases"

echo "=== [1/3] Importing assets in Godot 4.5.2 ==="
"${GODOT_BIN}" --headless --path "${PROJECT_DIR}" --import --quit

echo "=== [2/3] Exporting Android APK (ARM64, Debug Signed) ==="
"${GODOT_BIN}" --headless --path "${PROJECT_DIR}" --export-debug "Android" "${APK_PATH}"

echo "=== [3/3] Verifying releases/PalestineARGo.apk ==="
test -f "${APK_PATH}"
SIZE_BYTES=$(stat -c%s "${APK_PATH}")
SIZE_MB=$(awk "BEGIN {printf \"%.2f\", ${SIZE_BYTES}/1048576}")
echo "[OK] APK path: ${APK_PATH}"
echo "[OK] APK size: ${SIZE_MB} MB (${SIZE_BYTES} bytes)"

unzip -l "${APK_PATH}" | grep -E "libgodot_android\.so|AndroidManifest\.xml"
if [[ -x "${ANDROID_HOME:-/opt/android-sdk}/build-tools/35.0.0/apksigner" ]]; then
  "${ANDROID_HOME:-/opt/android-sdk}/build-tools/35.0.0/apksigner" verify --print-certs "${APK_PATH}" | head -n 6
fi
