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
  echo "VFC_JOB_EXIT phase=$phase rc=$rc"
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
# Separate fully supplied fragment-varying diagnostic. Preserve original strict
# cleaned-pair gate; only pair retained fragment with exact producer output.
sha256sum -c <<'SUM'
2a8f71a9f5271108db7166b706a487420e371a9d8a7b524380a6e89152a158ef  qa/vk_terrain_hlsl_interface_probe.hlsl
SUM
(cd "$tmp"; sha256sum -c <<'SUM'
ade279867b562b51faa6391b57626c379e3ee805f680d338be5f893d1770082a  vert.spv
a9c3bf9b31fca716c3d95fe69dbc6a3b9f29fd16bf830dc837e7577270fb6169  frag.spv
62e0cf9c0d56961144846ec0f79895296cf25b9045b1885104a880661b8ec01f  vert-retained.spv
36447d82e09128936d8408f437384697d85628801839ef4670117001d87834f6  frag-retained.spv
62e0cf9c0d56961144846ec0f79895296cf25b9045b1885104a880661b8ec01f  vert-baseline.spv
36447d82e09128936d8408f437384697d85628801839ef4670117001d87834f6  frag-baseline.spv
8e92c2c15f6530d8ad242407310e0bfbfd196f8dd73b1dd7f4b785511662155a  vert-inline.spv
f359059788ec198da328a932cff7b22437ba09108a99f7049cf69a8f5bfe798a  frag-inline.spv
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys
p=Path("qa/vk_terrain_hlsl_interface_probe.hlsl").read_text()
dst=Path(sys.argv[1])
old="struct Varyings {\n    float4 position : SV_Position;\n    [[vk::location(0)]] nointerpolation uint4 payload : TEXCOORD0;\n};"
new="struct Varyings {\n    float4 position : SV_Position;\n    [[vk::location(0)]] nointerpolation uint4 payload : TEXCOORD0;\n    [[vk::location(4)]] nointerpolation uint4 decoy : TEXCOORD4;\n};"
payload="o.payload=first+32u*second;"
assert p.count(old)==p.count(payload)==1
dst.joinpath("producer.hlsl").write_text(p.replace(old,new).replace(payload,payload+"\n    o.decoy=input.unusedMesh;"))
old="return ((uint(input.position.x)%2u)==0u)?input.payload:first+32u*second;"
assert p.count(old)==1
dst.joinpath("live-frag.hlsl").write_text(p.replace(old,"return ((uint(input.position.x)%2u)==0u)?input.payload:first+32u*second+input.unusedFragment;"))
PY
glslangValidator -D -V --target-env vulkan1.1 -Od -S vert -e main -DRAFT_VERTEX=1 -o "$tmp/vert-producer.spv" "$tmp/producer.hlsl"
glslangValidator -D -V --target-env vulkan1.1 -Od -S frag -e main -DRAFT_FRAGMENT=1 -o "$tmp/frag-live.spv" "$tmp/live-frag.hlsl"
for f in vert-producer frag-live; do
  spirv-val --target-env vulkan1.1 "$tmp/$f.spv"
  spirv-dis "$tmp/$f.spv" -o "evidence/$f.spvasm"
done
python3 qa/vk_terrain_hlsl_varying_validate.py layout evidence/vert.spvasm evidence/frag.spvasm evidence/vert-producer.spvasm evidence/frag-retained.spvasm evidence/frag-live.spvasm | tee evidence/vfv-layout.txt
python3 qa/vk_terrain_hlsl_varying_swiftshader_validate.py proof "qa/evidence/terrain_hlsl_varying_47068761787.json" evidence/vti-layout.txt evidence/vfv-layout.txt evidence/vert-fold.txt evidence/frag-fold.txt evidence/vti-prune-tests.txt evidence/vti-trace-tests.txt evidence/vti-fold-tests.txt

# The previous supplied producer and live fragment are pinned before generating
# the separate dual-attribute producer. No existing acceptance gate is changed.
(cd "$tmp"; sha256sum -c <<'SUM'
474e31afc26e9de8ccf48dfc34a60b70fb919fde60287fdd635db7fade8586ed  vert-producer.spv
ff0de95b71efa77d79988123f2aa68c01765557eb8848c518427e924446df959  frag-live.spv
565b576e0dd4c1a5da79b0277a2e7e2205c48baccd91bbce1da95d7fc6f2f628  producer.hlsl
108977a0789626587fef51919e137a372e6bdf0b4ff7736ae7dbccbf7d92935b  live-frag.hlsl
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.joinpath("producer.hlsl").read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('uint4 unusedMesh : TEXCOORD3; };','uint4 unusedMesh : TEXCOORD3; [[vk::location(5)]] uint4 fragmentDecoy : TEXCOORD5; };')
replace('o.payload=first+32u*second;','o.payload=first+32u*second+input.unusedMesh;')
replace('o.decoy=input.unusedMesh;','o.decoy=input.fragmentDecoy;')
p.joinpath("combined-vert.hlsl").write_text(s)
PY
glslangValidator -D -V --target-env vulkan1.1 -Od -S vert -e main -DRAFT_VERTEX=1 -o "$tmp/vert-combined.spv" "$tmp/combined-vert.hlsl"
spirv-val --target-env vulkan1.1 "$tmp/vert-combined.spv"
spirv-dis "$tmp/vert-combined.spv" -o evidence/vert-combined.spvasm
python3 qa/vk_terrain_hlsl_combined_validate.py layout evidence/vert.spvasm evidence/frag.spvasm evidence/vert-producer.spvasm evidence/vert-combined.spvasm evidence/frag-live.spvasm | tee evidence/vfc-layout.txt
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_terrain_hlsl_combined_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","hlsl_interface_vertex_spv"),("frag","hlsl_interface_fragment_spv"),("vert-combined","hlsl_combined_vertex_spv"),("frag-live","hlsl_live_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_hlsl_combined_probe.c -lvulkan -lm -o "$tmp/vfc"
sha256sum qa/vk_terrain_hlsl_interface_probe.hlsl qa/vk_terrain_hlsl_combined_probe.c "$tmp/combined-vert.hlsl" "$tmp/live-frag.hlsl" "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vert-combined.spv" "$tmp/frag-live.spv" "$tmp/vk_terrain_hlsl_combined_spirv.h" "$tmp/vfc" | tee evidence/vfc-sha256.txt
readelf -h "$tmp/vfc" | tee evidence/vfc-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vfc-elf.txt
# Require exact source, shader, generated header and ELF identities before guest.
sha256sum -c <<'SUM'
2a8f71a9f5271108db7166b706a487420e371a9d8a7b524380a6e89152a158ef  qa/vk_terrain_hlsl_interface_probe.hlsl
0d0151a93d05a3bba65993d45333235ccbbb9c8248962066448675f350526104  qa/vk_terrain_hlsl_combined_probe.c
SUM
(cd "$tmp"; sha256sum -c <<'SUM'
9771726c417e9618537ba85b8839fc1187ff8e8d20cb6c2e2426c5bd225f5ea9  combined-vert.hlsl
108977a0789626587fef51919e137a372e6bdf0b4ff7736ae7dbccbf7d92935b  live-frag.hlsl
ade279867b562b51faa6391b57626c379e3ee805f680d338be5f893d1770082a  vert.spv
a9c3bf9b31fca716c3d95fe69dbc6a3b9f29fd16bf830dc837e7577270fb6169  frag.spv
cfb0879a2fe7f7e9eeb5439d3d9ebdc242afac9704a1770e142f5480b77485ae  vert-combined.spv
ff0de95b71efa77d79988123f2aa68c01765557eb8848c518427e924446df959  frag-live.spv
9296973a2568d8ed444e95349928d29e36c5071e4e46c78beeae2092c6131a68  vk_terrain_hlsl_combined_spirv.h
029ae76e8fe4d016820b638fa16c47b6b5115a9c86d4f3873d1a65ec0f8a3622  vfc
SUM
)
echo 'VFC_IDENTITY_PASS source=4 spirv=4 header=1 executable=1 reference_run=47073507453'
remote=/data/local/tmp/raft-qa-vfc
phase=guest
adb push "$tmp/vfc" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vfc" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vfc-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vfc-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 qa/vk_terrain_hlsl_combined_swiftshader_validate.py run evidence/vfc-runtime.txt qa/evidence/terrain_hlsl_interface_47064207734.json qa/evidence/terrain_hlsl_attribute_47067181847.json qa/evidence/terrain_hlsl_varying_47070207122.json qa/evidence/terrain_hlsl_combined_47073507453.json | tee evidence/vfc-validation.txt
echo 'VFC_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false'
phase=passed
