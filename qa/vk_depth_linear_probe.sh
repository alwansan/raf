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
  echo "VDL_JOB_EXIT phase=$phase rc=$rc"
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
grep -iw lavapipe evidence/emulator-gpu-help.txt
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
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > evidence/emulator.log 2>&1 &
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
for stage in vert frag comp; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_depth_linear_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_depth_linear_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","linear_vertex_spv"),("frag","linear_fragment_spv"),("comp","linear_compute_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/vk_depth_linear_probe.vert qa/vk_depth_linear_probe.frag qa/vk_depth_linear_probe.comp "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/comp.spv" "$tmp/vk_depth_linear_spirv.h" | tee evidence/vdl-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_depth_linear_probe.c -lvulkan -lm -o "$tmp/vdl"
readelf -h "$tmp/vdl" | tee evidence/vdl-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdl-elf.txt
sha256sum qa/vk_depth_linear_probe.c "$tmp/vdl" | tee evidence/vdl-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdl
phase=guest
adb push "$tmp/vdl" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdl" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdl-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdl-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdl-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDL_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
def pattern(p):assert sum(bool(re.fullmatch(p,x)) for x in lines)==1,p
cases=[("forward",0,0,8,8),("reversed",0,0,8,8),("wrong_convention",12,12,12,8),("wrong_far",16,12,12,12),("raw_gap",16,16,16,16),("wrong_water_depth",16,12,12,4),("restored",0,0,8,8)]
for fmt in ("D16","D32"):
    exact(f"VDL_CAP format={fmt} query=0 admitted=1")
    for label,cmp,clear in (("forward","LESS",1),("reversed","GREATER",0)):
        exact(f"VDL_DEPTH format={fmt} convention={label} draws=4 depth_test={cmp} clear={clear}")
    for name,bad,foam,active,partial in cases:
        pattern(rf"VDL_CASE format={fmt} name={name} pixels=16 expected_bad=0 derived_bad={bad} foam_bad={foam} active={active} partial={partial} guard_bad=0 max_error=[01]")
    for name in ("reversed","restored"):
        pattern(rf"VDL_PAIR format={fmt} name={name} pixels=16 derived_bad=0 max_error=[01]")
    exact(f"VDL_FORMAT_PASS format={fmt} cases=7 pixels=112 depth_images=2 pairs=2")
assert sum(x.startswith("VDL_CASE ") for x in lines)==14
assert sum(x.startswith("VDL_DEPTH ") for x in lines)==4
assert sum(x.startswith("VDL_PAIR ") for x in lines)==4
exact("VDL_PASS formats=2 cases=14 pixels=224 depth_images=4 pairs=4 perspective=true")
print("VDL_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
