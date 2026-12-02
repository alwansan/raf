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
  echo "VBL_JOB_EXIT phase=$phase rc=$rc"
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
aafe3e573278b9a652f203d75e422893c2e098de69fc22f84cf095ebb1284e07  qa/vk_reflection_blend_probe.comp
e134dcce02b231288e85572a04673559ebc0b623f30060184bf6d66dfa437155  qa/vk_reflection_blend_probe.c
SUM
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vk_reflection_blend_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vk_reflection_blend_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t hdr_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
3a49e1a26146633df835c07ab52b3dd7d56d9f2841d4c921fd52d31f3c3900c9  bc.spv
ecf8b66aee33a36cb11c222866a900071b39c3b9fc61783fef332808be50d6b7  vk_reflection_blend_spirv.h
SUM
)
sha256sum qa/vk_reflection_blend_probe.comp "$tmp/bc.spv" "$tmp/vk_reflection_blend_spirv.h" | tee evidence/vbl-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_reflection_blend_probe.c -lvulkan -lm -o "$tmp/vbl"
(cd "$tmp"; sha256sum -c <<'SUM'
8fe18ecc17a0dda1dfc77d73cee674a7360160791b8b531d0b7a4fd2a6a7d7da  vbl
SUM
)
echo "VBL_IDENTITY_PASS source=2 spirv=1 header=1 executable=1 reference_run=46887362210"
readelf -h "$tmp/vbl" | tee evidence/vbl-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vbl-elf.txt
sha256sum qa/vk_reflection_blend_probe.c "$tmp/vbl" | tee evidence/vbl-host-sha256.txt
remote=/data/local/tmp/raft-qa-vbl
phase=guest
adb push "$tmp/vbl" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vbl" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vbl-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vbl-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vbl-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VBL_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
names=("normal","reversed_weights","shared_projection","missing_normalization","blend_after_tone","swapped_bindings","restored")
for fmt,bpp in (("RGBA16F",8),("RGBA32F",16)):
    exact(f"VBL_CAP format={fmt} cube=1 query=0 admitted=1")
    for probe in range(2):
        end=total=0
        for face in range(6):
            for mip in range(3):
                w=4>>mip;size=w*w*bpp;offset=(end+15)//16*16
                end=offset+size+16;total+=size
                exact(f"VBL_UPLOAD format={fmt} probe={probe} layer={face} mip={mip} size={w}x{w} bytes={size} offset={offset}")
        assert total==126*bpp
        exact(f"VBL_RAW format={fmt} probe={probe} bytes={total} guard_bytes={end-total} bad=0 guard_bad=0")
    for mode,(name,n) in enumerate(zip(names,(0,48,15,48,29,48,0))):
        changed=(0,0,23,0,0,48,0)[mode]
        exact(f"VBL_BIND format={fmt} name={name} a={1 if mode==5 else 0} b={0 if mode==5 else 1}")
        pattern=rf"VBL_CASE format={fmt} name={name} pixels=48 raw_bad=0 mixed_bad=0 mapped_bad=0 separated={n} detected={n} raw_changed={changed} guard_bad=0 restoration_bad=0 max_micro=(\d+)"
        matches=[re.fullmatch(pattern,x) for x in lines if re.fullmatch(pattern,x)]
        assert len(matches)==1 and int(matches[0].group(1))<=2000,pattern
    exact(f"VBL_FORMAT_PASS format={fmt} probes=2 uploads=36 cases=7 pixels=336 restored=48")
assert sum(x.startswith("VBL_CASE ") for x in lines)==14
assert sum(x.startswith("VBL_BIND ") for x in lines)==14
assert sum(x.startswith("VBL_UPLOAD ") for x in lines)==72
assert sum(x.startswith("VBL_RAW ") for x in lines)==4
exact("VBL_PASS formats=2 probes=2 faces=6 mips=3 uploads=72 raw_bytes=6048 cases=14 pixels=672 sampled_vec4=1344 mixed_vec4=672 mapped_vec4=672 restored=96")
print("VBL_CROSS_BACKEND_PASS reference_run=46887362210 cases=14 pixels=672 raw_bytes=6048 executable_identical=true")
print("VBL_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
