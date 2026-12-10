#!/usr/bin/env bash
# Authored Component binding fixture only, known GLES3 translated ARM64 configuration.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
base="$GITHUB_WORKSPACE/proof-native-private"
gpu="${CANARY_GPU:?select exact tested GPU backend}"
test "$gpu" = swiftshader
api="${CANARY_ANDROID_API:?select exact guest Android API}"
test "$api" = 35
d="$base/guest-$api-$gpu"
mkdir "$d"
pkg=com.alwansan.raft.proofcanary
emu=
stream=
phase=setup
# Explicit safe phase markers (fd 3 bypasses private command log redirection).
exec 3>&1
bounded() {
  local label="$1" limit="$2" rc=0
  shift 2
  phase="$label"
  printf 'RAFT_COMPONENT_GUEST_BEGIN phase=%s\n' "$label" >&3
  timeout --kill-after=5s "$limit" "$@" || rc=$?
  printf 'RAFT_COMPONENT_GUEST_END phase=%s exit=%s\n' "$label" "$rc" >&3
  return "$rc"
}
stop_child() {
  local child="$1" i
  kill "$child" 2>/dev/null || true
  for i in $(seq 1 5); do
    if ! kill -0 "$child" 2>/dev/null; then wait "$child" 2>/dev/null || true; return 0; fi
    sleep 1
  done
  kill -KILL "$child" 2>/dev/null || true
  # Never wait indefinitely on a process stuck in uninterruptible I/O.
  if ! kill -0 "$child" 2>/dev/null; then wait "$child" 2>/dev/null || true; fi
}
cleanup() {
  local rc=$?
  if [ -n "$stream" ]; then stop_child "$stream"; fi
  if [ -n "$emu" ]; then timeout --kill-after=5s 10s adb -s emulator-5554 emu kill >/dev/null 2>&1 || true; stop_child "$emu"; fi
  printf 'RAFT_INDEPENDENT_CANARY_BACKEND_END gpu=%s api=%s phase=%s exit=%s\n' "$gpu" "$api" "$phase" "$rc"
}
trap cleanup EXIT
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/build-tools/35.0.0:$PATH"
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
image="system-images;android-$api;google_apis;x86_64"
bounded sdk_install 600s sdkmanager "$image" platform-tools emulator 'build-tools;35.0.0' > "$d/sdk.log" 2>&1
for arm in GLES; do
  apk="$base/builds/Canary-$arm.apk"
  bounded signature 60s apksigner verify "$apk" > "$d/signature-$arm.log" 2>&1
  test "$(bounded package_badging 30s aapt dump badging "$apk" 2>/dev/null | sed -n "s/^package: name='\([^']*\)'.*/\1/p" | head -n1)" = "$pkg"
done
phase=gpu_preflight
bounded gpu_help 30s emulator -help-gpu > "$d/gpu-help.log" 2>&1
grep -iw "$gpu" "$d/gpu-help.log" >/dev/null
phase=emulator_boot
export ANDROID_AVD_HOME="$d/avd"
mkdir "$ANDROID_AVD_HOME"
printf 'no\n' | bounded avd_create 60s avdmanager create avd -n raft-canary -k "$image" -p "$ANDROID_AVD_HOME/raft-canary.avd" --force > "$d/avd.log" 2>&1
phase=emulator_boot
emulator -avd raft-canary -partition-size 4096 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$gpu" -accel on > "$d/guest.log" 2>&1 &
emu=$!
export ANDROID_SERIAL=emulator-5554
booted=0
for i in $(seq 1 100); do
  if [ "$(timeout --kill-after=3s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1;break;fi
  kill -0 "$emu" 2>/dev/null || exit 2
  sleep 5
done
test "$booted" = 1
test "$(bounded api_identity 15s adb shell getprop ro.build.version.sdk | tr -d '\r')" = "$api"
test "$(bounded cpu_identity 15s adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
printf 'RAFT_INDEPENDENT_CANARY_BACKEND_BOOT gpu=%s api=%s\n' "$gpu" "$api"
abis="$(bounded abi_list 15s adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
arms=(GLES)
case "$abis" in
  *arm64-v8a*) arm64=1;;
  *) arm64=0;;
esac
printf 'RAFT_INDEPENDENT_CANARY_ABI_CAPABILITY gpu=%s api=%s x86_64=1 arm64_advertised=%s\n' "$gpu" "$api" "$arm64"
test "$arm64" = 1
owner="/sdcard/Android/data/$pkg/files/raft-logs/startup"
sentinel="/sdcard/Android/data/$pkg/files/canary-managed-ready.txt"
snapshot_pid() {
  local p
  p="$(timeout --kill-after=3s 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
  if [[ "$p" =~ ^[1-9][0-9]*$ ]]; then printf '%s' "$p"; fi
}
for arm in "${arms[@]}"; do
  phase="observe_$arm"
  a="$d/$arm"
  mkdir "$a"
  python3 - "$base/canary-apk-sha256.json" "$base/builds/Canary-$arm.apk" "$arm" <<'PY'
import hashlib,json,sys
from pathlib import Path
with open(sys.argv[2],"rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
assert json.loads(Path(sys.argv[1]).read_text())[sys.argv[3]]==actual
print("RAFT_INDEPENDENT_CANARY_PACKAGE_REHASH arm="+sys.argv[3]+" exact=true")
PY
  bounded install 120s adb install "$base/builds/Canary-$arm.apk" > "$a/install.log" 2>&1
  bounded fresh_check 20s adb shell "test ! -e '$owner' && test ! -e '$sentinel'" > "$a/fresh.log" 2>&1
  bounded package_dump 15s adb shell dumpsys package "$pkg" > "$a/package.log" 2> "$a/package.err" || : > "$a/package.log"
  bounded log_clear 20s adb logcat -c
  (ulimit -f 32768; exec timeout --kill-after=5s 240s adb logcat -v threadtime) > "$a/continuous.log" 2> "$a/continuous.err" &
  stream=$!
  sleep 2
  bounded transport_start 20s adb shell log -p i -t RaftProofTransport "RAFT_PROOF_TRANSPORT run=$WM01_LAYOUT_RUN_ID arm=$arm" > "$a/transport.log" 2>&1
  bounded launcher 30s adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 > "$a/launch.log" 2>&1
  phase=first_pid
  first=
  for i in $(seq 1 20); do
    first="$(snapshot_pid)"
    if [ -n "$first" ]; then break; fi
    sleep 2
  done
  phase=observe_runtime
  printf 'RAFT_COMPONENT_GUEST_OBSERVE seconds=100\n' >&3
  sleep 100
  before="$(snapshot_pid)"
  bounded late_log 20s adb logcat -d -v threadtime > "$a/late.log" 2> "$a/late.err" || : > "$a/late.log"
  bounded activity_dump 15s adb shell dumpsys activity activities > "$a/activity.log" 2> "$a/activity.err" || : > "$a/activity.log"
  bounded surfaces_dump 15s adb shell dumpsys SurfaceFlinger --list > "$a/surfaces.log" 2> "$a/surfaces.err" || : > "$a/surfaces.log"
  : > "$a/startup.jsonl"
  if bounded owner_list 10s adb shell ls -1 "$owner" > "$a/list.log" 2> "$a/list.err"; then
    name="$(tr -d '\r' < "$a/list.log")"
    if [[ "$name" =~ ^startup-[0-9]{8}T[0-9]{9}-[0-9a-f]{8}\.jsonl$ ]]; then
      bounded owner_file 15s adb exec-out cat "$owner/$name" 2> "$a/startup.err" | head -c 262145 > "$a/startup.jsonl" || : > "$a/startup.jsonl"
    fi
  fi
  bounded managed_file 15s adb exec-out cat "$sentinel" 2> "$a/managed.err" | head -c 1025 > "$a/managed.txt" || : > "$a/managed.txt"
  after="$(snapshot_pid)"
  bounded transport_end 20s adb shell log -p i -t RaftProofTransport "RAFT_PROOF_TRANSPORT_END run=$WM01_LAYOUT_RUN_ID arm=$arm" > "$a/transport-end.log" 2>&1
  sleep 2
  phase=stop_stream
  stop_child "$stream"
  stream=
  args=()
  if [ -n "$first" ] && [ "$first" = "$before" ] && [ "$before" = "$after" ]; then
    args+=(--pid-before "$before" --pid-after "$after")
  fi
  bounded runtime_receipt 45s python3 -B -m clients.IN_GAME_PROOF.canary_receipt --stream "$a/continuous.log" --snapshot "$a/late.log" --startup "$a/startup.jsonl" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --out "$RUNNER_TEMP/canary-safe/runtime-$api-$gpu-$arm.json"
  bounded platform_receipt 45s python3 -B -m clients.IN_GAME_PROOF.canary_platform_receipt --dir "$a" --run "$WM01_LAYOUT_RUN_ID" --arm "$arm" --gpu "$gpu" --api "$api" "${args[@]}" --out "$RUNNER_TEMP/canary-safe/platform-$api-$gpu-$arm.json"
  proof_rc=0
  bounded component_receipt 45s python3 -B -m clients.IN_GAME_PROOF.component_android_receipt --stream "$a/continuous.log" --snapshot "$a/late.log" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --out "$RUNNER_TEMP/canary-safe/component-$api-$gpu-$arm.json" || proof_rc=$?
  bounded uninstall 60s adb uninstall "$pkg" > "$a/uninstall.log" 2>&1
  test -z "$(snapshot_pid)"
  test "$proof_rc" = 0
done
phase=complete
