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
  echo "VDF_JOB_EXIT phase=$phase rc=$rc"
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
a3558324ebeb2350ea24a27d8c3fc2cfcd044cc12ebb7a737455cc76a26629bf  qa/vk_detail_filter_probe.vert
f291d47fa49da978add046975683557932fb7edc980fd242ee072f952c195086  qa/vk_detail_filter_probe.frag
73e81f5ed17501831f3065acc2dce1053114e9c9023ba453dafd23b072ee280b  qa/vk_detail_filter_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_filter_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_filter_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","grid_vertex_spv"),("frag","grid_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
251be8d2ff1c9b5c2ae874a5bfddbe557b22cd9bb7a600b14c773a6d428d6a2b  vert.spv
913924a3fd383138c48fa4205da13b5a0520e8e0a00250626a43d37e37cbb879  frag.spv
037cc73794d4986356f1719165c40f3a7b8031e87c4b09a800ea77469f3aeee5  vk_detail_filter_spirv.h
SUM
)
sha256sum qa/vk_detail_filter_probe.vert qa/vk_detail_filter_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_filter_spirv.h" | tee evidence/vdf-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_filter_probe.c -lvulkan -lm -o "$tmp/vdf"
(cd "$tmp"; sha256sum -c <<'SUM'
69a8f38cf87671030556537427b21e2a4fe8a734952676a2cdbd419657243b1d  vdf
SUM
)
echo "VDF_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46969444099"
readelf -h "$tmp/vdf" | tee evidence/vdf-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdf-elf.txt
sha256sum qa/vk_detail_filter_probe.c "$tmp/vdf" | tee evidence/vdf-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdf
phase=guest
adb push "$tmp/vdf" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdf" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdf-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdf-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdf-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDF_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VDF_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
exact("VDF_TEX format=RGBA8_UNORM layers=3 mips=3 linear=1 query=0 admitted=1")
exact("VDF_RAW texture_bytes=252 mip_bytes=192,48,12 guard_bytes=32 bad=0")
exact("VDF_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
exact("VDF_SAMPLERS linear_linear=1 linear_nearest=1 nearest_linear=1 clamp=1")
cases=[
    ("normal",27,0,0,0,0,0,10,0,7,0,10,0,0),
    ("floor_lod",26,36,19,17,17,16,0,0,0,10,0,0,0),
    ("nearest_mip",23,28,6,22,21,0,10,0,8,0,5,0,0),
    ("nearest_spatial",30,22,3,19,16,0,10,0,8,0,12,0,0),
    ("wrong_layer",23,43,36,7,7,0,6,0,5,0,4,0,8),
    ("flip_uv_y",27,40,26,14,14,0,10,0,7,0,10,0,0),
    ("ignore_tint_alpha",36,26,9,0,17,0,10,0,12,0,14,0,0),
    ("strict_cutoff",23,4,4,0,0,0,10,0,7,0,6,0,0),
    ("restored",27,0,0,0,0,0,10,0,7,0,10,0,0),
]
for name,v,d,c,r,t,q0,q1,q2,q3,q4,q5,q6,q7 in cases:
    exact(f"VDF_CASE name={name} pixels=64 visible={v} delta={d} coverage_delta={c} rgb_delta={r} tag_delta={t} lodq0={q0} lodq1={q1} lodq2={q2} lodq3={q3} lodq4={q4} lodq5={q5} lodq6={q6} lodq7={q7} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
assert sum(x.startswith("VDF_CASE ") for x in lines)==9
exact("VDF_PASS cases=9 draws=9 submitted_instances=36 submitted_triangles=72 pixels=576 exact_words=2304 restored=64 texture_bytes=252")
print("VDF_CROSS_BACKEND_PASS reference_run=46969444099 cases=9 pixels=576 exact_words=2304 executable_identical=true")
print("VDF_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
