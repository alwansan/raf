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
  echo "VTI_JOB_EXIT phase=$phase rc=$rc"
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
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null || ! command -v spirv-opt >/dev/null || ! command -v spirv-as >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
spirv-opt --help > evidence/spirv-opt-help.txt
for flag in --preserve-bindings --eliminate-dead-code-aggressive --remove-unused-interface-variables --inline-entry-points-exhaustive --eliminate-dead-functions --scalar-replacement --eliminate-local-single-block --eliminate-local-single-store; do
  grep -Fq -- "$flag" evidence/spirv-opt-help.txt
done
sha256sum -c <<'SUM'
2a8f71a9f5271108db7166b706a487420e371a9d8a7b524380a6e89152a158ef  qa/vk_terrain_hlsl_interface_probe.hlsl
dd933948fc21c46053a6ba87304f6188cfa6fb2674fd3ebdb5560516e03c9c78  qa/vk_terrain_hlsl_interface_probe.c
SUM
for stage in vert frag; do
  macro=RAFT_VERTEX
  [[ "$stage" == vert ]] || macro=RAFT_FRAGMENT
  echo "VTI_PHASE variant=retained stage=$stage phase=compile"
  glslangValidator -D -V --target-env vulkan1.1 -Od -S "$stage" -e main "-D$macro=1" -o "$tmp/$stage-retained.spv" qa/vk_terrain_hlsl_interface_probe.hlsl
  spirv-val --target-env vulkan1.1 "$tmp/$stage-retained.spv"
  spirv-dis "$tmp/$stage-retained.spv" -o "evidence/$stage-retained.spvasm"
  echo "VTI_PHASE variant=baseline_cleanup stage=$stage phase=optimize"
  spirv-opt --target-env=vulkan1.1 --preserve-bindings --eliminate-dead-code-aggressive --remove-unused-interface-variables "$tmp/$stage-retained.spv" -o "$tmp/$stage-baseline.spv"
  spirv-val --target-env vulkan1.1 "$tmp/$stage-baseline.spv"
  spirv-dis "$tmp/$stage-baseline.spv" -o "evidence/$stage-baseline.spvasm"
  echo "VTI_PHASE variant=inline_scalar_cleanup stage=$stage phase=optimize"
  spirv-opt --target-env=vulkan1.1 --preserve-bindings --inline-entry-points-exhaustive --eliminate-dead-functions --scalar-replacement=100 --eliminate-local-single-block --eliminate-local-single-store --eliminate-dead-code-aggressive --remove-unused-interface-variables "$tmp/$stage-retained.spv" -o "$tmp/$stage-inline.spv"
  spirv-val --target-env vulkan1.1 "$tmp/$stage-inline.spv"
  spirv-dis "$tmp/$stage-inline.spv" -o "evidence/$stage-inline.spvasm"
done
python3 qa/vk_terrain_hlsl_interface_probe_validate.py diagnose evidence/vert-retained.spvasm evidence/frag-retained.spvasm evidence/vert-baseline.spvasm evidence/frag-baseline.spvasm evidence/vert-inline.spvasm evidence/frag-inline.spvasm | tee evidence/vti-diagnosis.txt
python3 qa/vk_terrain_hlsl_interface_probe_validate.py selftest | tee evidence/vti-prune-tests.txt
python3 qa/vk_terrain_hlsl_interface_probe_validate.py trace-selftest | tee evidence/vti-trace-tests.txt
# Census both stages before candidate preparation so a vertex failure cannot hide fragment uses.
for stage in vert frag; do
  python3 qa/vk_terrain_hlsl_interface_probe_validate.py trace "$stage" "evidence/$stage-inline.spvasm" | tee "evidence/$stage-trace.txt"
done
# New exact typed struct-member proof; do not repeat the failed SSA sequence.
python3 qa/vk_terrain_hlsl_interface_probe_validate.py fold-selftest | tee evidence/vti-fold-tests.txt
for stage in vert frag; do
  echo "VTI_PHASE variant=typed_composite_fold stage=$stage phase=proof"
  python3 qa/vk_terrain_hlsl_interface_probe_validate.py fold "$stage" "evidence/$stage-inline.spvasm" "$tmp/$stage-folded.spvasm" | tee "evidence/$stage-fold.txt"
  spirv-as --target-env vulkan1.1 "$tmp/$stage-folded.spvasm" -o "$tmp/$stage.spv"
  spirv-val --target-env vulkan1.1 "$tmp/$stage.spv"
  spirv-dis "$tmp/$stage.spv" -o "evidence/$stage.spvasm"
done
python3 qa/vk_terrain_hlsl_interface_probe_validate.py layout evidence/vert-retained.spvasm evidence/frag-retained.spvasm evidence/vert.spvasm evidence/frag.spvasm | tee evidence/vti-layout.txt
for marker in 'VTI_LAYOUT_PASS retained_extra=2 removed_extra=2 required_locations=4 unchanged_registers=4 unchanged_offsets=4' 'VTI_NEGATIVE_PASS host_only=1 retained_extra_rejected=1'; do
  [[ $(grep -Fxc -- "$marker" evidence/vti-layout.txt) == 1 ]]
done
python3 qa/vk_terrain_hlsl_interface_swiftshader_validate.py proof "qa/evidence/terrain_hlsl_interface_47062701850.json" evidence/vert-fold.txt evidence/frag-fold.txt evidence/vti-prune-tests.txt evidence/vti-trace-tests.txt evidence/vti-fold-tests.txt
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_terrain_hlsl_interface_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","hlsl_interface_vertex_spv"),("frag","hlsl_interface_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
ade279867b562b51faa6391b57626c379e3ee805f680d338be5f893d1770082a  vert.spv
a9c3bf9b31fca716c3d95fe69dbc6a3b9f29fd16bf830dc837e7577270fb6169  frag.spv
62e0cf9c0d56961144846ec0f79895296cf25b9045b1885104a880661b8ec01f  vert-retained.spv
36447d82e09128936d8408f437384697d85628801839ef4670117001d87834f6  frag-retained.spv
62e0cf9c0d56961144846ec0f79895296cf25b9045b1885104a880661b8ec01f  vert-baseline.spv
36447d82e09128936d8408f437384697d85628801839ef4670117001d87834f6  frag-baseline.spv
8e92c2c15f6530d8ad242407310e0bfbfd196f8dd73b1dd7f4b785511662155a  vert-inline.spv
f359059788ec198da328a932cff7b22437ba09108a99f7049cf69a8f5bfe798a  frag-inline.spv
08de9e0b4e7eb594a15a91e6c12e1aaa34c9f29a358377fef66e4bf424d1eed5  vk_terrain_hlsl_interface_spirv.h
SUM
)
sha256sum qa/vk_terrain_hlsl_interface_probe.hlsl "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vert-retained.spv" "$tmp/frag-retained.spv" "$tmp/vert-baseline.spv" "$tmp/frag-baseline.spv" "$tmp/vert-inline.spv" "$tmp/frag-inline.spv" "$tmp/vk_terrain_hlsl_interface_spirv.h" | tee evidence/vti-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_hlsl_interface_probe.c -lvulkan -lm -o "$tmp/vti"
(cd "$tmp"; sha256sum -c <<'SUM'
79357a9b2e04a120555753a3a012fa996ccf695691021942ff50ccbeb0e199da  vti
SUM
)
echo 'VTI_IDENTITY_PASS source=2 spirv=8 header=1 executable=1 reference_run=47062701850'
readelf -h "$tmp/vti" | tee evidence/vti-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vti-elf.txt
sha256sum qa/vk_terrain_hlsl_interface_probe.c "$tmp/vti" | tee evidence/vti-host-sha256.txt
remote=/data/local/tmp/raft-qa-vti
phase=guest
adb push "$tmp/vti" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vti" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vti-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vti-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 qa/vk_terrain_hlsl_interface_swiftshader_validate.py evidence/vti-runtime.txt "qa/evidence/terrain_hlsl_interface_47062701850.json" | tee evidence/vti-validation.txt
echo 'VTI_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false'
phase=passed
