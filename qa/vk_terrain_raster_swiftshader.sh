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
  echo "VTI_JOB_EXIT phase=$phase rc=$rc"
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
5e3089b6e3dc9fcc5174fe3f26b71f50942e08109ba2ec646d8f43d023dc1150  qa/vk_terrain_raster_probe.vert
98bfc1ff23251be4e92373574ffd3bca26281863f39a0f231fc2c8a4392e6835  qa/vk_terrain_raster_probe.frag
2d209941e070bb2d7b3ecdaff6eb7dd169bf766e6a2fb50c97fca3e629044f0b  qa/vk_terrain_raster_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_terrain_raster_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_terrain_raster_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","grid_vertex_spv"),("frag","grid_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
77b359ba4f2e6e2855d7b3a82736f3070b728eb468f38d7448d10df668cd9c46  vert.spv
bf52c3778fc3858e398c49e37cc18cffdf1e1fa368abdde9c02fc6bfa83e1e16  frag.spv
b127b925746f79ff90619c7e808ce91f18cbe1adf08699ef130430a54119168a  vk_terrain_raster_spirv.h
SUM
)
sha256sum qa/vk_terrain_raster_probe.vert qa/vk_terrain_raster_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_terrain_raster_spirv.h" | tee evidence/vti-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_raster_probe.c -lvulkan -lm -o "$tmp/vti"
(cd "$tmp"; sha256sum -c <<'SUM'
51a354de541dd1ff562eaf861051cdef08ad4fb87b548bf86d050b12de9b2b43  vti
SUM
)
echo "VTI_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46932284724"
readelf -h "$tmp/vti" | tee evidence/vti-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vti-elf.txt
sha256sum qa/vk_terrain_raster_probe.c "$tmp/vti" | tee evidence/vti-host-sha256.txt
remote=/data/local/tmp/raft-qa-vti
phase=guest
adb push "$tmp/vti" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vti" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vti-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vti-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vti-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VTI_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VTI_CAP color=RGBA32_UINT vertex=R16G16_UINT_R16_UINT query=0 admitted=1")
exact("VTI_TEX_CAP format=RGBA8_UINT layers=4 query=0 admitted=1")
exact("VTI_RAW layer_bytes=256 weight_bytes=64 guard_bytes=48 bad=0")
cases=[
    ("normal",12,48,0,0,0,0),
    ("ignore_holes",16,64,16,16,0,0),
    ("alternate_diagonal",12,48,48,0,48,0),
    ("transpose_uv",12,48,40,0,0,40),
    ("reverse_layers",12,48,48,0,0,48),
    ("reverse_weights",12,48,40,0,0,40),
    ("wrong_zero_fallback",12,48,8,0,0,8),
    ("truncate_height",12,48,48,0,48,0),
    ("restored",12,48,0,0,0,0),
]
for name,c,v,d,cv,h,m in cases:
    exact(f"VTI_CASE name={name} cells={c} indices={6*c} pixels=64 visible={v} delta={d} coverage_delta={cv} height_delta={h} material_delta={m} bad=0 guard_bad=0 restored_bad=0")
assert sum(x.startswith("VTI_CASE ") for x in lines)==9
exact("VTI_PASS cases=9 vertices_per_case=25 cells=112 triangles=224 pixels=576 exact_words=2304 restored=64 texture_bytes=320")
print("VTI_CROSS_BACKEND_PASS reference_run=46932284724 cases=9 pixels=576 exact_words=2304 executable_identical=true")
print("VTI_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
