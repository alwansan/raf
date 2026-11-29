#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_REPOSITORY:-}" == alwansan/raf && "${GITHUB_REF:-}" == refs/heads/qa/android-emulator ]]
phase=setup
cleanup() {
  local rc=$?
  echo "GUEST_PROBE_END phase=$phase exit=$rc"
  if [[ -n "${emu_pid:-}" ]]; then
    # Snapshot host emulator liveness before cleanup, never dump game data.
    if kill -0 "$emu_pid" 2>/dev/null; then
      state=$(ps -p "$emu_pid" -o stat= 2>/dev/null | tr -d '[:space:]' || true)
      echo "GUEST_HOST_EMULATOR_AT_EXIT alive=true process_state=$state"
    else
      echo "GUEST_HOST_EMULATOR_AT_EXIT alive=false"
    fi
    if [[ -r "${RUNNER_TEMP:-/tmp}/obb-emulator.log" ]]; then
      python3 - "$RUNNER_TEMP/obb-emulator.log" <<'PYHEALTH' || true
import json, re, sys
from pathlib import Path
p=Path(sys.argv[1])
with p.open("rb") as f:
    f.seek(max(0,p.stat().st_size-512*1024))
    tail=f.read().decode("utf-8","replace")
patterns={"fatal":r"\bfatal\b","segfault":r"segmentation fault|SIGSEGV",
          "oom":r"out of memory|oom.kill","killed":r"\bkilled\b",
          "shutdown":r"shutting down|shutdown requested",
          "graphics":r"Vulkan.*(?:error|fail)|EGL.*(?:error|fail)",
          "adb_offline":r"device offline"}
print("GUEST_HOST_EMULATOR_LOG_MARKERS "+json.dumps({k:len(re.findall(v,tail,re.I)) for k,v in patterns.items()},sort_keys=True))
PYHEALTH
    fi
    timeout -k 2s 8s adb get-state 2>/dev/null | grep -Ex 'device|offline|unauthorized' || true
  fi
  if [[ -n "${emu_pid:-}" ]]; then
    kill "$emu_pid" 2>/dev/null || true
    wait "$emu_pid" 2>/dev/null || true
  fi
  if [[ -n "${avd_root:-}" ]]; then rm -rf -- "$avd_root"; fi
}
trap cleanup EXIT
abi=x86_64
case "${abi}:$(uname -m)" in x86_64:x86_64|arm64-v8a:aarch64) ;; *) echo "Host ABI mismatch"; exit 2;; esac
phase=sdk-discovery
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
if [[ ! -d "$root" ]]; then
  echo "Android SDK unavailable for $(uname -m) at $root"
  ls -l /dev/kvm || true
  exit 2
fi
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
phase=sdk
image="system-images;android-35;google_apis;$abi"
sdkmanager "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
phase=host-dependencies
if [[ "$abi" == x86_64 ]]; then
  qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64"
  test -x "$qemu"
  ldd "$qemu" > "$RUNNER_TEMP/obb-qemu-before.txt"
  if grep -Fq 'libpulse.so.0 => not found' "$RUNNER_TEMP/obb-qemu-before.txt"; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libpulse0
  fi
  ldd "$qemu" > "$RUNNER_TEMP/obb-qemu-after.txt"
  # Raw QEMU ldd does not inherit the emulator launcher's bundled library paths.
  # Retain diagnostics, but use the supported launcher as the execution gate.
  if grep -F '=> not found' "$RUNNER_TEMP/obb-qemu-after.txt"; then
    echo 'Raw QEMU loader diagnostic only; checking official emulator launcher'
  fi
fi
phase=emulator-launcher
emulator -version 2>&1
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check 2>&1
phase=avd-creation
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-qa -k "$image" -p "$ANDROID_AVD_HOME/raft-qa.avd" --force 2>&1
ls -la "$ANDROID_AVD_HOME"
test -s "$ANDROID_AVD_HOME/raft-qa.ini"
test -s "$ANDROID_AVD_HOME/raft-qa.avd/config.ini"
emulator -list-avds
emulator -list-avds | grep -Fx raft-qa
phase=boot
emulator -avd raft-qa -partition-size 8192 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > "$RUNNER_TEMP/obb-emulator.log" 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS + 420))
booted=0
while (( SECONDS < deadline )); do
  if ! kill -0 "$emu_pid" 2>/dev/null; then
    echo 'Emulator process exited before Android booted'
    exit 2
  fi
  if [[ $(timeout -k 2s 8s adb get-state 2>/dev/null || true) == device ]]; then
    if [[ $(timeout -k 2s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true) == 1 ]]; then
      booted=1
      break
    fi
  fi
  sleep 2
done
if (( booted != 1 )); then
  echo 'Android boot deadline exceeded'
  exit 2
fi
echo "Android reported sys.boot_completed=1"
phase=guest-admission
if [[ "${QA_STARTUP_OBSERVATION:-false}" == true ]]; then
  python3 qa/old_release_startup.py
else
  python3 qa/old_obb_guest.py
fi
phase=passed
