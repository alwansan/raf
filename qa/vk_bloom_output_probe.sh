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
  echo "VBO_JOB_EXIT phase=$phase rc=$rc"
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
sources=(qa/vk_bloom_probe.comp qa/bc_particle_raster.vert qa/vk_bloom_output_probe.frag qa/vk_bloom_output_probe.c)
for src in "${sources[@]}"; do test -s "$src"; done
sha256sum -c <<'SUM'
e06d3bcf9c298d8f6bee18da2f7a2583bb3f093dafd7a0b10121aa45f565818a  qa/vk_bloom_probe.comp
ca607f22d435b0d302aa80f5d53086110b195a727428653bdc3fd1514b118005  qa/bc_particle_raster.vert
SUM
for fmt in rgba16f rgba32f; do
  glslangValidator -V --target-env vulkan1.0 -S comp -DFMT="$fmt" -o "$tmp/bloom_$fmt.spv" "${sources[0]}"
  spirv-val --target-env vulkan1.0 "$tmp/bloom_$fmt.spv"
done
glslangValidator -V --target-env vulkan1.0 -S vert -o "$tmp/output_vert.spv" "${sources[1]}"
glslangValidator -V --target-env vulkan1.0 -S frag -o "$tmp/output_frag.spv" "${sources[2]}"
for stage in vert frag; do spirv-val --target-env vulkan1.0 "$tmp/output_$stage.spv"; done
(cd "$tmp"; sha256sum -c <<'SUM'
8437e21d77bb7f743fe3d971a74530e4fb354700334ba02f9a0371f6df2fc237  bloom_rgba16f.spv
f811a8b68d60cc971081c9933e5fc4bb0c7c0c7e9902aa0a8bd9b91e90fdaee7  bloom_rgba32f.spv
9302f1b4f15fb2f52d20a0ce5d4bb66fdd98f8c6e4dfc330c1da077ae6ede8e9  output_vert.spv
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_bloom_output_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("bloom_rgba16f","bloom_rgba32f","output_vert","output_frag"):
        data=(p/(name+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum "${sources[@]}" "$tmp/"*.spv "$tmp/vk_bloom_output_spirv.h" | tee evidence/vbo-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "${sources[3]}" -lvulkan -lm -o "$tmp/vbo"
readelf -h "$tmp/vbo" | tee evidence/vbo-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vbo-elf.txt
sha256sum "$tmp/vbo" | tee evidence/vbo-host-sha256.txt
remote=/data/local/tmp/raft-qa-vbo
phase=guest
adb push "$tmp/vbo" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vbo" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vbo-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 180s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vbo-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vbo-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VBO_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I) and backend[0].endswith("extended=1")
def exact(s):assert lines.count(s)==1,s
names=("normal","wrong_transfer","clamp_hdr","bloom_disabled","gamma_alpha","wrong_exposure","restored")
for src in ("rgba16f","rgba32f"):
    exact(f"VBO_CAP format={src} query=0 admitted=1 linear=1")
    exact(f"VBO_PRODUCER source={src} dispatches=3 images=3 reused=1")
    for dst in ("UNORM","SRGB"):
        exact(f"VBO_TARGET source={src} target={dst} color_attachment=1 transfer_src=1")
        for mode,(name,n) in enumerate(zip(names,(0,64,61,63,48,64,0))):
            pat=rf"VBO_CASE source={src} target={dst} name={name} pixels=64 expected_bad=0 separated={n} detected={n} alpha_bad=0 alpha_changed={48 if mode==4 else 0} guard_bad=0 restoration_bad=0 max_error=[012]"
            assert sum(bool(re.fullmatch(pat,x)) for x in lines)==1,pat
    pat=rf"VBO_PARITY source={src} pixels=64 bad=0 alpha_bad=0 max_error=[012]"
    assert sum(bool(re.fullmatch(pat,x)) for x in lines)==1,pat
    exact(f"VBO_FORMAT_PASS source={src} targets=2 cases=14 pixels=896 draws=14 dispatches=3 restored=128")
assert sum(x.startswith("VBO_CASE ") for x in lines)==28
assert sum(x.startswith("VBO_TARGET ") for x in lines)==4
exact("VBO_PASS source_formats=2 target_formats=2 cases=28 pixels=1792 draws=28 producer_dispatches=6 parity_pixels=128 restored=256 graphics=true")
print("VBO_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
