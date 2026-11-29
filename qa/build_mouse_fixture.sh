#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
tmp="$1"
root="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}"
jar="$root/platforms/android-35/android.jar"
bt="$root/build-tools/35.0.0"
mkdir -p "$tmp/classes" "$tmp/dex"
javac --release 8 -cp "$jar" -d "$tmp/classes" qa/MouseProbe.java
jar cf "$tmp/classes.jar" -C "$tmp/classes" .
"$bt/d8" --min-api 29 --lib "$jar" --output "$tmp/dex" "$tmp/classes.jar"
"$bt/aapt2" link -o "$tmp/unsigned.apk" -I "$jar" --manifest qa/MouseManifest.xml
(cd "$tmp/dex"; zip -q "$tmp/unsigned.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/unsigned.apk" "$tmp/aligned.apk"
keytool -genkeypair -keystore "$tmp/fixture.jks" -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=Ephemeral QA Mouse Fixture' >/dev/null 2>&1
"$bt/apksigner" sign --ks "$tmp/fixture.jks" --ks-pass pass:android --out "$tmp/fixture.apk" "$tmp/aligned.apk"
"$bt/apksigner" verify "$tmp/fixture.apk"
