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
  echo "VFB_JOB_EXIT phase=$phase rc=$rc"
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
f5bc0cbce9ec7b974455bf639a879e062324ade7d54023204bc75e8e7bcb5241  qa/vk_reflection_fallback_probe.comp
9105aa78154f7e36005d253853fb59d61c3eb6b56b4b85e0d750f1254d0311b1  qa/vk_reflection_fallback_probe.c
SUM
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vk_reflection_fallback_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vk_reflection_fallback_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t hdr_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
6beca124191e8ebf926f2fd25aac67f05a5f00d6b5487b2abc14ce2d904dbaf3  bc.spv
b1571b719dfad34884fd93c3d48007e781beeb99c45cc96941046df11cdab85f  vk_reflection_fallback_spirv.h
SUM
)
sha256sum qa/vk_reflection_fallback_probe.comp "$tmp/bc.spv" "$tmp/vk_reflection_fallback_spirv.h" | tee evidence/vfb-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_reflection_fallback_probe.c -lvulkan -lm -o "$tmp/vfb"
(cd "$tmp"; sha256sum -c <<'SUM'
8679aa9dee28f234def45828a83ebffdfbeb003ae7f9576b95d824c67531fbdf  vfb
SUM
)
echo "VFB_IDENTITY_PASS source=2 spirv=1 header=1 executable=1 reference_run=46892230447"
readelf -h "$tmp/vfb" | tee evidence/vfb-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vfb-elf.txt
sha256sum qa/vk_reflection_fallback_probe.c "$tmp/vfb" | tee evidence/vfb-host-sha256.txt
remote=/data/local/tmp/raft-qa-vfb
phase=guest
adb push "$tmp/vfb" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vfb" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vfb-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vfb-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vfb-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VFB_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
names=("normal","ignore_availability","ignore_influence","force_fallback","projected_fallback","wrong_fallback_binding","restored")
for fmt,bpp in (("RGBA16F",8),("RGBA32F",16)):
    exact(f"VFB_CAP format={fmt} cube=1 query=0 admitted=1")
    for probe in range(2):
        end=total=0
        for face in range(6):
            for mip in range(3):
                w=4>>mip;size=w*w*bpp;offset=(end+15)//16*16
                end=offset+size+16;total+=size
                exact(f"VFB_UPLOAD format={fmt} probe={probe} layer={face} mip={mip} size={w}x{w} bytes={size} offset={offset}")
        assert total==126*bpp
        exact(f"VFB_RAW format={fmt} probe={probe} bytes={total} guard_bytes={end-total} bad=0 guard_bad=0")
    for mode,(name,n) in enumerate(zip(names,(0,18,24,24,19,42,0))):
        changed=(0,0,0,0,29,48,0)[mode]
        exact(f"VFB_BIND format={fmt} name={name} a=0 b={0 if mode==5 else 1}")
        pattern=rf"VFB_CASE format={fmt} name={name} pixels=48 raw_bad=0 mixed_bad=0 mapped_bad=0 separated={n} detected={n} raw_changed={changed} guard_bad=0 restoration_bad=0 max_micro=(\d+)"
        matches=[re.fullmatch(pattern,x) for x in lines if re.fullmatch(pattern,x)]
        assert len(matches)==1 and int(matches[0].group(1))<=2000,pattern
    exact(f"VFB_FORMAT_PASS format={fmt} probes=2 uploads=36 cases=7 pixels=336 restored=48")
assert sum(x.startswith("VFB_CASE ") for x in lines)==14
assert sum(x.startswith("VFB_BIND ") for x in lines)==14
assert sum(x.startswith("VFB_UPLOAD ") for x in lines)==72
assert sum(x.startswith("VFB_RAW ") for x in lines)==4
exact("VFB_PASS formats=2 probes=2 faces=6 mips=3 uploads=72 raw_bytes=6048 cases=14 pixels=672 sampled_vec4=1344 mixed_vec4=672 mapped_vec4=672 restored=96")
print("VFB_CROSS_BACKEND_PASS reference_run=46892230447 cases=14 pixels=672 raw_bytes=6048 executable_identical=true")
print("VFB_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
