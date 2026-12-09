#!/usr/bin/env bash
# Authored fixture only. Matched Vulkan/GLES3 packages, same translated guest.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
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
for arm in GLES VKX64 VK; do
  apk="$d/builds/Canary-$arm.apk"
  apksigner verify "$apk" > "$d/signature-$arm.log" 2>&1
  test "$(aapt dump badging "$apk" 2>/dev/null | sed -n "s/^package: name='\([^']*\)'.*/\1/p" | head -n1)" = "$pkg"
done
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
owner="/sdcard/Android/data/$pkg/files/raft-logs/startup"
sentinel="/sdcard/Android/data/$pkg/files/canary-managed-ready.txt"
snapshot_pid() {
  local p
  p="$(timeout 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
  if [[ "$p" =~ ^[1-9][0-9]*$ ]]; then printf '%s' "$p"; fi
}
for arm in GLES VKX64 VK; do
  a="$d/$arm"
  mkdir "$a"
  timeout 120s adb install "$d/builds/Canary-$arm.apk" > "$a/install.log" 2>&1
  adb shell "test ! -e '$owner' && test ! -e '$sentinel'" > "$a/fresh.log" 2>&1
  timeout 15s adb shell dumpsys package "$pkg" > "$a/package.log" 2> "$a/package.err" || : > "$a/package.log"
  adb logcat -c
  (ulimit -f 32768; exec timeout 240s adb logcat -v threadtime) > "$a/continuous.log" 2> "$a/continuous.err" &
  stream=$!
  sleep 2
  adb shell log -p i -t RaftProofTransport "RAFT_PROOF_TRANSPORT run=$WM01_LAYOUT_RUN_ID arm=$arm" > "$a/transport.log" 2>&1
  timeout 30s adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 > "$a/launch.log" 2>&1
  first=
  for i in $(seq 1 20); do
    first="$(snapshot_pid)"
    if [ -n "$first" ]; then break; fi
    sleep 2
  done
  sleep 100
  before="$(snapshot_pid)"
  timeout 20s adb logcat -d -v threadtime > "$a/late.log" 2> "$a/late.err" || : > "$a/late.log"
  timeout 15s adb shell dumpsys activity activities > "$a/activity.log" 2> "$a/activity.err" || : > "$a/activity.log"
  timeout 15s adb shell dumpsys SurfaceFlinger --list > "$a/surfaces.log" 2> "$a/surfaces.err" || : > "$a/surfaces.log"
  : > "$a/startup.jsonl"
  if timeout 10s adb shell ls -1 "$owner" > "$a/list.log" 2> "$a/list.err"; then
    name="$(tr -d '\r' < "$a/list.log")"
    if [[ "$name" =~ ^startup-[0-9]{8}T[0-9]{9}-[0-9a-f]{8}\.jsonl$ ]]; then
      timeout 15s adb exec-out cat "$owner/$name" 2> "$a/startup.err" | head -c 262145 > "$a/startup.jsonl" || : > "$a/startup.jsonl"
    fi
  fi
  timeout 15s adb exec-out cat "$sentinel" 2> "$a/managed.err" | head -c 1025 > "$a/managed.txt" || : > "$a/managed.txt"
  after="$(snapshot_pid)"
  adb shell log -p i -t RaftProofTransport "RAFT_PROOF_TRANSPORT_END run=$WM01_LAYOUT_RUN_ID arm=$arm" > "$a/transport-end.log" 2>&1
  sleep 2
  kill "$stream" 2>/dev/null || true
  wait "$stream" 2>/dev/null || true
  stream=
  args=()
  if [ -n "$first" ] && [ "$first" = "$before" ] && [ "$before" = "$after" ]; then
    args+=(--pid-before "$before" --pid-after "$after")
  fi
  python3 -B -m clients.IN_GAME_PROOF.canary_receipt --stream "$a/continuous.log" --snapshot "$a/late.log" --startup "$a/startup.jsonl" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --out "$RUNNER_TEMP/canary-safe/runtime-$arm.json"
  python3 -B -m clients.IN_GAME_PROOF.canary_platform_receipt --dir "$a" --run "$WM01_LAYOUT_RUN_ID" --arm "$arm" "${args[@]}" --out "$RUNNER_TEMP/canary-safe/platform-$arm.json"
  timeout 60s adb uninstall "$pkg" > "$a/uninstall.log" 2>&1
  test -z "$(snapshot_pid)"
done
