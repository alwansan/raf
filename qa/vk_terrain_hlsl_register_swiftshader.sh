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
  echo "VTR_JOB_EXIT phase=$phase rc=$rc"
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
60c155db20f3b42c91cbd8199160e5a9be48947b6542117a5bed82fff1cfdb10  qa/vk_terrain_hlsl_register_probe.hlsl
229bb84aed78bcea39a456decc8d9cad55505f893b7bbcf51aca37fcc917db1d  qa/vk_terrain_hlsl_register_probe.c
SUM
for stage in vert frag; do
  macro=RAFT_VERTEX
  [[ "$stage" == vert ]] || macro=RAFT_FRAGMENT
  for variant in default retained; do
    options=()
    output="$tmp/$stage-default.spv"
    if [[ "$variant" == retained ]]; then options=(-Od); output="$tmp/$stage.spv"; fi
    glslangValidator -D -V --target-env vulkan1.1 -S "$stage" -e main "-D$macro=1" "${options[@]}" -o "$output" qa/vk_terrain_hlsl_register_probe.hlsl
    spirv-val --target-env vulkan1.1 "$output"
    spirv-dis "$output" -o "evidence/$(basename "$output" .spv).spvasm"
  done
done
python3 qa/vk_terrain_hlsl_register_swiftshader_validate.py layout evidence/vert-default.spvasm evidence/frag-default.spvasm evidence/vert.spvasm evidence/frag.spvasm | tee evidence/vtr-layout.txt
[[ $(cat evidence/vtr-layout.txt) == $'VTR_LAYOUT_PASS variants=2 blocks=8 offsets=8 unsigned_vector_types=8 bindings=8 pair_unique=4\nVTR_NEGATIVE_PASS host_only=1 set=0 first_binding=3 second_binding=3 collision_rejected=1' ]]
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_terrain_hlsl_register_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","hlsl_register_vertex_spv"),("frag","hlsl_register_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
1180d947ee99ddbaec7122955957c59e2e67879f2d560391ed2308f37b52bf11  vert.spv
7d6deb5becd90d5f8fb924bec5350cce3a515aa60371a732bd1f787ea4613bad  frag.spv
6ffe4041ffcaeff9df3a67f72cf58b519c1d39ca864b3ddb8e72172056beed43  vert-default.spv
ce909205338616ded65cbdb7a30b5fed8f13e29b90d06b32a0961e63e192eef9  frag-default.spv
a662046bea0ead78d4fbf7e8a1dbef889ac744608df97ed47cfe7ff2d6f114b3  vk_terrain_hlsl_register_spirv.h
SUM
)
sha256sum qa/vk_terrain_hlsl_register_probe.hlsl "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vert-default.spv" "$tmp/frag-default.spv" "$tmp/vk_terrain_hlsl_register_spirv.h" | tee evidence/vtr-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_hlsl_register_probe.c -lvulkan -lm -o "$tmp/vtr"
(cd "$tmp"; sha256sum -c <<'SUM'
6669f230d9676f988705f93b25846a8fe300b15808a4f078b382bbde340abde3  vtr
SUM
)
echo 'VTR_IDENTITY_PASS source=2 spirv=4 header=1 executable=1 reference_run=47054631790'
readelf -h "$tmp/vtr" | tee evidence/vtr-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vtr-elf.txt
sha256sum qa/vk_terrain_hlsl_register_probe.c "$tmp/vtr" | tee evidence/vtr-host-sha256.txt
remote=/data/local/tmp/raft-qa-vtr
phase=guest
adb push "$tmp/vtr" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vtr" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vtr-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vtr-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 qa/vk_terrain_hlsl_register_swiftshader_validate.py evidence/vtr-runtime.txt "qa/evidence/terrain_hlsl_register_47054631790.json" | tee evidence/vtr-validation.txt
echo 'VTR_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false'
phase=passed
