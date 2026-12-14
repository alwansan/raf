#!/usr/bin/env bash
# Prepare shared, authored guest prerequisites independently of either trial.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
base="$1"
test -d "$base" && test ! -e "$base/source-helper"
sdk="${ANDROID_HOME:?}"
export PATH="$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$sdk/build-tools/35.0.0:$PATH"
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
src="$GITHUB_WORKSPACE/clients/IN_GAME_PROOF/touch-menu/original-source-contrast"
manifest="$GITHUB_WORKSPACE/clients/IN_GAME_PROOF/touch-menu/input-source-explicit/AndroidManifest.xml"
log="$base/guest-host-private"
mkdir -m 700 "$log"
image='system-images;android-30;google_apis;x86_64'
ready() {
    test -x "$sdk/platform-tools/adb" && test -x "$sdk/emulator/emulator" &&
    test -x "$sdk/build-tools/35.0.0/apksigner" && test -x "$sdk/build-tools/35.0.0/d8" &&
    test -x "$sdk/build-tools/35.0.0/aapt" && test -x "$sdk/build-tools/35.0.0/zipalign" &&
    test -s "$sdk/platforms/android-30/android.jar" &&
    test -s "$sdk/system-images/android-30/google_apis/x86_64/system.img" &&
    test -s "$sdk/system-images/android-30/google_apis/x86_64/package.xml"
}
ok=0
for attempt in 1 2 3; do
    rc=0
    timeout --kill-after=10s 600s sdkmanager "$image" platform-tools emulator 'platforms;android-30' 'build-tools;35.0.0' > "$log/sdk-$attempt.log" 2>&1 || rc=$?
    network=false; disk=false; license=false
    grep -aiE 'timed out|connection reset|unknownhost|failed to download|HTTP[^[:alnum:]]+(429|5[0-9][0-9])' "$log/sdk-$attempt.log" >/dev/null && network=true
    grep -aiE 'no space left|disk full|not enough space' "$log/sdk-$attempt.log" >/dev/null && disk=true
    grep -aiE 'license.*(not accepted|not been accepted|not agreed)' "$log/sdk-$attempt.log" >/dev/null && license=true
    present=false; if ready; then present=true; fi
    echo "RAFT_GUEST_SDK attempt=$attempt exit=$rc files_present=$present network_signal=$network disk_signal=$disk license_signal=$license"
    if [[ "$rc" = 0 && "$present" = true ]]; then ok=1; break; fi
    if [[ "$disk" = true || "$license" = true ]]; then break; fi
    if [[ "$attempt" != 3 ]]; then sleep 10; fi
done
test "$ok" = 1
# Fail closed if adb cannot enumerate devices or if any device is attached.
timeout 30s adb start-server > "$log/adb-start.log" 2>&1
timeout 30s adb devices > "$log/adb-devices.log" 2>&1
python3 - "$log/adb-devices.log" <<'PY'
import sys
from pathlib import Path
lines = [x.strip() for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()]
assert lines == ["List of devices attached"]
PY
timeout 30s emulator -help-gpu > "$log/gpu.log" 2>&1
grep -iw lavapipe "$log/gpu.log" >/dev/null
h="$base/source-helper"
mkdir -m 700 "$h" "$h/classes" "$h/dex"
j="$sdk/platforms/android-30/android.jar"
bounded() {
    local label="$1" limit="$2" rc=0
    shift 2
    timeout --kill-after=5s "$limit" "$@" > "$log/$label.log" 2>&1 || rc=$?
    echo "RAFT_GUEST_HELPER phase=$label exit=$rc"
    return "$rc"
}
bounded java 60s javac -source 8 -target 8 -classpath "$j" -d "$h/classes" "$src/SourceInstrumentation.java"
bounded dex 90s d8 --min-api 24 --lib "$j" --output "$h/dex" $(find "$h/classes" -type f -name '*.class')
bounded manifest 30s aapt package -f -M "$manifest" -I "$j" -F "$h/unsigned.apk"
(cd "$h/dex"; bounded add 30s aapt add "$h/unsigned.apk" classes.dex)
bounded align 30s zipalign -f 4 "$h/unsigned.apk" "$h/aligned.apk"
bounded key 30s keytool -genkeypair -keystore "$h/helper.jks" -storepass authored-fixture -keypass authored-fixture -alias fixture -dname 'CN=Authored Fixture' -keyalg RSA -keysize 2048 -validity 2
bounded sign 60s apksigner sign --ks "$h/helper.jks" --ks-pass pass:authored-fixture --key-pass pass:authored-fixture --out "$h/helper.apk" "$h/aligned.apk"
bounded verify 30s apksigner verify "$h/helper.apk"
sha256sum "$h/helper.apk" > "$h/hash-private"
sha256sum -c --status "$h/hash-private"
bounded badging 30s aapt dump badging "$h/helper.apk"
grep -q "^package: name='com.alwansan.raft.sourceinjector'" "$log/badging.log"
echo 'RAFT_GUEST_HOST_READY sdk=true adb=true clean_devices=true gpu_lavapipe=true helper_signed=true helper_scope=true'
