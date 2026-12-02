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
  echo "VDM_JOB_EXIT phase=$phase rc=$rc"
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
a3558324ebeb2350ea24a27d8c3fc2cfcd044cc12ebb7a737455cc76a26629bf  qa/vk_detail_mips_probe.vert
e90eb92e40c6a6bf52b144f765a1a3ab75a451f42e6145bb3a10be87567c2e6c  qa/vk_detail_mips_probe.frag
81f58c930e22434e7d423cb680b287e9b9252da7b77f524959b82ea95b92136f  qa/vk_detail_mips_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_mips_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_mips_spirv.h").open("w") as f:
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
d0af159e4694ff80760f648289fe1d806170ed9432754c0957fe57ecbc3585a1  frag.spv
9d30f0ddabdd6497656ba9ce21f8f986903b3c6a7767e41a9bb8612291cc8d73  vk_detail_mips_spirv.h
SUM
)
sha256sum qa/vk_detail_mips_probe.vert qa/vk_detail_mips_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_mips_spirv.h" | tee evidence/vdm-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_mips_probe.c -lvulkan -lm -o "$tmp/vdm"
(cd "$tmp"; sha256sum -c <<'SUM'
c62b88de0381a4eb36b3e8e770c3ad248d542d454942842206f5edb3e11d405d  vdm
SUM
)
echo "VDM_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46964082607"
readelf -h "$tmp/vdm" | tee evidence/vdm-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdm-elf.txt
sha256sum qa/vk_detail_mips_probe.c "$tmp/vdm" | tee evidence/vdm-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdm
phase=guest
adb push "$tmp/vdm" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdm" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdm-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdm-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdm-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDM_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VDM_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
exact("VDM_TEX format=RGBA8_UINT layers=3 mips=3 query=0 admitted=1")
exact("VDM_RAW texture_bytes=252 mip_bytes=192,48,12 guard_bytes=32 bad=0")
exact("VDM_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
cases=[
    ("normal",44,0,0,0,0,16,12,16),
    ("force_mip0",34,32,18,14,14,34,0,0),
    ("force_mip2",32,32,20,12,12,0,0,32),
    ("rotate_mip",33,56,35,21,21,9,8,16),
    ("wrong_layer",16,52,44,8,8,16,0,0),
    ("flip_uv_y",44,40,24,16,16,16,12,16),
    ("ignore_tint_alpha",44,28,0,0,28,16,12,16),
    ("strict_cutoff",34,10,10,0,0,14,4,16),
    ("restored",44,0,0,0,0,16,12,16),
]
for name,v,d,c,r,t,m0,m1,m2 in cases:
    exact(f"VDM_CASE name={name} pixels=64 visible={v} delta={d} coverage_delta={c} rgb_delta={r} tag_delta={t} mip0={m0} mip1={m1} mip2={m2} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
assert sum(x.startswith("VDM_CASE ") for x in lines)==9
exact("VDM_PASS cases=9 draws=9 submitted_instances=36 submitted_triangles=72 pixels=576 exact_words=2304 restored=64 texture_bytes=252")
print("VDM_CROSS_BACKEND_PASS reference_run=46964082607 cases=9 pixels=576 exact_words=2304 executable_identical=true")
print("VDM_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
