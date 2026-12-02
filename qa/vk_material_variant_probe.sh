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
  echo "VMV_JOB_EXIT phase=$phase rc=$rc"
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
# Reuse exact previously accepted fullscreen triangle vertex shader.
sha256sum -c <<'SUM'
ca607f22d435b0d302aa80f5d53086110b195a727428653bdc3fd1514b118005  qa/bc_particle_raster.vert
SUM
glslangValidator -V --target-env vulkan1.0 -S vert -o "$tmp/vert.spv" qa/bc_particle_raster.vert
glslangValidator -V --target-env vulkan1.0 -S frag -o "$tmp/frag.spv" qa/vk_material_variant_probe.frag
for stage in vert frag; do spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"; done
(cd "$tmp"; sha256sum -c <<'SUM'
9302f1b4f15fb2f52d20a0ce5d4bb66fdd98f8c6e4dfc330c1da077ae6ede8e9  vert.spv
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_material_variant_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","particle_vertex_spv"),("frag","material_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_particle_raster.vert qa/vk_material_variant_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_material_variant_spirv.h" | tee evidence/vmv-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_material_variant_probe.c -lvulkan -lm -o "$tmp/vmv"
readelf -h "$tmp/vmv" | tee evidence/vmv-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vmv-elf.txt
sha256sum qa/vk_material_variant_probe.c "$tmp/vmv" | tee evidence/vmv-host-sha256.txt
remote=/data/local/tmp/raft-qa-vmv
phase=guest
adb push "$tmp/vmv" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vmv" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vmv-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vmv-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vmv-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VMV_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
names=("normal","all_base","swapped_variants","bias_disabled","rebind_all","reverse_order","restored")
for fmt in ("RGBA8","BC3"):
    exact(f"VMV_CAP format={fmt} admitted=1")
    for l in range(2):
        for m in range(2):
            w=8>>m;n=w*w*4 if fmt=="RGBA8" else (w//4)**2*16
            exact(f"VMV_UPLOAD format={fmt} layer={l} mip={m} size={w}x{w} bytes={n}")
    pattern=rf"VMV_UBO format={fmt} align=(\d+) stride=(\d+) range=32 records=3 tint_offset=0 bias_offset=16"
    matches=[re.fullmatch(pattern,l) for l in lines if re.fullmatch(pattern,l)]
    assert len(matches)==1
    align,stride=map(int,matches[0].groups())
    assert 0<align<=65536 and stride==((32+align-1)//align)*align
    for k in range(2):exact(f"VMV_SET format={fmt} set={k} layer={k} mip=1 uniform_range=32")
    for k in range(4):exact(f"VMV_PIPELINE format={fmt} variant={k} spec3={k&1} spec7={0 if k&2 else 1} same_module=1 same_layout=1")
    for mode,(name,bad) in enumerate(zip(names,(0,8,16,16,0,0,0))):
        last=-1
        for draw in range(4):
            x=3-draw if mode==5 else draw
            record=x//2
            v=int(x in (1,2))
            v=0 if mode==1 else v^1 if mode==2 else v+2 if mode==3 else v
            rebound=int(mode==4 or last!=record)
            exact(f"VMV_DRAW format={fmt} name={name} draw={draw} column={x} variant={v} set={record} record={record} offset={record*stride} rebound={rebound}")
            last=record
        pat=rf"VMV_CASE format={fmt} name={name} pixels=16 expected_bad=0 baseline_bad={bad} guard_bad=0 restoration_bad=0 max_error=[01]"
        assert sum(bool(re.fullmatch(pat,x)) for x in lines)==1,pat
    exact(f"VMV_FORMAT_PASS format={fmt} cases=7 pixels=112 draws=28 pipelines=4 same_module=1")
assert sum(x.startswith("VMV_CASE ") for x in lines)==14
assert sum(x.startswith("VMV_DRAW ") for x in lines)==56
assert sum(x.startswith("VMV_PIPELINE ") for x in lines)==8
assert sum(x.startswith("VMV_UPLOAD ") for x in lines)==8
assert lines.count("VMV_RASTER_CAP format=rgba8 color_attachment=1")==2
exact("VMV_PASS formats=2 cases=14 pixels=224 draws=56 pipelines=8 variant_keys=4 compatible_layout=true")
print("VMV_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
