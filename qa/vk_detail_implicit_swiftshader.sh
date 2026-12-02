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
  echo "VDI_JOB_EXIT phase=$phase rc=$rc"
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
6aff11edc8f1d6edce8c2a294faba86a3a774571340f7dfc47a43217243a6658  qa/vk_detail_implicit_probe.vert
a25f17b34c510ab05c8e4bccdf8cfa52a20e8b65f27803597af46cf8fda916c8  qa/vk_detail_implicit_probe.frag
d1d27ae7b3f52193a277ac0584b21c118ef4b44752ac79053efa84fc5e9ee24d  qa/vk_detail_implicit_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_implicit_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_implicit_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","grid_vertex_spv"),("frag","grid_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
e3f4099b0c13017b00505a67f2745ccd79c700b4b67f4518428a9bad310cea2b  vert.spv
3e5fee8cef42c1c18f65a7af096f23f1fb6135880c6c179e3e74b296e4e69c8d  frag.spv
4089fc5ffbdade3c8ac61b6f5d9ed5be84d0bdf848b481af44430270df483acd  vk_detail_implicit_spirv.h
SUM
)
sha256sum qa/vk_detail_implicit_probe.vert qa/vk_detail_implicit_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_implicit_spirv.h" | tee evidence/vdi-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_implicit_probe.c -lvulkan -lm -o "$tmp/vdi"
(cd "$tmp"; sha256sum -c <<'SUM'
e8ba461b8ecd629dd66d29b4cc658fd92c8ca2bc22cc7a9317f746a39135f477  vdi
SUM
)
echo "VDI_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46980549538"
readelf -h "$tmp/vdi" | tee evidence/vdi-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdi-elf.txt
sha256sum qa/vk_detail_implicit_probe.c "$tmp/vdi" | tee evidence/vdi-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdi
phase=guest
adb push "$tmp/vdi" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdi" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdi-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdi-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdi-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDI_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VDI_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
exact("VDI_TEX format=RGBA8_UNORM layers=3 mips=3 query=0 admitted=1")
exact("VDI_RAW texture_bytes=252 mip_bytes=192,48,12 guard_bytes=32 bad=0")
exact("VDI_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
exact("VDI_SAMPLERS repeat_max2=1 repeat_max1=1 clamp_max2=1 nearest=1")
cases=[
    ("normal",0,0,0,16,16,32),
    ("explicit_grad",0,0,0,16,16,32),
    ("explicit_lod",0,0,0,16,16,32),
    ("bias_plus1",32,32,32,0,16,48),
    ("half_grad",32,32,32,32,16,16),
    ("max_lod1",32,32,32,16,48,0),
    ("clamp_uv",4,4,0,16,16,32),
    ("wrong_layer",64,64,64,16,16,32),
    ("restored",0,0,0,16,16,32),
]
for name,d,r,t,m0,m1,m2 in cases:
    exact(f"VDI_CASE name={name} pixels=64 delta={d} raw_delta={r} tag_delta={t} mip0={m0} mip1={m1} mip2={m2} bad=0 grad_bad=0 guard_bad=0 input_bad=0 restored_bad=0")
assert sum(x.startswith("VDI_CASE ") for x in lines)==9
exact("VDI_PASS cases=9 draws=9 submitted_instances=36 submitted_triangles=72 pixels=576 exact_words=2304 restored=64 texture_bytes=252")
print("VDI_CROSS_BACKEND_PASS reference_run=46980549538 cases=9 pixels=576 exact_words=2304 executable_identical=true")
print("VDI_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
