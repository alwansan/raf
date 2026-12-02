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
  echo "VRI_JOB_EXIT phase=$phase rc=$rc"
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
bd286f7ad1bffcb6f51b8073a2c78796b09cef61c8d9b51e63becd939d6f466c  qa/vk_terrain_indirection_probe.comp
addcdd1222a27102dc8162827ca1e9bdbae9b6594cf8206bfd2c2ceb3d311b3e  qa/vk_terrain_indirection_probe.c
SUM
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vk_terrain_indirection_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vk_terrain_indirection_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t hdr_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
96c8af7453c9374d14ac13148b50248b81b14f0865605dc279cbcd1d517e9f7f  bc.spv
1b7ac3aed89e4f09dfe89e16ad562ea3e3086e395bef04df33c58fe395fde7f3  vk_terrain_indirection_spirv.h
SUM
)
sha256sum qa/vk_terrain_indirection_probe.comp "$tmp/bc.spv" "$tmp/vk_terrain_indirection_spirv.h" | tee evidence/vri-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_indirection_probe.c -lvulkan -lm -o "$tmp/vri"
(cd "$tmp"; sha256sum -c <<'SUM'
5b35514b559167e9f0a6df744a538cae1a8fbdf2c540abc0fb70b286728eda19  vri
SUM
)
echo "VRI_IDENTITY_PASS source=2 spirv=1 header=1 executable=1 reference_run=46941444046"
readelf -h "$tmp/vri" | tee evidence/vri-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vri-elf.txt
sha256sum qa/vk_terrain_indirection_probe.c "$tmp/vri" | tee evidence/vri-host-sha256.txt
remote=/data/local/tmp/raft-qa-vri
phase=guest
adb push "$tmp/vri" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vri" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vri-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vri-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vri-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VRI_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VRI_CAP format=RGBA8_UINT layers=12 query=0 admitted=1")
exact("VRI_UBO terrain_records=2 slots_per_terrain=8 unique_layers=12 bytes=64 shared_layers=4")
exact("VRI_RAW layer_bytes=768 alpha_first_bytes=64 alpha_second_bytes=64 guard_bytes=64 bad=0")
cases=[
    ("normal",0,0,0,0,0),
    ("direct_slot_index",128,128,0,128,128),
    ("wrong_terrain",128,128,0,128,128),
    ("reverse_order",128,128,0,128,128),
    ("swap_reference_groups",128,128,0,128,128),
    ("sort_by_identity",128,128,0,128,128),
    ("rotate_weights",0,0,112,112,112),
    ("duplicate_reference",128,128,0,104,128),
    ("restored",0,0,0,0,0),
]
for name,i,r,w,m,t in cases:
    exact(f"VRI_CASE name={name} positions=128 identity_delta={i} sample_delta={r} weight_delta={w} material_delta={m} delta={t} bad=0 guard_bad=0 restored_bad=0")
assert sum(x.startswith("VRI_CASE ") for x in lines)==9
exact("VRI_PASS cases=9 terrains=2 positions=1152 exact_words=64512 restored=128 texture_bytes=896 ubo_host_unchanged=1")
print("VRI_CROSS_BACKEND_PASS reference_run=46941444046 cases=9 positions=1152 exact_words=64512 executable_identical=true")
print("VRI_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
