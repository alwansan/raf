#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/feature/android-native-port ]]
[[ $# == 1 && "$1" == "$RUNNER_TEMP/gt-p03-android-private" ]]
private="$1"
[[ -d "$private" && -s "$private/queue.tsv" ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -m 700 "$private/emulator-evidence"
evidence="$private/emulator-evidence"
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "BCA_JOB_EXIT phase=$phase rc=$rc"
  if [[ -n "${ANDROID_SERIAL:-}" && -n "${remote:-}" ]]; then timeout 15 adb shell rm -rf "$remote" >/dev/null 2>&1 || true; fi
  if [[ -n "${emu_pid:-}" ]]; then kill "$emu_pid" 2>/dev/null || true; wait "$emu_pid" 2>/dev/null || true; fi
  if [[ -n "${avd_root:-}" ]]; then rm -rf "$avd_root"; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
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
  ldd "$qemu" > "$evidence"/qemu-dependencies-before.txt
  if grep -Fq 'libpulse.so.0 => not found' "$evidence"/qemu-dependencies-before.txt; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libpulse0
  fi
  ldd "$qemu" > "$evidence"/qemu-dependencies-after.txt
  # Raw QEMU ldd does not inherit the emulator launcher's bundled library paths.
  # Retain diagnostics, but use the supported launcher as the execution gate.
  if grep -F '=> not found' "$evidence"/qemu-dependencies-after.txt; then
    echo 'Raw QEMU loader diagnostic only; checking official emulator launcher'
  fi
fi
phase=emulator-launcher
emulator -version 2>&1 | tee "$evidence"/emulator-version.txt
phase=gpu-mode
emulator -help-gpu > "$evidence"/emulator-gpu-help.txt 2>&1
grep -iw lavapipe "$evidence"/emulator-gpu-help.txt
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check 2>&1 | tee "$evidence"/kvm-check.txt
phase=avd-creation
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-qa -k "$image" -p "$ANDROID_AVD_HOME/raft-qa.avd" --force 2>&1 | tee "$evidence"/avd-create.txt
ls -la "$ANDROID_AVD_HOME" | tee "$evidence"/avd-directory.txt
test -s "$ANDROID_AVD_HOME/raft-qa.ini"
test -s "$ANDROID_AVD_HOME/raft-qa.avd/config.ini"
emulator -list-avds | tee "$evidence"/avd-list.txt
grep -Fx raft-qa "$evidence"/avd-list.txt
phase=boot
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > "$evidence"/emulator.log 2>&1 &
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
echo 'Android reported sys.boot_completed=1'
guest=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')
[[ "$guest" == "$abi" ]]
{ uname -m; adb shell getprop ro.build.fingerprint; adb shell getprop ro.build.version.sdk; adb shell getprop ro.product.cpu.abilist; adb shell wm size; adb shell pm list features | grep -i vulkan || true; } > "$evidence"/device.txt
timeout 15 adb shell cmd gpu vkjson > "$evidence"/vulkan-reported.json 2>&1 || true


phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" tools/gt_p03_android_array/probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_array_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" tools/gt_p03_android_array/probe.c -lvulkan -o "$tmp/probe"
readelf -h "$tmp/probe" | grep -F 'Advanced Micro Devices X86-64'
phase=guest
remote=/data/local/tmp/gt-p03-private-${GITHUB_RUN_ID}
adb shell "test ! -e '$remote' && mkdir -m 700 '$remote'"
adb push "$tmp/probe" "$remote/probe" >/dev/null
adb shell chmod 700 "$remote/probe"
expected=$(sha256sum "$tmp/probe" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote/probe" | tr -d '\r' | cut -d ' ' -f1)
[[ "$expected" == "$actual" ]]
[[ $(adb shell getprop ro.build.version.sdk | tr -d '\r') == 35 ]]
count=0
while IFS=$'\t' read -r ordinal depth format size digest; do
  [[ "$ordinal" == "$(printf '%02d' "$count")" && "$depth" =~ ^[1-9][0-9]?$ && "$format" =~ ^10[01]$ && "$size" =~ ^[1-9][0-9]*$ && "$digest" =~ ^[a-f0-9]{64}$ ]]
  stem="$private/array-$ordinal"
  [[ $(stat -c %s "$stem.bc3") == "$size" && $(sha256sum "$stem.bc3" | cut -d ' ' -f1) == "$digest" ]]
  adb push "$stem.bc3" "$remote/input.bc3" >/dev/null 2>&1
  [[ $(adb shell sha256sum "$remote/input.bc3" | tr -d '\r' | cut -d ' ' -f1) == "$digest" ]]
  timeout -k 5s 240s adb shell "$remote/probe" "$remote/input.bc3" "$depth" "$format" "$remote/raw" "$remote/first" "$remote/second" > "$stem.log" 2>&1
  tr -d '\r' < "$stem.log" > "$stem.log.clean"; mv "$stem.log.clean" "$stem.log"
  grep -Fx GT_P03_VK_ARRAY_PASS "$stem.log" >/dev/null
  for name in raw first second; do adb pull "$remote/$name" "$stem.$name" >/dev/null 2>&1; done
  adb shell rm -f "$remote/input.bc3" "$remote/raw" "$remote/first" "$remote/second"
  count=$((count+1))
done < "$private/queue.tsv"
[[ "$count" == 9 ]]
adb shell rm -rf "$remote"
adb shell "test ! -e '$remote'"
python3 - "$private" <<'PY'
import json,sys
from pathlib import Path
(Path(sys.argv[1])/"transport-safe.json").write_text(json.dumps(dict(api=35,abi="x86_64",requested_backend="lavapipe",booted=True,executable_hash_match=True,source_guest_hash_matches=9,guest_cleanup=True,array_executions=9)))
PY
phase=passed
echo GT_P03_ANDROID_PRIVATE_TRANSPORT_PASS
