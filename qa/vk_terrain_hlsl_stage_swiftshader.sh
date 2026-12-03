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
  echo "VTH_JOB_EXIT phase=$phase rc=$rc"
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
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
sha256sum -c <<'SUM'
5c8dc7d6af16f20ccd14ba2d4616ab9851230c3ce1d7844b464db0db75a0651c  qa/vk_terrain_hlsl_stage_probe.hlsl
20b1b83459e10a6276ac8bfa5188e4d71a71986c3b72182c93e43e4f25e8460f  qa/vk_terrain_hlsl_stage_probe.c
SUM
for stage in vert frag; do
  macro=RAFT_VERTEX
  [[ "$stage" == vert ]] || macro=RAFT_FRAGMENT
  for variant in active unused; do
    options=()
    if [[ "$variant" == unused ]]; then options=(-DRAFT_UNUSED=1); fi
    output="$tmp/$stage.spv"
    if [[ "$variant" == unused ]]; then output="$tmp/$stage-unused.spv"; fi
    glslangValidator -D -V --target-env vulkan1.1 -S "$stage" -e main "-D$macro=1" "${options[@]}" -o "$output" qa/vk_terrain_hlsl_stage_probe.hlsl
    spirv-val --target-env vulkan1.1 "$output"
    spirv-dis "$output" -o "evidence/$(basename "$output" .spv).spvasm"
  done
done
python3 qa/vk_terrain_hlsl_stage_swiftshader_validate.py layout evidence/vert.spvasm evidence/frag.spvasm evidence/vert-unused.spvasm evidence/frag-unused.spvasm | tee evidence/vth-layout.txt
[[ $(cat evidence/vth-layout.txt) == 'VTH_LAYOUT_PASS active_blocks=2 offsets=4 bindings=2 location_checks=4 fragment_flat=1 unused_vertex_present=0 unused_fragment_present=0' ]]
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_terrain_hlsl_stage_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","hlsl_stage_vertex_spv"),("frag","hlsl_stage_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
108900f7b273dfb50c2a350ced22185b065955a97609c556264024e8bc3c78e6  vert.spv
6405dd47fb08b201753894758db1dadd2af0d84003713b22ae375d238808c0f0  frag.spv
490f6adc27ac5ef188dd11422720cdfb8a1cccafeed65f15f8036f42a317f2d5  vert-unused.spv
e525dc06a26188f6532963f76842b04dbc19b786ed574023521ebc69618a75ad  frag-unused.spv
0a7897933a6a0bef3e6d3f9a6652fe51d8833bbc5809c2c6a77a9750f5ef09ba  vk_terrain_hlsl_stage_spirv.h
SUM
)
sha256sum qa/vk_terrain_hlsl_stage_probe.hlsl "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vert-unused.spv" "$tmp/frag-unused.spv" "$tmp/vk_terrain_hlsl_stage_spirv.h" | tee evidence/vth-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_hlsl_stage_probe.c -lvulkan -lm -o "$tmp/vth"
(cd "$tmp"; sha256sum -c <<'SUM'
07de5eaa33e17231b365d0fda0c230038392c3b293dca15bf23c4b7dc42ee6e6  vth
SUM
)
echo 'VTH_IDENTITY_PASS source=2 spirv=4 header=1 executable=1 reference_run=47049308692'
readelf -h "$tmp/vth" | tee evidence/vth-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vth-elf.txt
sha256sum qa/vk_terrain_hlsl_stage_probe.c "$tmp/vth" | tee evidence/vth-host-sha256.txt
remote=/data/local/tmp/raft-qa-vth
phase=guest
adb push "$tmp/vth" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vth" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vth-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vth-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 qa/vk_terrain_hlsl_stage_swiftshader_validate.py evidence/vth-runtime.txt "qa/evidence/terrain_hlsl_stage_47049308692.json" | tee evidence/vth-validation.txt
echo 'VTH_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false'
phase=passed
