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
  echo "LOCAL_JOB_EXIT phase=$phase rc=$rc"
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
cp qa/compute_register_guest_cb_dynamic.hlsl evidence/dyn-direct.hlsl
glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o evidence/dyn-direct.spv evidence/dyn-direct.hlsl
spirv-val --target-env vulkan1.1 evidence/dyn-direct.spv
spirv-dis --raw-id evidence/dyn-direct.spv -o evidence/dyn-direct.spvasm
phase=roundtrip-source
dpkg-query -W spirv-cross | tee evidence/spirv-cross-version.txt
spirv-cross evidence/dyn-direct.spv --hlsl --shader-model 50 --output evidence/dyn-roundtrip-generated.hlsl
python3 -B qa/compute_register_guest_cb_dynamic.py rename evidence
phase=roundtrip-compile
glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o evidence/dyn-roundtrip.spv evidence/dyn-roundtrip.hlsl
spirv-val --target-env vulkan1.1 evidence/dyn-roundtrip.spv
spirv-dis --raw-id evidence/dyn-roundtrip.spv -o evidence/dyn-roundtrip.spvasm
phase=roundtrip-structure
python3 -B qa/compute_register_guest_cb_dynamic.py structure evidence
phase=local-compile
sha256sum -c <<'SUM'
ec1c434126b79141a01ca097e8aca8ddc22c419cead334554b98307f95ceeabf  evidence/dyn-direct.spv
90db9d7438d8de0856ac715017029736a70fe39a02eceaf766e520f498942134  evidence/dyn-roundtrip.spv
SUM
python3 -B qa/compute_register_guest_local_size.py sources evidence
for variant in small restored; do
  glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "evidence/dyn-$variant.spv" "evidence/dyn-$variant.hlsl"
  spirv-val --target-env vulkan1.1 "evidence/dyn-$variant.spv"
  spirv-dis --raw-id "evidence/dyn-$variant.spv" -o "evidence/dyn-$variant.spvasm"
done
for variant in roundtrip small restored; do
  spirv-cross "evidence/dyn-$variant.spv" --reflect > "evidence/dyn-$variant-reflect.json"
done
python3 -B qa/compute_register_guest_local_size.py structure evidence
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
for profile in roundtrip small restored; do
  python3 - "evidence/dyn-$profile.spv" "$tmp/namespace_spirv.h" <<'PY'
import struct,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
assert len(b)>=20 and len(b)%4==0
w=struct.unpack("<"+"I"*(len(b)//4),b)
assert w[0]==0x07230203
Path(sys.argv[2]).write_text("#include <stdint.h>\nstatic const uint32_t namespace_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
  python3 - "$profile" "$tmp/guest-local.c" <<'PY'
from pathlib import Path
import sys
profile=sys.argv[1]
local,groups={"roundtrip":(4,4),"small":(2,7),"restored":(4,4)}[profile]
assert groups==(13+local-1)//local
s=Path("qa/compute_register_guest_cb_dynamic.c").read_text()
a="int main(void){"
b="vkCmdDispatch(cb,4,1,1);"
assert s.count(a)==1 and s.count(b)==1 and "ACTIVE=13" in s
s=s.replace(a,a+f'\n    printf("LOCAL_HOST_PLAN local={local} groups={groups} active=13\\n");')
s=s.replace(b,f'printf("LOCAL_DISPATCH groups={groups}\\n"); vkCmdDispatch(cb,{groups},1,1);')
Path(sys.argv[2]).write_text(s)
PY
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "$tmp/guest-local.c" -lvulkan -o "$tmp/nsg-$profile"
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
python3 -B qa/compute_register_guest_local_size.py runtime evidence "$mode"
sha256sum qa/compute_register_guest_local_size.{py,sh} qa/compute_register_guest_cb_dynamic.{c,hlsl,py} evidence/dyn-*.{spv,spvasm,hlsl} evidence/dyn-*-reflect.json evidence/dynamic-layout.json "$tmp"/nsg-* evidence/nsg-*-runtime.txt | tee evidence/local-sha256.txt
echo "LOCAL_JOB_PASS host=x86_64 guest=x86_64 backend=$mode game=false admission=false"
phase=passed
