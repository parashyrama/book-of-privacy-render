#!/usr/bin/env bash
# Build a debug-signed installable APK with the Android SDK command-line tools.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
APP="$ROOT/app/src/main"
OUT="$ROOT/build"
ANDROID_HOME="${ANDROID_HOME:-$HOME/android-sdk}"
ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-$ANDROID_HOME}"
if [[ -z "${BUILD_TOOLS:-}" ]]; then
  if [[ -x "$ANDROID_HOME/build-tools/35.0.0/d8" ]]; then
    BUILD_TOOLS="$ANDROID_HOME/build-tools/35.0.0"
  else
    BUILD_TOOLS="$ANDROID_HOME/build-tools/34.0.0"
  fi
fi
PLATFORM="${PLATFORM:-$ANDROID_HOME/platforms/android-34}"
ANDROID_JAR="$PLATFORM/android.jar"

if [[ ! -x "$BUILD_TOOLS/aapt2" || ! -f "$ANDROID_JAR" ]]; then
  echo "Android SDK not found. Set ANDROID_HOME to a SDK with platforms;android-34 and build-tools;34.0.0." >&2
  exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT/compiled" "$OUT/gen" "$OUT/classes" "$OUT/dex"

"$BUILD_TOOLS/aapt2" compile --dir "$APP/res" -o "$OUT/compiled"

"$BUILD_TOOLS/aapt2" link \
  -o "$OUT/app-unsigned.apk" \
  --manifest "$APP/AndroidManifest.xml" \
  -I "$ANDROID_JAR" \
  --java "$OUT/gen" \
  --min-sdk-version 26 \
  --target-sdk-version 34 \
  --version-code 1 \
  --version-name 1.0 \
  --auto-add-overlay \
  "$OUT/compiled"/*.flat

find "$APP/java" "$OUT/gen" -name '*.java' > "$OUT/sources.txt"
javac --release 8 \
  -encoding UTF-8 \
  -classpath "$ANDROID_JAR" \
  -d "$OUT/classes" \
  @"$OUT/sources.txt"

jar cf "$OUT/classes.jar" -C "$OUT/classes" .
"$BUILD_TOOLS/d8" \
  --min-api 26 \
  --lib "$ANDROID_JAR" \
  --output "$OUT/dex" \
  "$OUT/classes.jar"

cp "$OUT/app-unsigned.apk" "$OUT/app-with-dex.apk"
(
  cd "$OUT/dex"
  zip -q -u "$OUT/app-with-dex.apk" classes.dex
)

"$BUILD_TOOLS/zipalign" -f 4 "$OUT/app-with-dex.apk" "$OUT/app-aligned.apk"

KEYSTORE="$ROOT/debug.keystore"
if [[ ! -f "$KEYSTORE" ]]; then
  keytool -genkeypair -v \
    -keystore "$KEYSTORE" \
    -storepass android \
    -alias androiddebugkey \
    -keypass android \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -dname "CN=Book of Privacy Monitor,O=Book of Privacy,C=US"
fi

"$BUILD_TOOLS/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-pass pass:android \
  --key-pass pass:android \
  --ks-key-alias androiddebugkey \
  --v1-signing-enabled true \
  --v2-signing-enabled true \
  --out "$OUT/book-of-privacy-monitor.apk" \
  "$OUT/app-aligned.apk"

"$BUILD_TOOLS/apksigner" verify --verbose --min-sdk-version 21 "$OUT/book-of-privacy-monitor.apk"
echo "Built $OUT/book-of-privacy-monitor.apk"
