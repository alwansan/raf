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
  echo "BCS_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_srgb_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_srgb_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t srgb_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_srgb_probe.comp "$tmp/bc.spv" "$tmp/bc_srgb_spirv.h" | tee evidence/bcs-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_srgb_probe.c -lvulkan -lm -o "$tmp/bcs"
readelf -h "$tmp/bcs" | tee evidence/bcs-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bcs-elf.txt
sha256sum qa/bc_srgb_probe.c "$tmp/bcs" | tee evidence/bcs-host-sha256.txt
remote=/data/local/tmp/raft-qa-bcs
phase=guest
adb push "$tmp/bcs" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bcs" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bcs-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bcs-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/bcs-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("BCS_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
def pattern(p):assert sum(bool(re.fullmatch(p,x)) for x in lines)==1,p
rgba="313031c0cecfcec0313031c0cecfcec031303140cecfce4031303140cecfce40313031c0cecfcec0313031c0cecfcec031303140cecfce4031303140cecfce40"
bc="c040009024009024863179ce44444444"
for fmt in ("RGBA8_UNORM","RGBA8_SRGB","BC3_UNORM","BC3_SRGB"):
    srgb=fmt.endswith("_SRGB")
    payload=bc if fmt.startswith("BC3") else rgba
    exact(f"BCS_CAP format={fmt} feature=1 query=0 admitted=1")
    exact(f"BCS_RAW format={fmt} bytes={len(payload)//2} bad=0 guard_bad=0 payload={payload}")
    for mode in range(2 if srgb else 3):
        rejected=0 if srgb else (12 if mode==2 else 16)
        pattern(rf"BCS_CASE format={fmt} mode={mode} pixels=16 expected_bad=0 srgb_rejected={rejected} alpha_bad=0 guard_bad=0 max_error=[012]")
for encoding,count in (("unorm",3),("srgb",2)):
    for mode in range(count):
        pattern(rf"BCS_PAIR encoding={encoding} mode={mode} pixels=16 bad=0 alpha_bad=0 max_error=[012]")
for storage in ("RGBA8","BC3"):
    for mode in range(2):
        exact(f"BCS_ALPHA storage={storage} mode={mode} pixels=16 bad=0")
assert sum(x.startswith("BCS_CASE ") for x in lines)==10
assert sum(x.startswith("BCS_RAW ") for x in lines)==4
assert sum(x.startswith("BCS_CAP ") for x in lines)==4
assert sum(x.startswith("BCS_PAIR ") for x in lines)==5
assert sum(x.startswith("BCS_ALPHA ") for x in lines)==4
exact("BCS_PASS formats=4 cases=10 pixels=160 raw_bytes=160 pairs=5 alpha_pairs=4")
print("BCS_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
