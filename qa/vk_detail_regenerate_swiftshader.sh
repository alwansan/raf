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
  echo "VDR_JOB_EXIT phase=$phase rc=$rc"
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
a3558324ebeb2350ea24a27d8c3fc2cfcd044cc12ebb7a737455cc76a26629bf  qa/vk_detail_regenerate_probe.vert
36ce84e6c1878307b8939f6022204205049bcad5a7f577862bfc96c718361e7c  qa/vk_detail_regenerate_probe.frag
33c1f91620aae97e3a67fcc8d088d36818e933787c0f5ffc5e0b0cb71be5f5d4  qa/vk_detail_regenerate_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_regenerate_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_regenerate_spirv.h").open("w") as f:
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
0abdd1ec995e99bbc6d5585b41d1ba0ea977695b2aca57cfdc234dd443b979df  frag.spv
b91f6929bc67519a69082893676be9dc6b1aed70b87bed6604d7d470b789d562  vk_detail_regenerate_spirv.h
SUM
)
sha256sum qa/vk_detail_regenerate_probe.vert qa/vk_detail_regenerate_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_regenerate_spirv.h" | tee evidence/vdr-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_regenerate_probe.c -lvulkan -lm -o "$tmp/vdr"
(cd "$tmp"; sha256sum -c <<'SUM'
3a3c201e871b5b02e47e5cb319c03d430a1af82ff93a666af50eaa6a99c8dd2c  vdr
SUM
)
echo "VDR_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46987605429"
readelf -h "$tmp/vdr" | tee evidence/vdr-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdr-elf.txt
sha256sum qa/vk_detail_regenerate_probe.c "$tmp/vdr" | tee evidence/vdr-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdr
phase=guest
adb push "$tmp/vdr" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdr" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdr-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdr-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdr-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDR_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VDR_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
exact("VDR_TEX format=RGBA8_UNORM layers=3 mips=3 linear_blit=1 query=0 admitted=1")
exact("VDR_BIND images=1 views=1 samplers=1 descriptor_updates=1 target_layer=1")
exact("VDR_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
exact("VDR_RAW phase=initial upload_bytes=252 blits=0 texture_bytes=252 previous_delta=0,0,0 initial_delta=0,0,0 other_layer_bad=0 bad=0 guard_bad=0 input_bad=0")
exact("VDR_RAW phase=old_base_only upload_bytes=64 blits=0 texture_bytes=252 previous_delta=63,0,0 initial_delta=63,0,0 other_layer_bad=0 bad=0 guard_bad=0 input_bad=0")
exact("VDR_RAW phase=old_regenerated upload_bytes=0 blits=2 texture_bytes=252 previous_delta=0,16,3 initial_delta=63,16,3 other_layer_bad=0 bad=0 guard_bad=0 input_bad=0")
exact("VDR_RAW phase=new_base_only upload_bytes=64 blits=0 texture_bytes=252 previous_delta=63,0,0 initial_delta=0,16,3 other_layer_bad=0 bad=0 guard_bad=0 input_bad=0")
exact("VDR_RAW phase=restored upload_bytes=0 blits=2 texture_bytes=252 previous_delta=0,16,3 initial_delta=0,0,0 other_layer_bad=0 bad=0 guard_bad=0 input_bad=0")
assert sum(x.startswith("VDR_RAW ") for x in lines)==5
cases=[
    ("initial_normal",34,0,0,0,0,14,4,16),
    ("initial_force0",31,0,0,0,0,31,0,0),
    ("old_base_only_normal",34,0,0,0,0,14,4,16),
    ("old_base_only_force0",22,9,9,0,0,22,0,0),
    ("old_regenerated_normal",18,16,16,0,0,14,4,0),
    ("old_regenerated_force0",22,9,9,0,0,22,0,0),
    ("new_base_only_normal",18,16,16,0,0,14,4,0),
    ("new_base_only_force0",31,0,0,0,0,31,0,0),
    ("restored_normal",34,0,0,0,0,14,4,16),
    ("restored_force0",31,0,0,0,0,31,0,0),
]
for name,v,d,c,r,t,m0,m1,m2 in cases:
    exact(f"VDR_CASE name={name} pixels=64 visible={v} delta={d} coverage_delta={c} rgb_delta={r} tag_delta={t} mip0={m0} mip1={m1} mip2={m2} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
assert sum(x.startswith("VDR_CASE ") for x in lines)==10
exact("VDR_PASS phases=5 cases=10 draws=10 submitted_instances=40 submitted_triangles=80 pixels=640 exact_words=2560 restored=128 raw_bytes=1260 restored_raw=252")
print("VDR_CROSS_BACKEND_PASS reference_run=46987605429 phases=5 cases=10 pixels=640 exact_words=2560 raw_bytes=1260 executable_identical=true")
print("VDR_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
