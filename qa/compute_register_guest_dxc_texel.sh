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
  echo "DXCTEX_JOB_EXIT phase=$phase rc=$rc"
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
dpkg-query -W spirv-cross | tee evidence/spirv-cross-version.txt
glslangValidator -V --target-env vulkan1.1 -S comp -o evidence/tex-direct.spv qa/compute_register_guest_formatless_texel.comp
sha256sum -c <<'SUM'
94553a63b398dfd2b2160fd887089d1a9f3cf7bd60463794a6c2ab737857f52a  evidence/tex-direct.spv
SUM
phase=dxc-download
# Official release asset and SHA-256 fixed before download, no credentials.
url=https://github.com/microsoft/DirectXShaderCompiler/releases/download/v1.8.2505.1/linux_dxc_2025_07_14.x86_64.tar.gz
archive="$tmp/dxc.tar.gz"
curl --fail --location --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 20 --max-time 180 --output "$archive" "$url"
echo "f2213da1fc99dc8778c8823078e16ba97c7f80f86a1d4520ab1adf4b462bc48c  $archive" | sha256sum -c | tee evidence/dxc-archive-check.txt
printf '%s\n' "$url" > evidence/dxc-release-url.txt
mkdir "$tmp/dxc"
tar -xzf "$archive" --no-same-owner --no-same-permissions -C "$tmp/dxc"
dxc="$tmp/dxc/bin/dxc"
test -x "$dxc"
export LD_LIBRARY_PATH="$tmp/dxc/lib:$tmp/dxc/lib64"
"$dxc" --version | tee evidence/dxc-version.txt
phase=dxc-compile
python3 -B qa/compute_register_guest_dxc_texel.py sources evidence
"$dxc" -spirv -fspv-target-env=vulkan1.1 -T cs_6_0 -E main -Fo evidence/tex-fallback.spv evidence/tex-concrete.hlsl
"$dxc" -spirv -fspv-target-env=vulkan1.1 -T cs_6_0 -E main -Fo evidence/tex-default.spv evidence/tex-default.hlsl
"$dxc" -spirv -fspv-target-env=vulkan1.1 -T cs_6_0 -E main -Fo evidence/tex-flag.spv evidence/tex-unknown.hlsl
unset LD_LIBRARY_PATH
for module in evidence/*.spv; do
  spirv-val --target-env vulkan1.1 "$module"
  spirv-dis --raw-id "$module" -o "$module.spvasm"
done
phase=structure
sha256sum -c <<'SUM'
29912471d315a2eeaa50ab94dffeead0e04d7ad0be48c5ff1d7f243651af2ce9  evidence/tex-default.spv
94553a63b398dfd2b2160fd887089d1a9f3cf7bd60463794a6c2ab737857f52a  evidence/tex-direct.spv
fb5a7a3be29e528d580e5bf49ed0170189ba9695efc3f92eb0b33b90ac5561de  evidence/tex-fallback.spv
4e8f85dfa1f2f57d471d21f1ccf344daf48f6d3f387b82a6fed8907e28f969fd  evidence/tex-flag.spv
SUM
sha256sum evidence/tex-*.spv | tee evidence/dxc-pre-admission-sha256.txt
python3 -B qa/compute_register_guest_dxc_texel.py structure evidence
sha256sum -c evidence/dxc-pre-admission-sha256.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
for variant in direct fallback flag; do
  need_write=0
  if [[ "$variant" == flag ]]; then need_write=1; fi
  python3 - "evidence/tex-$variant.spv" "$tmp/namespace_spirv.h" <<'PY'
import struct,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
assert len(b)>=20 and len(b)%4==0
w=struct.unpack("<"+"I"*(len(b)//4),b)
assert w[0]==0x07230203
Path(sys.argv[2]).write_text("#include <stdint.h>\nstatic const uint32_t namespace_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -DQA_REQUIRE_FORMATLESS_WRITE="$need_write" -I "$tmp" qa/compute_register_guest_texel_fallback.c -lvulkan -lm -o "$tmp/tex-$variant"
  readelf -h "$tmp/tex-$variant" > "evidence/tex-$variant-elf.txt"
  grep -Fq 'Advanced Micro Devices X86-64' "evidence/tex-$variant-elf.txt"
  phase="guest-$variant"
  remote="/data/local/tmp/raft-qa-tex-$variant"
  adb push "$tmp/tex-$variant" "$remote"
  adb shell chmod 700 "$remote"
  expected=$(sha256sum "$tmp/tex-$variant" | cut -d ' ' -f1)
  actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
  printf 'variant=%s\nhost=%s\nguest=%s\n' "$variant" "$expected" "$actual" | tee "evidence/tex-$variant-executable.txt"
  [[ "$expected" == "$actual" ]]
  if [[ "$variant" == flag ]]; then
    denied_rc=0
    timeout -k 5s 120s adb shell "$remote" --deny-write > evidence/tex-denied.txt 2>&1 || denied_rc=$?
    cat evidence/tex-denied.txt
    [[ "$denied_rc" == 3 ]]
  fi
  if [[ "$variant" == flag ]]; then
    flag_rc=0
    timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/tex-$variant-runtime.txt" || flag_rc=$?
    printf '%s\n' "$flag_rc" > evidence/tex-flag-exit.txt
    [[ "$flag_rc" == 0 || "$flag_rc" == 3 ]]
  else
    timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/tex-$variant-runtime.txt"
  fi
  adb shell rm -f "$remote"
done
phase=validation
python3 -B qa/compute_register_guest_dxc_texel.py runtime evidence "$mode"
sha256sum qa/compute_register_guest_dxc_texel.{hlsl,py,sh} qa/compute_register_guest_texel_fallback.{c,py} qa/compute_register_guest_formatless_texel.{comp,py} evidence/tex-*.spv evidence/tex-*.hlsl evidence/dxc-structure.json evidence/tex-fallback-runtime-receipt.json "$tmp"/tex-* evidence/tex-*-runtime.txt evidence/tex-denied.txt evidence/tex-flag-exit.txt | tee evidence/tex-fallback-sha256.txt
echo "DXCTEX_JOB_PASS host=x86_64 guest=x86_64 backend=$mode game=false admission=false"
phase=passed
