#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
: "${sdk:?Set ANDROID_HOME to the Android SDK directory}"
export PATH="$sdk/build-tools/${BUILD_TOOLS:-36.0.0}:$PATH"
jar="$sdk/platforms/${ANDROID_PLATFORM:-android-37.0}/android.jar"
test -f "$jar" || { echo "Missing $jar" >&2; exit 1; }
mkdir -p build
tmp=$(mktemp -d "$PWD/build/apk.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{assets,classes}
cp app/Mode.sh "$tmp/assets/mode.sh"
aapt2 compile --dir app/res -o "$tmp/res.zip"
aapt2 link -I "$jar" -A "$tmp/assets" -o "$tmp/base.apk" --manifest app/AndroidManifest.xml "$tmp/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -classpath "$jar" -d "$tmp/classes" app/Main.java
d8 --min-api 26 --lib "$jar" --output "$tmp" "$tmp"/classes/local/xperia/reswitch/*.class
(cd "$tmp" && zip -q base.apk classes.dex)
zipalign -f 4 "$tmp/base.apk" "$tmp/aligned.apk"
if [[ -n "${SIGNING_KEY:-}" ]]; then
  apksigner sign --ks "$SIGNING_KEY" --out "$tmp/switch.apk" "$tmp/aligned.apk"
else
  key="$PWD/build/development.jks"
  if [[ ! -f "$key" ]]; then
    (umask 077; keytool -genkeypair -keystore "$key" -alias local -storepass android -keypass android -dname CN=Development -keyalg RSA -validity 3650)
  fi
  apksigner sign --ks "$key" --ks-pass pass:android --out "$tmp/switch.apk" "$tmp/aligned.apk"
fi
apksigner verify --print-certs "$tmp/switch.apk"
mv "$tmp/switch.apk" build/switch.apk
