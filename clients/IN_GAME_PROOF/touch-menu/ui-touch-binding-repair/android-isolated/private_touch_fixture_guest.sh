#!/usr/bin/env bash
# Authored APK only, disposable local CI guest. One admitted gesture per separate clean launch.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
base="$GITHUB_WORKSPACE/proof-native-private"
d="$base/touch-guest"
safe="$RUNNER_TEMP/touch-safe"
mkdir -m 700 "$d"
export ANDROID_AVD_HOME="$d/avd"
mkdir "$ANDROID_AVD_HOME"
export ANDROID_SERIAL=emulator-5554
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/build-tools/35.0.0:$PATH"
apk="$base/builds/TouchFixture.apk"
pkg=com.alwansan.raft.proofcanary
phase=setup
emu=
exec 3>&1
bounded(){
  local label="$1" limit="$2" rc=0
  shift 2
  phase="$label"
  printf 'RAFT_TOUCH_GUEST_BEGIN phase=%s\n' "$label" >&3
  timeout --kill-after=5s "$limit" "$@" || rc=$?
  printf 'RAFT_TOUCH_GUEST_END phase=%s exit=%s\n' "$label" "$rc" >&3
  return "$rc"
}
finish(){
  local rc=$?
  if [ -n "$emu" ]; then
    timeout --kill-after=5s 15s adb -s emulator-5554 emu kill >/dev/null 2>&1 || true
    kill "$emu" 2>/dev/null || true
    for i in $(seq 1 5); do kill -0 "$emu" 2>/dev/null || break;sleep 1;done
    if kill -0 "$emu" 2>/dev/null; then kill -KILL "$emu" 2>/dev/null || true;fi
  fi
  printf 'RAFT_TOUCH_GUEST_EXIT phase=%s exit=%s\n' "$phase" "$rc"
}
trap finish EXIT
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
image='system-images;android-30;google_apis;x86_64'
phase=sdk
sdk="$ANDROID_HOME"
log="$d"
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
echo "RAFT_TOUCH_GUEST_SDK_READY files_present=true clean_devices=true"
bounded signature 60s apksigner verify "$apk" > "$d/signature.log" 2>&1
phase=helper_build
h=clients/IN_GAME_PROOF/touch-menu/unity-source-contrast
m=clients/IN_GAME_PROOF/touch-menu/input-source-explicit
j="$ANDROID_HOME/platforms/android-30/android.jar"
mkdir "$d/helper-classes" "$d/helper-dex"
bounded helper_java 60s javac -source 8 -target 8 -classpath "$j" -d "$d/helper-classes" "$h/SourceInstrumentation.java" > "$d/helper-javac.log" 2>&1
bounded helper_dex 90s d8 --min-api 24 --lib "$j" --output "$d/helper-dex" $(find "$d/helper-classes" -type f -name '*.class') > "$d/helper-d8.log" 2>&1
bounded helper_manifest 30s aapt package -f -M "$m/AndroidManifest.xml" -I "$j" -F "$d/helper-unsigned.apk" > "$d/helper-aapt.log" 2>&1
(cd "$d/helper-dex"; aapt add "$d/helper-unsigned.apk" classes.dex > "$d/helper-add.log" 2>&1)
bounded helper_align 30s zipalign -f 4 "$d/helper-unsigned.apk" "$d/helper-aligned.apk"
bounded helper_key 30s keytool -genkeypair -keystore "$d/helper.jks" -storepass authored-fixture -keypass authored-fixture -alias fixture -dname 'CN=Authored Fixture' -keyalg RSA -keysize 2048 -validity 2 > "$d/helper-key.log" 2>&1
bounded helper_sign 60s apksigner sign --ks "$d/helper.jks" --ks-pass pass:authored-fixture --key-pass pass:authored-fixture --out "$d/helper.apk" "$d/helper-aligned.apk"
bounded helper_verify 30s apksigner verify "$d/helper.apk"
bounded helper_badging 30s aapt dump badging "$d/helper.apk" > "$d/helper-badging.log"
grep -q "^package: name='com.alwansan.raft.sourceinjector'" "$d/helper-badging.log"
echo 'RAFT_UNITY_SOURCE_HELPER_BUILD signed=true fixture_scope=true'
bounded badging 60s aapt dump badging "$apk" > "$d/badging.log" 2>&1
test "$(sed -n "s/^package: name='\([^']*\)'.*/\1/p" "$d/badging.log" | head -n1)" = "$pkg"
python3 - "$apk" "$safe/build.json" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
q=json.loads(Path(sys.argv[2]).read_text())
assert q['fixture_only'] and q['build_pass'] and not q['original_game']
with p.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==q['apk_sha256']
print('RAFT_TOUCH_GUEST_PACKAGE_REHASH exact=true fixture_only=true')
PY
bounded gpu 30s emulator -help-gpu > "$d/gpu.log" 2>&1
grep -iw lavapipe "$d/gpu.log" >/dev/null
printf 'no\n' | bounded avd 60s avdmanager create avd -n raft-touch -k "$image" -p "$ANDROID_AVD_HOME/raft-touch.avd" --force > "$d/avd.log" 2>&1
phase=boot
emulator -avd raft-touch -partition-size 4096 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > "$d/emulator.log" 2>&1 &
emu=$!
booted=0
for i in $(seq 1 100); do
  if [ "$(timeout --kill-after=3s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1;break;fi
  kill -0 "$emu" 2>/dev/null || exit 2
  sleep 5
done
test "$booted" = 1
test "$(bounded api 15s adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(bounded abi 15s adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
abis="$(bounded abis 15s adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
case "$abis" in *arm64-v8a*) ;; *) exit 2;; esac
test "$(bounded shell_uid 15s adb shell id -u | tr -d '\r')" = 2000
bounded install 120s adb install "$apk" > "$d/install.log" 2>&1
bounded package_dump 20s adb shell dumpsys package "$pkg" > "$d/package.log" 2>&1
python3 - "$d/package.log" "$safe/guest-platform.json" <<'PY'
import json,re,sys
from pathlib import Path
abis=re.findall(r"(?m)^\s*primaryCpuAbi=(arm64-v8a|x86_64)\s*$",Path(sys.argv[1]).read_text(errors='replace'))
assert abis and set(abis)=={'arm64-v8a'}
q=dict(api=30,guest_abi='x86_64',installed_primary_abi='arm64-v8a',requested_gpu='lavapipe',shell_uid=2000,package_rehash_exact=True,fixture_only=True,original_game=False)
Path(sys.argv[2]).write_text(json.dumps(q,sort_keys=True)+'\n')
print('RAFT_TOUCH_GUEST_PLATFORM '+json.dumps(q,sort_keys=True))
PY
bounded helper_install 120s adb install "$d/helper.apk" > "$d/helper-install.log" 2>&1
export PYTHONPATH="$GITHUB_WORKSPACE"
driver_rc=0
bounded driver 650s python3 -B clients/IN_GAME_PROOF/touch-menu/ui-touch-binding-repair/android-isolated/traffic_driver.py || driver_rc=$?
if [ "$driver_rc" != 0 ]; then
  bounded startup_diagnostics 50s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-resolver-fixture/guest_startup_receipt.py || true
  bounded startup_details 65s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-compiler-fixture/guest_launch_receipt.py observe || true
  phase=driver
  exit "$driver_rc"
fi
phase=complete
