#!/usr/bin/env bash
# Authored fixture only, never an original RAFT APK or device delivery.
set -euo pipefail
umask 077
d="$GITHUB_WORKSPACE/proof-native-private"
pkg=com.alwansan.raft.proofcanary
emu=
stream=
trap 'if [ -n "$stream" ]; then kill "$stream" 2>/dev/null || true; fi; if [ -n "$emu" ]; then kill "$emu" 2>/dev/null || true; fi' EXIT
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/build-tools/35.0.0:$PATH"
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
image='system-images;android-35;google_apis;x86_64'
timeout 600s sdkmanager "$image" platform-tools emulator 'build-tools;35.0.0' > "$d/sdk.log" 2>&1
apksigner verify "$d/builds/Canary.apk" > "$d/signature.log" 2>&1
test "$(aapt dump badging "$d/builds/Canary.apk" 2>/dev/null | sed -n "s/^package: name='\([^']*\)'.*/\1/p" | head -n1)" = "$pkg"
export ANDROID_AVD_HOME="$d/avd"
mkdir "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-canary -k "$image" -p "$ANDROID_AVD_HOME/raft-canary.avd" --force > "$d/avd.log" 2>&1
emulator -avd raft-canary -partition-size 4096 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > "$d/guest.log" 2>&1 &
emu=$!
export ANDROID_SERIAL=emulator-5554
booted=0
for i in $(seq 1 100); do
  if [ "$(timeout 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1;break;fi
  kill -0 "$emu" 2>/dev/null || exit 2
  sleep 5
done
test "$booted" = 1
case "$(adb shell getprop ro.product.cpu.abilist | tr -d '\r')" in *arm64-v8a*) ;; *) exit 2;; esac
timeout 120s adb install "$d/builds/Canary.apk" > "$d/install.log" 2>&1
owner="/sdcard/Android/data/$pkg/files/raft-logs/startup"
adb shell "test ! -e '$owner'" > "$d/fresh.log" 2>&1
adb logcat -c
(ulimit -f 32768; exec timeout 180s adb logcat -v threadtime) > "$d/continuous.log" 2> "$d/continuous.err" &
stream=$!
sleep 2
timeout 30s adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 > "$d/launch.log" 2>&1
snapshot_pid() {
  local p
  p="$(timeout 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
  if [[ "$p" =~ ^[1-9][0-9]*$ ]]; then printf '%s' "$p"; fi
}
first=
for i in $(seq 1 20); do
  first="$(snapshot_pid)"
  if [ -n "$first" ]; then break; fi
  sleep 2
done
sleep 55
before="$(snapshot_pid)"
timeout 20s adb logcat -d -v threadtime > "$d/late.log" 2> "$d/late.err" || : > "$d/late.log"
: > "$d/startup.jsonl"
if timeout 10s adb shell ls -1 "$owner" > "$d/list.log" 2> "$d/list.err"; then
  name="$(tr -d '\r' < "$d/list.log")"
  if [[ "$name" =~ ^startup-[0-9]{8}T[0-9]{9}-[0-9a-f]{8}\.jsonl$ ]]; then
    timeout 15s adb exec-out cat "$owner/$name" 2> "$d/startup.err" | head -c 262145 > "$d/startup.jsonl" || : > "$d/startup.jsonl"
  fi
fi
after="$(snapshot_pid)"
kill "$stream" 2>/dev/null || true
wait "$stream" 2>/dev/null || true
stream=
args=()
if [ -n "$first" ] && [ "$first" = "$before" ] && [ "$before" = "$after" ]; then
  args+=(--pid-before "$before" --pid-after "$after")
fi
python3 -B -m clients.IN_GAME_PROOF.canary_receipt --stream "$d/continuous.log" --snapshot "$d/late.log" --startup "$d/startup.jsonl" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --out "$RUNNER_TEMP/canary-safe/runtime.json"
