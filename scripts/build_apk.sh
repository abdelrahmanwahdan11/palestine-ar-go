#!/usr/bin/env bash
set -euo pipefail

# Headless Unity 6 build + APK quality gate for Palestine AR Go (فلسطين جو).
# Requires an installed and licensed Unity 6 (6000.0.x) Editor with Android Build Support.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_DIR="${REPO_ROOT}/UnityProject"
LOG_FILE="${REPO_ROOT}/unity_build.log"
APK_PATH="${REPO_ROOT}/releases/PalestineARGo.apk"

UNITY_BIN="${UNITY_BIN:-$(command -v unity-editor || command -v Unity || true)}"
if [[ -z "${UNITY_BIN}" ]]; then
  for candidate in \
    "$HOME/Unity/Hub/Editor/6000.0."*/Editor/Unity \
    /opt/Unity/Editor/Unity \
    "/Applications/Unity/Hub/Editor/6000.0."*/Unity.app/Contents/MacOS/Unity; do
    if [[ -x "${candidate}" ]]; then
      UNITY_BIN="${candidate}"
      break
    fi
  done
fi

if [[ -z "${UNITY_BIN}" ]]; then
  echo "[ERROR] Unity 6 (6000.0.x) Editor not found. Set UNITY_BIN=/path/to/Unity and ensure Android Build Support + license are installed."
  exit 1
fi

echo "=== [1/3] Compiling & checking C# scripts ==="
"${UNITY_BIN}" -batchmode -nographics -quit \
  -projectPath "${PROJECT_DIR}" \
  -executeMethod PalestineARGo.Editor.AutomatedAndroidBuilder.VerifyCompileOnly \
  -logFile "${LOG_FILE}"

if grep -E "error CS[0-9]+" "${LOG_FILE}"; then
  echo "[ERROR] C# compilation errors detected in ${LOG_FILE}"
  exit 1
fi
echo "[OK] Zero C# compilation errors."

echo "=== [2/3] Building Android APK (IL2CPP ARM64 + ARCore) ==="
mkdir -p "${REPO_ROOT}/releases"
"${UNITY_BIN}" -batchmode -nographics -quit \
  -projectPath "${PROJECT_DIR}" \
  -buildTarget Android \
  -executeMethod PalestineARGo.Editor.AutomatedAndroidBuilder.BuildApk \
  -logFile "${LOG_FILE}"

echo "=== [3/3] Verifying releases/PalestineARGo.apk ==="
if [[ ! -f "${APK_PATH}" ]]; then
  echo "[ERROR] Expected APK not found at ${APK_PATH}"
  tail -n 60 "${LOG_FILE}"
  exit 1
fi

SIZE_BYTES=$(stat -c%s "${APK_PATH}" 2>/dev/null || stat -f%z "${APK_PATH}")
SIZE_MB=$((SIZE_BYTES / 1024 / 1024))
echo "[INFO] APK size: ${SIZE_MB} MB (${SIZE_BYTES} bytes)"

if (( SIZE_MB < 18 || SIZE_MB > 95 )); then
  echo "[WARNING] APK size ${SIZE_MB} MB is outside the recommended 18MB–95MB range (GitHub limit is 100MB)."
fi

unzip -l "${APK_PATH}" | grep -E "libil2cpp\.so|libarcore_sdk_c\.so|AndroidManifest\.xml" || true

for required in "lib/arm64-v8a/libil2cpp.so" "lib/arm64-v8a/libarcore_sdk_c.so" "AndroidManifest.xml"; do
  if ! unzip -l "${APK_PATH}" | grep -q "${required}"; then
    echo "[ERROR] Missing required APK entry: ${required}"
    exit 1
  fi
done

echo "[OK] PalestineARGo.apk passed all checks!"
