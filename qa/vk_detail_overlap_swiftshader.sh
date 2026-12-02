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
  echo "VDO_JOB_EXIT phase=$phase rc=$rc"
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
dfe23b0f5affea012f7128127a04933e529019f05113470d9b38f6886186b7b8  qa/vk_detail_overlap_probe.vert
b60b76d07f528459fb0c7cdc3e89519d6d1bc552c5eef36c10b1b3fbc11ccf78  qa/vk_detail_overlap_probe.frag
60bfae9454201997d074992590e0393c2683f966da2ca0d894dc68dbc099cbaf  qa/vk_detail_overlap_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_overlap_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_overlap_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","grid_vertex_spv"),("frag","grid_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
9c099c38b0130d4ef7e06eb4af50ec0dece3eb478d58a40a826a4e86dcd4a1fd  vert.spv
2f1299404faa2e093ba4033dd723b9c0ce3474e94ca0cf1e285c08ea08b5131e  frag.spv
077ce78b327b077416cb3c9499d3eca0ba741d63afbe558bfe91be63e445e6df  vk_detail_overlap_spirv.h
SUM
)
sha256sum qa/vk_detail_overlap_probe.vert qa/vk_detail_overlap_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_overlap_spirv.h" | tee evidence/vdo-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_overlap_probe.c -lvulkan -lm -o "$tmp/vdo"
(cd "$tmp"; sha256sum -c <<'SUM'
aa7e771ddf34f326f6877ec79ccbbd3211ebc62d29711f5483759470e7321dd7  vdo
SUM
)
echo "VDO_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46960456571"
readelf -h "$tmp/vdo" | tee evidence/vdo-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdo-elf.txt
sha256sum qa/vk_detail_overlap_probe.c "$tmp/vdo" | tee evidence/vdo-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdo
phase=guest
adb push "$tmp/vdo" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdo" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdo-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdo-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdo-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDO_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VDO_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
exact("VDO_TEX format=RGBA8_UINT layers=3 query=0 admitted=1")
exact("VDO_RAW texture_bytes=192 guard_bytes=32 bad=0")
exact("VDO_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
exact("VDO_DEPTH format=D32_SFLOAT query=0 admitted=1")
cases=[
    ("normal",32,17,15,0,0,0),
    ("reverse_order",32,17,15,0,0,0),
    ("no_depth_test",32,0,32,17,32,32),
    ("no_depth_write",32,0,32,17,32,32),
    ("ignore_discard",32,32,0,15,15,15),
    ("strict_cutoff",32,14,18,3,3,3),
    ("swap_depth",32,0,32,17,15,32),
    ("restored",32,17,15,0,0,0),
]
for name,v,n,f,c,d,t in cases:
    exact(f"VDO_CASE name={name} pixels=64 visible={v} near={n} far={f} color_delta={c} depth_delta={d} delta={t} bad=0 depth_bad=0 guard_bad=0 input_bad=0 restored_bad=0")
assert sum(x.startswith("VDO_CASE ") for x in lines)==8
exact("VDO_PASS cases=8 draws=32 submitted_instances=32 submitted_triangles=64 pixels=512 exact_words=2560 restored=64 order_invariant=64 texture_bytes=192")
print("VDO_CROSS_BACKEND_PASS reference_run=46960456571 cases=8 pixels=512 exact_words=2560 executable_identical=true")
print("VDO_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
