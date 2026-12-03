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
  echo "BCD_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_chain_dual_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_chain_dual_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_chain_dual_probe.comp "$tmp/bc.spv" "$tmp/bc_chain_dual_spirv.h" | tee evidence/bcd-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_chain_dual_probe.c -lvulkan -o "$tmp/bcd"
readelf -h "$tmp/bcd" | tee evidence/bcd-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bcd-elf.txt
sha256sum qa/bc_chain_dual_probe.c "$tmp/bcd" | tee evidence/bcd-host-sha256.txt
remote=/data/local/tmp/raft-qa-bcd
phase=guest
adb push "$tmp/bcd" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bcd" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bcd-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bcd-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/bcd-runtime.txt").read_text().splitlines()
back=[x for x in lines if x.startswith("BCD_BACKEND device=")]
assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("BCD_CAP format=BC3 feature=1 query=0 admitted=1")
exact("BCD_PREFLIGHT controls=8 accepted=2 rejected=6 mutation=0")
exact("BCD_MANIFEST chains=2 bytes_per_chain=192 shared_top_bytes=128 lower_bytes_per_chain=64")
exact("BCD_LAYOUT images=4 source_images=2 cache_images=2 sets=2 image_writes=2 selected_layer=0")
for k in range(2):
    for phase in ("initial","final"):
        exact(f"BCD_RAW chain={k} phase={phase} bytes=192 guard_bytes=112 bad=0 guard_bad=0 input_bad=0")
exact("BCD_GATE phase=rejected result=STALE writes=0")
exact("BCD_GATE phase=linked result=OK writes=2")
exact("BCD_GATE phase=restored result=OK writes=2")
exact("BCD_CONTROL phase=stale_control selected_cache=0 source=0")
exact("BCD_CONTROL phase=relinked selected_cache=0 source=2")
previous=[0,0]
regions=copied=cases=samples=delta=cross=0
for phase,route,mask in [
    ("baseline",[0,0],3),
    ("rejected",[0,0],0),
    ("linked",[2,2],3),
    ("stale_control",[0,2],1),
    ("relinked",[2,2],1),
    ("restored",[0,0],3)
]:
    n=(6 if phase=="baseline" else 2)*mask.bit_count()
    b=(192 if phase=="baseline" else 32)*mask.bit_count()
    regions+=n
    copied+=b
    exact(f"BCD_ROUTE phase={phase} source0={route[0]} source1={route[1]} regions={n} copied_bytes={b} cache_mask={mask} total_regions={regions} total_bytes={copied}")
    for s,id in enumerate(route):
        v=6 if id else 0
        pd=12 if id!=previous[s] else 0
        exact(f"BCD_CACHE phase={phase} slot={s} source0={id} source1=1 bytes=192 guard_bytes=112 layer0_delta=0,{v},{v} layer1_delta=0,0,0 previous_delta={pd} bad=0 guard_bad=0")
    previous=route[:]
    for l in range(2):
        for m in range(3):
            p=(7>>m)*(5>>m)
            for s,selected in enumerate(route):
                id=1 if l else selected
                d=p if not l and m and selected else 0
                x=p if s and not l and m and route[0]!=route[1] else 0
                exact(f"BCD_CASE phase={phase} slot={s} source={id} dest={l} mip={m} pixels={p} delta={d} cross_delta={x} bad=0 guard_bad=0")
                cases+=1
                samples+=p
                delta+=d
                cross+=x
assert (cases,samples,delta,cross,regions,copied)==(72,1008,35,7,24,576)
for marker,n in (("CASE",72),("RAW",4),("CACHE",12),("ROUTE",6),("GATE",3),("CONTROL",2)):
    assert sum(x.startswith("BCD_"+marker+" ") for x in lines)==n
exact("BCD_PASS phases=6 slots=2 dispatches=72 samples=1008 words=4032 delta=35 cross_delta=7 restored=168 source_raw=768 cache_raw=2304 guard_bytes=1792 copy_regions=24 copied_bytes=576 image_writes=2 rejected_writes=0")
print("BCD_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
