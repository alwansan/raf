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
  echo "BCW_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_chain_swizzle_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_chain_swizzle_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_chain_swizzle_probe.comp "$tmp/bc.spv" "$tmp/bc_chain_swizzle_spirv.h" | tee evidence/bcw-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_chain_swizzle_probe.c -lvulkan -o "$tmp/bcw"
readelf -h "$tmp/bcw" | tee evidence/bcw-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bcw-elf.txt
sha256sum qa/bc_chain_swizzle_probe.c "$tmp/bcw" | tee evidence/bcw-host-sha256.txt
remote=/data/local/tmp/raft-qa-bcw
phase=guest
adb push "$tmp/bcw" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bcw" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bcw-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bcw-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/bcw-runtime.txt").read_text().splitlines()
back=[x for x in lines if x.startswith("BCW_BACKEND device=")]
assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
def exact(s):assert lines.count(s)==1,s
maps=((0,1,2,3),(3,1,2,5),(0,1,2,5),(0,1,2,4),(5,5,5,5))
def mapping(p,k):return tuple((*p,0,255)[i] for i in maps[k])
def pixel(l,m,x,y):
    b=(y//4)*(((7>>m)+3)//4)+x//4
    red=(x+l+m)%2==0
    a=20+50*l+10*m+2*b if (x+y)%2 else 200-30*l-20*m-3*b
    return (255 if red else 0,0 if red else 255,0,a)
exact("BCW_CAP format=BC3 feature=1 query=0 admitted=1")
exact("BCW_LAYOUT images=1 views=5 sets=2 raw_bytes=192")
for k,mp in enumerate(maps):exact(f"BCW_VIEW id={k} selectors={','.join(map(str,mp))}")
for phase in ("initial","final"):exact(f"BCW_RAW chain=0 phase={phase} bytes=192 guard_bytes=112 bad=0 guard_bad=0 input_bad=0")
prev=[-1,-1]
writes=cases=samples=delta=cross=0
for phase,views,shader in [
    ("baseline",[0,0],[0,0]),
    ("ag_equivalent",[1,0],[0,1]),
    ("ag_double",[1,0],[1,1]),
    ("opaque_equivalent",[2,0],[0,2]),
    ("transparent_equivalent",[3,0],[0,3]),
    ("white_control",[4,0],[0,0]),
    ("restored",[0,0],[0,0])
]:
    n=sum(a!=b for a,b in zip(prev,views));prev=views[:];writes+=n
    exact(f"BCW_BIND phase={phase} views={','.join(map(str,views))} shader={','.join(map(str,shader))} writes={n} total_writes={writes}")
    phase_cross=0
    for l in range(2):
        for m in range(3):
            p=(7>>m)*(5>>m)
            ds=[0,0];cs=0
            for y in range(5>>m):
                for x in range(7>>m):
                    base=pixel(l,m,x,y)
                    v=[mapping(mapping(base,views[s]),shader[s]) for s in range(2)]
                    for s in range(2):ds[s]+=v[s]!=base
                    cs+=v[0]!=v[1]
            for s in range(2):
                exact(f"BCW_CASE phase={phase} slot={s} view={views[s]} shader={shader[s]} layer={l} mip={m} pixels={p} delta={ds[s]} cross_delta={cs if s else 0} bad=0 guard_bad=0")
                cases+=1;samples+=p;delta+=ds[s]
            phase_cross+=cs
    assert phase_cross==(84 if phase in ("ag_double","white_control") else 0)
    cross+=phase_cross
assert (cases,samples,delta,cross,writes)==(84,1176,756,168,7)
for marker,n in (("VIEW",5),("RAW",2),("BIND",7),("CASE",84)):
    assert sum(x.startswith("BCW_"+marker+" ") for x in lines)==n
exact("BCW_PASS phases=7 slots=2 dispatches=84 samples=1176 words=4704 delta=756 cross_delta=168 restored=168 raw_bytes=384 guard_bytes=224 views=5 image_writes=7")
print("BCW_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
