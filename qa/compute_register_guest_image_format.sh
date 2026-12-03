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
  echo "FMT_JOB_EXIT phase=$phase rc=$rc"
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
for width in 32 16; do
  for stage in first second; do
    glslangValidator -V --target-env vulkan1.0 -S comp "-DFMT=rgba$width""f" -o "evidence/$stage$width-direct.spv" "qa/compute_$stage.comp"
    spirv-val --target-env vulkan1.0 "evidence/$stage$width-direct.spv"
  done
  spirv-cross "evidence/first$width-direct.spv" --hlsl --shader-model 50 --output "evidence/first$width-generated.hlsl"
  glslangValidator -D -V --target-env vulkan1.0 -S comp -e main -o "evidence/first$width-raw.spv" "evidence/first$width-generated.hlsl"
  spirv-val --target-env vulkan1.0 "evidence/first$width-raw.spv"
done
phase=format-gate
python3 -B qa/compute_register_guest_image_format.py derive evidence
for width in 32 16; do
  spirv-val --target-env vulkan1.0 "evidence/first$width-restored.spv"
done
for module in evidence/*.spv; do
  spirv-dis --raw-id "$module" -o "$module.asm"
done
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
for variant in direct restored; do
  python3 qa/embed_compute_spirv.py "$tmp/compute_spirv.h" "evidence/first32-$variant.spv" evidence/second32-direct.spv "evidence/first16-$variant.spv" evidence/second16-direct.spv
  sha256sum "$tmp/compute_spirv.h" | tee "evidence/fmt-$variant-header.txt"
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/compute_register_guest_image_format.c -lvulkan -lm -o "$tmp/fmt-$variant"
  readelf -h "$tmp/fmt-$variant" > "evidence/fmt-$variant-elf.txt"
  grep -Fq 'Advanced Micro Devices X86-64' "evidence/fmt-$variant-elf.txt"
  phase="guest-$variant"
  remote="/data/local/tmp/raft-qa-fmt-$variant"
  adb push "$tmp/fmt-$variant" "$remote"
  adb shell chmod 700 "$remote"
  expected=$(sha256sum "$tmp/fmt-$variant" | cut -d ' ' -f1)
  actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
  printf 'variant=%s\nhost=%s\nguest=%s\n' "$variant" "$expected" "$actual" | tee "evidence/fmt-$variant-executable.txt"
  [[ "$expected" == "$actual" ]]
  timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/fmt-$variant-runtime.txt"
  adb shell rm -f "$remote"
done
phase=validation
python3 -B qa/compute_register_guest_image_format.py runtime evidence "$mode"
sha256sum qa/compute_register_guest_image_format.{c,py,sh} qa/compute_{first,second}.comp evidence/*.spv evidence/*.hlsl evidence/image-format-receipt.json "$tmp"/fmt-* evidence/fmt-*-runtime.txt | tee evidence/fmt-sha256.txt
echo "FMT_JOB_PASS host=x86_64 guest=x86_64 backend=$mode game=false admission=false"
phase=passed
