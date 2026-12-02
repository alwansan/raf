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
  echo "VDG_JOB_EXIT phase=$phase rc=$rc"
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
a3558324ebeb2350ea24a27d8c3fc2cfcd044cc12ebb7a737455cc76a26629bf  qa/vk_detail_generate_probe.vert
b3bc59567b2a99638cbaeb918ef9e2014aef7dda440750a4b973b598dda2de5d  qa/vk_detail_generate_probe.frag
06ca460706e258fae65420d9166ab18ce5621331859a9d852d7f8c2ac40b5398  qa/vk_detail_generate_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_generate_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_generate_spirv.h").open("w") as f:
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
e345c72ef4ad01366168dd531d7f34032e04efd200816067f2df474ab7d7a4fa  frag.spv
7188a6a1aece6aedf65d0309409e6d03c88cadca20b226e4071deb037daa8149  vk_detail_generate_spirv.h
SUM
)
sha256sum qa/vk_detail_generate_probe.vert qa/vk_detail_generate_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_generate_spirv.h" | tee evidence/vdg-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_generate_probe.c -lvulkan -lm -o "$tmp/vdg"
(cd "$tmp"; sha256sum -c <<'SUM'
324fd749a35f110aa8b048652acfe9b26d091550d986b27e1def3e3b7dab3197  vdg
SUM
)
echo "VDG_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46983995577"
readelf -h "$tmp/vdg" | tee evidence/vdg-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdg-elf.txt
sha256sum qa/vk_detail_generate_probe.c "$tmp/vdg" | tee evidence/vdg-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdg
phase=guest
adb push "$tmp/vdg" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdg" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdg-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdg-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdg-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDG_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VDG_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
exact("VDG_TEX format=RGBA8_UNORM layers=3 mips=3 linear_blit=1 query=0 admitted=1")
exact("VDG_MANIFEST normal_bytes=252 stale_bytes=252 bad=0")
exact("VDG_RAW kind=generated upload_bytes=192 blits=2 texture_bytes=252 byte_delta=0,0,0 texel_delta=0,0,0 bad=0 guard_bad=0 input_bad=0")
exact("VDG_RAW kind=authored upload_bytes=252 blits=0 texture_bytes=252 byte_delta=0,0,0 texel_delta=0,0,0 bad=0 guard_bad=0 input_bad=0")
exact("VDG_RAW kind=stale_layer1 upload_bytes=252 blits=0 texture_bytes=252 byte_delta=0,16,3 texel_delta=0,4,1 bad=0 guard_bad=0 input_bad=0")
exact("VDG_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
cases=[
    ("generated",34,0,0,0,0,14,4,16),
    ("authored_chain",34,0,0,0,0,14,4,16),
    ("force_mip0",31,25,13,12,12,31,0,0),
    ("force_mip2",16,18,18,0,0,0,0,16),
    ("stale_layer1",18,16,16,0,0,14,4,0),
    ("stale_force0",31,25,13,12,12,31,0,0),
    ("wrong_layer",28,52,42,10,10,16,12,0),
    ("ignore_tint_alpha",46,32,12,0,20,14,16,16),
    ("restored",34,0,0,0,0,14,4,16),
]
for name,v,d,c,r,t,m0,m1,m2 in cases:
    exact(f"VDG_CASE name={name} pixels=64 visible={v} delta={d} coverage_delta={c} rgb_delta={r} tag_delta={t} mip0={m0} mip1={m1} mip2={m2} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
assert sum(x.startswith("VDG_CASE ") for x in lines)==9
exact("VDG_PASS cases=9 draws=9 submitted_instances=36 submitted_triangles=72 pixels=576 exact_words=2304 restored=64 texture_bytes=252")
print("VDG_CROSS_BACKEND_PASS reference_run=46983995577 cases=9 pixels=576 exact_words=2304 executable_identical=true")
print("VDG_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
