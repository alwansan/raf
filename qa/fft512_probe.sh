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
  echo "FFT512_JOB_EXIT phase=$phase rc=$rc"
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
grep -iw lavapipe evidence/emulator-gpu-help.txt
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
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > evidence/emulator.log 2>&1 &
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
sources=(qa/fft512_probe.comp qa/fft512_sample.comp qa/fft512_probe.c)
for src in "${sources[@]}"; do test -s "$src"; done
for fmt in rg16f rg32f rgba16f rgba32f; do
  glslangValidator -V --target-env vulkan1.0 -S comp -DFMT="$fmt" -o "$tmp/fft_$fmt.spv" "${sources[0]}"
  spirv-val --target-env vulkan1.0 "$tmp/fft_$fmt.spv"
done
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/sample.spv" "${sources[1]}"
spirv-val --target-env vulkan1.0 "$tmp/sample.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"fft512_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("fft_rg16f","fft_rg32f","fft_rgba16f","fft_rgba32f","sample"):
        data=(p/(name+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum "${sources[@]}" "$tmp/"*.spv "$tmp/fft512_spirv.h" | tee evidence/fft512-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "${sources[2]}" -lvulkan -lm -o "$tmp/fft512"
readelf -h "$tmp/fft512" | tee evidence/fft512-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/fft512-elf.txt
sha256sum "$tmp/fft512" | tee evidence/fft512-host-sha256.txt
remote=/data/local/tmp/raft-qa-fft512
phase=guest
adb push "$tmp/fft512" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/fft512" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/fft512-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 180s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/fft512-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/fft512-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("FFT512_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I) and backend[0].endswith("extended=1")
def exact(s):assert lines.count(s)==1,s
for fmt in ("rg16f","rg32f","rgba16f","rgba32f"):
    exact(f"FFT512_CAP format={fmt} query=0 admitted=1")
    for name,bad,sentinel,row,col in (("normal",0,0,512,512),("wrong_consumer",262144,0,0,0),("partial_column",512,512,512,511),("restored",0,0,512,512)):
        pat=rf"FFT512_CASE format={fmt} name={name} pixels=262144 row_bad=0 final_bad=0 baseline_bad={bad} sentinel={sentinel} guard_bad=0 max_milli=(\d+) row_groups={row} column_groups={col}"
        matches=[re.fullmatch(pat,l) for l in lines if re.fullmatch(pat,l)]
        assert len(matches)==1 and int(matches[0].group(1))<=20,pat
    exact(f"FFT512_FORMAT_PASS format={fmt} cases=4 pixels=1048576 paired_samples=2097152")
assert sum(x.startswith("FFT512_CASE ") for x in lines)==16
assert sum(x.startswith("FFT512_CAP ") for x in lines)==4
exact("FFT512_PASS formats=4 cases=16 size=512x512 pixels=4194304 paired_samples=8388608 inverse_unnormalized=true")
print("FFT512_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
