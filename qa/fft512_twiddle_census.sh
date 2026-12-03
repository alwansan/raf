#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "FFTD_JOB_EXIT phase=$phase rc=$rc"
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
grep -iw swiftshader evidence/emulator-gpu-help.txt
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
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > evidence/emulator.log 2>&1 &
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
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
sha256sum -c <<'SUM'
1e02ab08360bca2a8db9eb12c9f80981e0e624576a9e50c2a85eee2e1f6f03b1  qa/fft512_phase_probe.comp
488aedc7848efc6943015b218d2c402cdd51817ad902349ea1b1c33a1c496d86  qa/fft512_sample.comp
8298942915e4ba477bb76c99a0ab5c96f1bf49170039324f27bb4ddeba31f473  qa/fft512_phase_probe.c
SUM
python3 -B qa/fft512_twiddle_lut.py qa/fft512_phase_probe.comp "$tmp/lut.comp"
cp "$tmp/lut.comp" evidence/fftd-lut.comp
mkdir -p "$tmp/intrinsic" "$tmp/lut"
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/sample.spv" qa/fft512_sample.comp
spirv-val --target-env vulkan1.0 "$tmp/sample.spv"
sha256sum -c <<SUM
692f55122ea599fb05bf28de2233ec1f5681e1f5a06ae44f48e5db3465b46b98  $tmp/sample.spv
SUM
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
for variant in intrinsic lut; do
  dir="$tmp/$variant"
  input=qa/fft512_phase_probe.comp
  if [[ "$variant" == lut ]]; then input="$tmp/lut.comp"; fi
  for fmt in rg16f rg32f rgba16f rgba32f; do
    glslangValidator -V --target-env vulkan1.0 -S comp -DFMT="$fmt" -o "$dir/fft_$fmt.spv" "$input"
    spirv-val --target-env vulkan1.0 "$dir/fft_$fmt.spv"
  done
  cp "$tmp/sample.spv" "$dir/sample.spv"
  if [[ "$variant" == intrinsic ]]; then
    sha256sum -c <<SUM
7020188b61ff5864d3c27cabc29607e9477ea071134d8f8b5cf02c83ebe16e71  $dir/fft_rg16f.spv
146ba86d34760f486ce061fbe24170a2fe8885bca08aa371ecc77dc825506214  $dir/fft_rg32f.spv
72498048cd761f2532b6913a03c01402de692c69752f6e7894ca399d930900ca  $dir/fft_rgba16f.spv
c6f569282830a9c80f6b609c2b80e4a887cc113fccb4e7759b3bbf03aa385933  $dir/fft_rgba32f.spv
SUM
    echo 'FFTD_INTRINSIC_PIN_PASS source=2 spirv=5 reference_run=46846932497'
  fi
  python3 - "$dir" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"fft512_phase_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("fft_rg16f","fft_rg32f","fft_rgba16f","fft_rgba32f","sample"):
        data=(p/(name+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
  if [[ "$variant" == intrinsic ]]; then
    sha256sum -c <<SUM
25f3b6f9c813e02f34f974c15a92b89206c9dc8a39175528c5c93813f21f2468  $dir/fft512_phase_spirv.h
SUM
  fi
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$dir" qa/fft512_twiddle_census.c -lvulkan -lm -o "$dir/fftd"
  readelf -h "$dir/fftd" | tee "evidence/fftd-$variant-elf.txt"
  grep -Fq 'Advanced Micro Devices X86-64' "evidence/fftd-$variant-elf.txt"
  sha256sum "$input" qa/fft512_sample.comp qa/fft512_twiddle_census.c "$dir/"*.spv "$dir/fft512_phase_spirv.h" "$dir/fftd" | tee "evidence/fftd-$variant-sha256.txt"
done
for variant in intrinsic lut; do
  phase="guest-$variant"
  dir="$tmp/$variant"
  remote="/data/local/tmp/raft-qa-fftd-$variant"
  adb push "$dir/fftd" "$remote"
  adb shell chmod 700 "$remote"
  expected=$(sha256sum "$dir/fftd" | cut -d ' ' -f1)
  actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
  printf 'FFTD_ELF variant=%s host=%s guest=%s\n' "$variant" "$expected" "$actual" | tee "evidence/fftd-$variant-executable.txt"
  [[ "$expected" == "$actual" ]]
  timeout -k 5s 300s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/fftd-$variant-runtime.txt"
  adb shell rm -f "$remote"
done
phase=validation
python3 -B qa/fft512_twiddle_census_validate.py
echo 'FFTD_JOB_COMPLETE host=x86_64 guest=x86_64 backend=swiftshader admission=false game=false phone=false'
phase=passed
