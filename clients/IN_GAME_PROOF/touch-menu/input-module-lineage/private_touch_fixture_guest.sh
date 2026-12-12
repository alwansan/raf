#!/usr/bin/env bash
# Authored APK only, disposable local CI guest. Exactly one admitted ordinary tap.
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
bounded sdk 600s sdkmanager "$image" platform-tools emulator 'build-tools;35.0.0' > "$d/sdk.log" 2>&1
bounded signature 60s apksigner verify "$apk" > "$d/signature.log" 2>&1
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
bounded clear 20s adb logcat -c
launch_rc=0
bounded launch 70s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-compiler-fixture/guest_launch_receipt.py launch || launch_rc=$?
if [ "$launch_rc" != 0 ]; then
  bounded startup_diagnostics 50s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-resolver-fixture/guest_startup_receipt.py || true
  bounded startup_details 65s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-compiler-fixture/guest_launch_receipt.py observe || true
  phase=launch
  exit "$launch_rc"
fi
phase=touch_fixture
export PYTHONPATH="$GITHUB_WORKSPACE"
driver_rc=0
bounded driver 270s python3 -B clients/IN_GAME_PROOF/touch-menu/input-module-lineage/private_touch_fixture_driver.py || driver_rc=$?
if [ "$driver_rc" != 0 ]; then
  # Observe failure before the unchanged cleanup trap shuts down the guest.
  # Preserve original driver result even if diagnostics are unavailable.
  bounded startup_diagnostics 50s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-resolver-fixture/guest_startup_receipt.py || true
  bounded startup_details 65s python3 -B clients/IN_GAME_PROOF/touch-menu/receiver-compiler-fixture/guest_launch_receipt.py observe || true
  phase=driver
  exit "$driver_rc"
fi
phase=complete
