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
  echo "VCC_JOB_EXIT phase=$phase rc=$rc"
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
f9205fa1d00293acbaf0a7649791c5b8fbe560f942937ac610ebbd37c3a6dcb1  qa/vk_cube_capture_probe.vert
29cb95f5512e23c2937e4821dfed2e744125fc14625232d6b8b4181ebca31e56  qa/vk_cube_capture_probe.frag
0da3657b6ad346632e918851b69238468d09f96559d50b51b8443f82971d9aae  qa/vk_cube_capture_probe.comp
d9f6c47bd510f7d8283c73a72583c57ccf9db02cdaaa381714773756ccf5841a  qa/vk_cube_capture_probe.c
SUM
for stage in vert frag comp; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_cube_capture_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_cube_capture_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","capture_vertex_spv"),("frag","capture_fragment_spv"),("comp","capture_compute_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
152febf4ebe82a8a6ab5fb631377e5133f162a20fe447cfa3a0923b49766a3b1  vert.spv
55e3e30113339722186e1e962b30f5da1f4f92bc178d044e6ddccb6d5122fecf  frag.spv
1d3352b64dfac513ce38f42cdaba95905ba921d79c1e597d201b73759a922989  comp.spv
cdc32d6b03c3d3c8b4bc6fa337f66b3fdc67646c66a0cf94eb51366f427eb951  vk_cube_capture_spirv.h
SUM
)
sha256sum qa/vk_cube_capture_probe.vert qa/vk_cube_capture_probe.frag qa/vk_cube_capture_probe.comp "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/comp.spv" "$tmp/vk_cube_capture_spirv.h" | tee evidence/vcc-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_cube_capture_probe.c -lvulkan -lm -o "$tmp/vcc"
(cd "$tmp"; sha256sum -c <<'SUM'
bead7b5d96b1b83b7d7129bdcd621d76d53bb57ba640cdaf25e9419cc33cfdbf  vcc
SUM
)
echo "VCC_IDENTITY_PASS source=4 spirv=3 header=1 executable=1 reference_run=46899697994"
readelf -h "$tmp/vcc" | tee evidence/vcc-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vcc-elf.txt
sha256sum qa/vk_cube_capture_probe.c "$tmp/vcc" | tee evidence/vcc-host-sha256.txt
remote=/data/local/tmp/raft-qa-vcc
phase=guest
adb push "$tmp/vcc" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vcc" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vcc-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vcc-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vcc-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VCC_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VCC_CAP format=RGBA8_UINT cube=1 query=0 admitted=1")
cases=[
    ("normal",6,18,18,0,0),
    ("zero",6,0,0,18,18),
    ("all",6,96,96,78,78),
    ("truncate16",6,11,11,7,7),
    ("swap_face_pairs",6,18,18,96,96),
    ("mirror_sample",6,18,18,0,34),
    ("baseline_again",6,18,18,0,0),
    ("partial_face2",1,16,29,11,11),
    ("restored",6,18,18,0,0),
]
for name,faces,draws,visible,raw_delta,sample_delta in cases:
    exact(f"VCC_CASE name={name} faces={faces} draws={draws} pixels=96 visible={visible} raw_delta={raw_delta} sample_delta={sample_delta} raw_bad=0 sample_bad=0 guard_bad=0 restored_bad=0 partial_bad=0")
assert sum(x.startswith("VCC_CASE ") for x in lines)==9
exact("VCC_PASS cases=9 rendered_faces=49 draws=213 raw_pixels=864 sampled_pixels=864 restored_positions=192 partial_untouched=80")
print("VCC_CROSS_BACKEND_PASS reference_run=46899697994 cases=9 raw_pixels=864 sampled_pixels=864 executable_identical=true")
print("VCC_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
