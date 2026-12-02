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
  echo "VTA_JOB_EXIT phase=$phase rc=$rc"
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
266d9aefea5ca5764bdb452a8bca52270ee8281436c30f5dee5a7c59161e5182  qa/vk_terrain_alpha_probe.comp
2fa90e1518aabd44bd40d9a8c52a6f64e82bb363e18c5624a6a4ceca64d3434a  qa/vk_terrain_alpha_probe.c
SUM
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vk_terrain_alpha_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vk_terrain_alpha_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t hdr_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
3c40bd675b3fe49f0092ab50e8fdfc71251143f4f2f9122f5d1e29bd39c8fcea  bc.spv
be7fae62fbac11a618ea92a805151264fd5a74aae53a8a88ae361114b82c41c4  vk_terrain_alpha_spirv.h
SUM
)
sha256sum qa/vk_terrain_alpha_probe.comp "$tmp/bc.spv" "$tmp/vk_terrain_alpha_spirv.h" | tee evidence/vta-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_alpha_probe.c -lvulkan -lm -o "$tmp/vta"
(cd "$tmp"; sha256sum -c <<'SUM'
d09153aa6ec5951ec8ad5c11059ac7368947ecc8e9b45e3e702d83cc27e83f3f  vta
SUM
)
echo "VTA_IDENTITY_PASS source=2 spirv=1 header=1 executable=1 reference_run=46933568257"
readelf -h "$tmp/vta" | tee evidence/vta-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vta-elf.txt
sha256sum qa/vk_terrain_alpha_probe.c "$tmp/vta" | tee evidence/vta-host-sha256.txt
remote=/data/local/tmp/raft-qa-vta
phase=guest
adb push "$tmp/vta" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vta" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vta-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vta-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vta-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VTA_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VTA_CAP format=RGBA8_UINT layers=8 query=0 admitted=1")
exact("VTA_RAW layer_bytes=512 alpha_first_bytes=64 alpha_second_bytes=64 guard_bytes=64 bad=0")
cases=[
    ("normal",0,0,0,0,0),
    ("swap_maps",0,56,56,56,56),
    ("reverse_second_channels",0,52,0,50,52),
    ("drop_second_map",0,52,52,52,52),
    ("duplicate_first_map",0,56,56,56,56),
    ("normalize_groups_separately",0,0,0,48,48),
    ("swap_layer_groups",64,0,0,64,64),
    ("wrong_zero_fallback",0,0,0,8,8),
    ("fixed_denominator",0,0,0,56,56),
    ("restored",0,0,0,0,0),
]
for name,r,w,s,m,t in cases:
    exact(f"VTA_CASE name={name} pixels=64 sample_delta={r} weight_delta={w} sum_delta={s} material_delta={m} delta={t} bad=0 guard_bad=0 restored_bad=0")
assert sum(x.startswith("VTA_CASE ") for x in lines)==10
exact("VTA_PASS cases=10 positions=640 exact_words=30720 restored=64 texture_bytes=640")
print("VTA_CROSS_BACKEND_PASS reference_run=46933568257 cases=10 positions=640 exact_words=30720 executable_identical=true")
print("VTA_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
