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
  echo "BCE_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_chain_edge_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_chain_edge_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_chain_edge_probe.comp "$tmp/bc.spv" "$tmp/bc_chain_edge_spirv.h" | tee evidence/bce-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_chain_edge_probe.c -lvulkan -o "$tmp/bce"
readelf -h "$tmp/bce" | tee evidence/bce-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bce-elf.txt
sha256sum qa/bc_chain_edge_probe.c "$tmp/bce" | tee evidence/bce-host-sha256.txt
remote=/data/local/tmp/raft-qa-bce
phase=guest
adb push "$tmp/bce" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bce" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bce-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bce-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/bce-runtime.txt").read_text().splitlines()
back=[x for x in lines if x.startswith("BCE_BACKEND device=")]
assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("BCE_QUEUE min_image_transfer_granularity=1,1,1")
exact("BCE_CAP format=BC3 feature=1 query=0 admitted=1")
exact("BCE_MANIFEST reference_bytes=192 layers=2 mips=3 target_layer=1 target_mip=0 blocks=4")
for slot,phase in [(0,"initial"),(1,"initial"),(0,"final")]:
    exact(f"BCE_RAW slot={slot} chain=0 phase={phase} bytes=192 guard_bytes=112 bad=0 guard_bad=0 input_bad=0")
mask=set()
previous=set()
cases=samples=delta=cross=patchbytes=0
for phase,patch in [
    ("baseline",None),("right_edge",(4,0,3,5,1)),("corner_inverse",(4,4,3,1,0)),
    ("interior",(0,0,4,4,1)),("restored",(0,0,7,4,0))
]:
    if patch:
        x,y,w,h,k=patch
        assert x%4==y%4==0 and x+w<=7 and y+h<=5
        assert (w%4==0 or x+w==7) and (h%4==0 or y+h==5)
        touched={2*b+a for b in range(y//4,(y+h+3)//4) for a in range(x//4,(x+w+3)//4)}
        n=16*len(touched)
        patchbytes+=n
        mask=mask|touched if k else mask-touched
        exact(f"BCE_PATCH phase={phase} offset={x},{y} extent={w},{h} layer=1 mip=0 bytes={n} touched_mask={sum(1<<b for b in touched)} resulting_mask={sum(1<<b for b in mask)} input_bad=0")
    # Each replaced block changes two endpoint bytes and four color index bytes.
    exact(f"BCE_CACHE phase={phase} bytes=192 guard_bytes=112 changed_mask={sum(1<<b for b in mask)} delta={6*len(mask)} previous_delta={6*len(previous^mask)} other_bad=0 bad=0 guard_bad=0")
    previous=mask.copy()
    changed=sum((2*(y//4)+x//4) in mask for y in range(5) for x in range(7))
    for l in range(2):
        for m in range(3):
            p=(7>>m)*(5>>m)
            for s in range(2):
                d=changed if s and l==1 and m==0 else 0
                exact(f"BCE_CASE phase={phase} slot={s} source={l} dest={l} mip={m} pixels={p} delta={d} cross_delta={d} bad=0 guard_bad=0")
                cases+=1;samples+=p;delta+=d;cross+=d
assert not mask
assert (cases,samples,delta,cross,patchbytes)==(60,840,55,55,96)
for marker,n in (("CASE",60),("RAW",3),("CACHE",5),("PATCH",4)):
    assert sum(x.startswith("BCE_"+marker+" ") for x in lines)==n
exact("BCE_PASS phases=5 slots=2 dispatches=60 samples=840 words=3360 delta=55 cross_delta=55 restored=168 raw_bytes=1536 guard_bytes=896 patch_calls=4 patch_bytes=96 patch_input_bytes=256")
print("BCE_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
