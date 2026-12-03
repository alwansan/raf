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
  echo "CBG_JOB_EXIT phase=$phase rc=$rc"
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
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null || ! command -v spirv-cross >/dev/null; then
  sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
  sudo apt-get -o Acquire::Retries=2 install -y --no-install-recommends glslang-tools spirv-tools spirv-cross
fi
glslangValidator --version | tee evidence/glslang-version.txt
spirv-val --version | tee evidence/spirv-tools-version.txt
python3 -B qa/compute_register_guest_dual.py sources evidence
for variant in a b; do
  glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "evidence/dual-$variant.spv" "evidence/dual-$variant.hlsl"
  spirv-val --target-env vulkan1.1 "evidence/dual-$variant.spv"
  spirv-dis --raw-id "evidence/dual-$variant.spv" -o "evidence/dual-$variant.spvasm"
done
python3 -B qa/compute_register_guest_dual.py structure evidence
sha256sum -c <<'SUM'
c4f3c3e93a3be10d2a539650db4fc2b12cd776542ad4ff28c931019ee66a7ad3  evidence/dual-a.spv
73a626706a0fce2b811f007a7b4a2ef78a3a408d13a4f5424adbd8ba30acd599  evidence/dual-b.spv
SUM
phase=roundtrip-source
dpkg-query -W spirv-cross | tee evidence/spirv-cross-version.txt
for variant in a b; do
  spirv-cross "evidence/dual-$variant.spv" --hlsl --shader-model 50 --output "evidence/rt-$variant-generated.hlsl"
done
python3 -B qa/compute_register_guest_roundtrip.py rename evidence
phase=roundtrip-compile
for variant in a b; do
  glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "evidence/rt-$variant.spv" "evidence/rt-$variant.hlsl"
  spirv-val --target-env vulkan1.1 "evidence/rt-$variant.spv"
  spirv-dis --raw-id "evidence/rt-$variant.spv" -o "evidence/rt-$variant.spvasm"
done
phase=roundtrip-structure
python3 -B qa/compute_register_guest_roundtrip.py structure evidence
sha256sum -c <<'SUM'
96a199759b468d587a06bb1afb5e6321d5f340b492717969233f5f56a4430372  evidence/rt-a.spv
4085eadc8caa17bf400a0ea86eb155a2d8feedf4c2552ed525cd272b3fc3f5c4  evidence/rt-b.spv
SUM
phase=offset-derive
python3 -B qa/compute_register_guest_cb_offset.py derive evidence
for variant in correct shifted restored; do
  spirv-val --target-env vulkan1.1 "evidence/cb-$variant.spv"
  spirv-dis --raw-id "evidence/cb-$variant.spv" -o "evidence/cb-$variant.spvasm"
done
cmp evidence/cb-correct.spv evidence/cb-restored.spv
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
for profile in correct shifted restored; do
  shifted=0
  if [[ "$profile" == shifted ]]; then shifted=1; fi
  python3 - "evidence/cb-$profile.spv" "$tmp/namespace_spirv.h" <<'PY'
import struct,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
assert len(b)>=20 and len(b)%4==0
w=struct.unpack("<"+"I"*(len(b)//4),b)
assert w[0]==0x07230203
Path(sys.argv[2]).write_text("#include <stdint.h>\nstatic const uint32_t namespace_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" -DQA_SHIFTED="$shifted" qa/compute_register_guest_cb_offset.c -lvulkan -o "$tmp/nsg-$profile"
  readelf -h "$tmp/nsg-$profile" > "evidence/nsg-$profile-elf.txt"
  grep -Fq 'Advanced Micro Devices X86-64' "evidence/nsg-$profile-elf.txt"
  phase="guest-$profile"
  remote="/data/local/tmp/raft-qa-nsg-$profile"
  adb push "$tmp/nsg-$profile" "$remote"
  adb shell chmod 700 "$remote"
  expected=$(sha256sum "$tmp/nsg-$profile" | cut -d ' ' -f1)
  actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
  printf 'profile=%s\nhost=%s\nguest=%s\n' "$profile" "$expected" "$actual" | tee "evidence/nsg-$profile-executable.txt"
  [[ "$expected" == "$actual" ]]
  timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/nsg-$profile-runtime.txt"
  adb shell rm -f "$remote"
done
phase=validation
python3 -B qa/compute_register_guest_cb_offset.py runtime evidence "$mode"
sha256sum qa/compute_register_guest_cb_offset.{c,py,sh} evidence/cb-*.{spv,spvasm} evidence/rt-*.spv "$tmp"/nsg-* evidence/nsg-*-runtime.txt | tee evidence/cbg-sha256.txt
echo "CBG_JOB_PASS host=x86_64 guest=x86_64 backend=$mode game=false admission=false"
phase=passed
