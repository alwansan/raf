#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
mode=${1:?backend required}
[[ "$mode" == lavapipe || "$mode" == swiftshader ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "FW_JOB_EXIT phase=$phase rc=$rc"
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
bash qa/sdkmanager_retry.sh evidence/sdk-base "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
phase=host-dependencies
if [[ "$abi" == x86_64 ]]; then
  qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64"
  test -x "$qemu"
  ldd "$qemu" > evidence/qemu-dependencies-before.txt
  if grep -Fq 'libpulse.so.0 => not found' evidence/qemu-dependencies-before.txt; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libpulse0
  fi
  ldd "$qemu" > evidence/qemu-dependencies-after.txt
  # Raw QEMU ldd does not inherit the emulator launcher's bundled library paths.
  # Retain diagnostics, but use the supported launcher as the execution gate.
  if grep -F '=> not found' evidence/qemu-dependencies-after.txt; then
    echo 'Raw QEMU loader diagnostic only; checking official emulator launcher'
  fi
fi
phase=emulator-launcher
emulator -version 2>&1 | tee evidence/emulator-version.txt
phase=gpu-mode
emulator -help-gpu > evidence/emulator-gpu-help.txt 2>&1
grep -iw "$mode" evidence/emulator-gpu-help.txt
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check 2>&1 | tee evidence/kvm-check.txt
phase=avd-creation
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-qa -k "$image" -p "$ANDROID_AVD_HOME/raft-qa.avd" --force 2>&1 | tee evidence/avd-create.txt
ls -la "$ANDROID_AVD_HOME" | tee evidence/avd-directory.txt
test -s "$ANDROID_AVD_HOME/raft-qa.ini"
test -s "$ANDROID_AVD_HOME/raft-qa.avd/config.ini"
emulator -list-avds | tee evidence/avd-list.txt
grep -Fx raft-qa evidence/avd-list.txt
phase=boot
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$mode" -accel on > evidence/emulator.log 2>&1 &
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
{ uname -m; adb shell getprop ro.build.fingerprint; adb shell getprop ro.build.version.sdk; adb shell getprop ro.product.cpu.abilist; adb shell wm size; adb shell pm list features | grep -i vulkan || true; } > evidence/device.txt
timeout 15 adb shell cmd gpu vkjson > evidence/vulkan-reported.json 2>&1 || true



phase=compile
bash qa/compute_image_format_split.sh
sha256sum -c <<'SUM'
72400199f0b57b360cb23795a9ad78f5ab605ef3cb8b4156b232d9917ca6fe20  evidence/split-direct.spv
77b1439d85c57c8680851174514ba02d8e8b3bcb95bd047bf737334c70de5829  evidence/split-raw.spv
29c7186d30d4e65edb94f87ec456908126643f753b991f7a89548055debf9204  evidence/split-candidate.spv
067135100693adbc7d1450da0eca284007857bcf9a15cd31f3d3c4b357b16e65  evidence/split-naive.spv
SUM
phase=formatless-gate
python3 -B qa/compute_register_guest_formatless_write.py derive evidence
spirv-val --target-env vulkan1.0 evidence/split-formatless.spv
for control in no-cap read-cap; do
  if spirv-val --target-env vulkan1.0 "evidence/formatless-$control.spv" > "evidence/formatless-$control-validator.txt" 2>&1; then
    echo "FW_INVALID_CONTROL_ACCEPTED control=$control"
    exit 2
  fi
  grep -F 'StorageImageWriteWithoutFormat' "evidence/formatless-$control-validator.txt"
  echo "FW_VALIDATOR_REJECT control=$control dispatches=0"
done
spirv-dis --raw-id evidence/split-formatless.spv -o evidence/split-formatless.spvasm
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
for variant in direct candidate formatless; do
  need_write=0
  if [[ "$variant" == formatless ]]; then need_write=1; fi
  python3 - "evidence/split-$variant.spv" "$tmp/namespace_spirv.h" <<'PY'
import struct,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
assert len(b)>=20 and len(b)%4==0
w=struct.unpack("<"+"I"*(len(b)//4),b)
assert w[0]==0x07230203
Path(sys.argv[2]).write_text("#include <stdint.h>\nstatic const uint32_t namespace_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" -DQA_REQUIRE_FORMATLESS_WRITE="$need_write" qa/compute_register_guest_formatless_write.c -lvulkan -lm -o "$tmp/mix-$variant"
  readelf -h "$tmp/mix-$variant" > "evidence/mix-$variant-elf.txt"
  grep -Fq 'Advanced Micro Devices X86-64' "evidence/mix-$variant-elf.txt"
  phase="guest-$variant"
  remote="/data/local/tmp/raft-qa-mix-$variant"
  adb push "$tmp/mix-$variant" "$remote"
  adb shell chmod 700 "$remote"
  expected=$(sha256sum "$tmp/mix-$variant" | cut -d ' ' -f1)
  actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
  printf 'variant=%s\nhost=%s\nguest=%s\n' "$variant" "$expected" "$actual" | tee "evidence/mix-$variant-executable.txt"
  [[ "$expected" == "$actual" ]]
  if [[ "$variant" == formatless ]]; then
    denied_rc=0
    timeout -k 5s 120s adb shell "$remote" --deny-write > evidence/mix-formatless-denied.txt 2>&1 || denied_rc=$?
    cat evidence/mix-formatless-denied.txt
    [[ "$denied_rc" == 3 ]]
  fi
  timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/mix-$variant-runtime.txt"
  adb shell rm -f "$remote"
done
phase=validation
python3 -B qa/compute_register_guest_formatless_write.py runtime evidence "$mode"
sha256sum qa/compute_register_guest_formatless_write.{c,py,sh} evidence/split-*.spv evidence/formatless-*.spv evidence/formatless-runtime-receipt.json "$tmp"/mix-* evidence/mix-*-runtime.txt evidence/mix-formatless-denied.txt | tee evidence/fw-sha256.txt
echo "FW_JOB_PASS host=x86_64 guest=x86_64 backend=$mode game=false admission=false"
phase=passed
