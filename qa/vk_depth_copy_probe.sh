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
  echo "VDC_JOB_EXIT phase=$phase rc=$rc"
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


phase=shader-identity
sha256sum -c <<'SUM'
9a8ac7cc84b5f60339242ae8e1d4b7655ba580893417c985f026f7edb46e71a1  qa/vk_shadow_probe.vert
541d516ee8256204bab1e0c79188431f3ae33059bca5dd8f41d8317933a87200  qa/vk_shadow_probe.frag
852132df58ed466e2734016c52efcb6b0e0cb3f49e7d1299fdb9d03031600ec1  qa/vk_shadow_probe.comp
SUM
phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
for stage in vert frag comp; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_shadow_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_shadow_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","shadow_vertex_spv"),("frag","shadow_fragment_spv"),("comp","shadow_compute_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/vk_shadow_probe.vert qa/vk_shadow_probe.frag qa/vk_depth_copy_probe.comp "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/comp.spv" "$tmp/vk_shadow_spirv.h" | tee evidence/vdc-shaders.txt
(cd "$tmp"; sha256sum -c <<'SUM'
d6267c77440296f189c5768893822ad5fd12a49100f7a118934820f71eef394d  vert.spv
989a771cb21ad770c937f5d782393c3af46b06f74f2760d15c146e6fe9809744  frag.spv
f6489c1747d61445065a5fe57e32804eb057b11fb53be8e2252489839ddb8083  comp.spv
f059ff5b4104e680eb4c62b9d41f626d0131fd984009d97d87f771ec5af8d2f3  vk_shadow_spirv.h
SUM
)
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_depth_copy_probe.c -lvulkan -lm -o "$tmp/vdc"
readelf -h "$tmp/vdc" | tee evidence/vdc-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdc-elf.txt
sha256sum qa/vk_depth_copy_probe.c "$tmp/vdc" | tee evidence/vdc-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdc
phase=guest
adb push "$tmp/vdc" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdc" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdc-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vdc-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vdc-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VDC_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
def pattern(p):assert sum(bool(re.fullmatch(p,x)) for x in lines)==1,p
cases=[("source_before",0,4,0),("skipped_copy",16,0,0),("decoy_before",16,0,0),("full_copy",0,4,1),("source_changed",16,0,1),("independent_copy",0,4,1),("partial_copy",16,4,1),("wrong_rect",16,0,1),("wrong_source",16,0,1),("restored",0,4,1)]
copies=[("full_copy",0,4),("mutate_source",0,4),("restore_source",0,4),("reset_partial",0,4),("partial_copy",0,1),("reset_rect",0,4),("wrong_rect",2,2),("wrong_source",0,4),("restored",0,4)]
for fmt,bpp in (("D16",2),("D32",4)):
    exact(f"VDC_CAP format={fmt} query=0 admitted=1")
    for label,draws in (("source",2),("destination",1),("decoy",1)):
        exact(f"VDC_DEPTH format={fmt} image={label} draws={draws} depth_test=LESS")
    for label,sx,w in copies:
        exact(f"VDC_COPY format={fmt} name={label} sx={sx} dx=0 width={w} height=4")
    for name,bad,partial,parity in cases:
        pattern(rf"VDC_CASE format={fmt} name={name} pixels=16 expected_bad=0 baseline_bad={bad} pcf_manual_bad=0 partial={partial} guard_bad=0 max_error=[01]")
        exact(f"VDC_RAW format={fmt} name={name} bytes={16*bpp} depth_bad=0 parity_checked={parity} parity_bad=0 guard_bad=0")
    exact(f"VDC_FORMAT_PASS format={fmt} cases=10 pixels=160 raw_bytes={160*bpp} parity_bytes={112*bpp} copies=9 depth_images=3")
assert sum(x.startswith("VDC_CASE ") for x in lines)==20
assert sum(x.startswith("VDC_RAW ") for x in lines)==20
assert sum(x.startswith("VDC_COPY ") for x in lines)==18
assert sum(x.startswith("VDC_DEPTH ") for x in lines)==6
exact("VDC_PASS formats=2 cases=20 pixels=320 raw_bytes=960 parity_bytes=672 copies=18 independent=true")
print("VDC_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
