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
  echo "BCJ_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_chain_generation_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_chain_generation_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_chain_generation_probe.comp "$tmp/bc.spv" "$tmp/bc_chain_generation_spirv.h" | tee evidence/bcj-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_chain_generation_probe.c -lvulkan -o "$tmp/bcj"
readelf -h "$tmp/bcj" | tee evidence/bcj-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bcj-elf.txt
sha256sum qa/bc_chain_generation_probe.c "$tmp/bcj" | tee evidence/bcj-host-sha256.txt
remote=/data/local/tmp/raft-qa-bcj
phase=guest
adb push "$tmp/bcj" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bcj" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bcj-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bcj-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/bcj-runtime.txt").read_text().splitlines()
back=[x for x in lines if x.startswith("BCJ_BACKEND device=")]
assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("BCJ_CAP format=BC3 feature=1 query=0 admitted=1")
exact("BCJ_MANIFEST chains=2 bytes_per_chain=192 shared_top_bytes=128 lower_bytes_per_chain=64")
for gen in range(3):
    for phase in ("initial","final"):
        exact(f"BCJ_RAW generation={gen} chain={int(gen==1)} phase={phase} bytes=192 guard_bytes=112 bad=0 guard_bad=0 input_bad=0")
active=-1
live=set()
bound=[-1,-1]
created=retired=blocked=updates=cases=samples=delta=0
for phase,g,route,retire in [
    ("baseline",0,[0,0],-1),
    ("published",1,[0,0],-1),
    ("refreshed_one",-1,[1,0],-1),
    ("refreshed_both",-1,[1,1],0),
    ("restore_published",2,[1,1],-1),
    ("restore_one",-1,[2,1],-1),
    ("restored",-1,[2,2],1)
]:
    if g>=0:
        assert g==active+1 and g not in live
        active=g;live.add(g);created+=1
        exact(f"BCJ_PUBLISH phase={phase} logical_id=17 generation={g} chain={int(g==1)} created={created}")
    assert all(x in live for x in route)
    n=sum(a!=b for a,b in zip(bound,route))
    bound=route[:];updates+=n
    stale=sum(x!=active for x in bound)
    exact(f"BCJ_BIND phase={phase} logical_id=17 registry={active} slot0={bound[0]} slot1={bound[1]} stale={stale} writes={n} total_writes={updates}")
    for slot,gen in enumerate(bound):
        kind=int(gen==1)
        for l in range(2):
            for m in range(3):
                p=(7>>m)*(5>>m);d=p if kind and m else 0
                exact(f"BCJ_CASE phase={phase} slot={slot} generation={gen} chain={kind} layer={l} mip={m} pixels={p} delta={d} bad=0 guard_bad=0")
                cases+=1;samples+=p;delta+=d
    old=active-1
    if old in live:
        refs=bound.count(old);allowed=int(refs==0)
        exact(f"BCJ_RETIRE phase={phase} generation={old} refs={refs} allowed={allowed}")
        assert bool(allowed)==(retire==old)
        if allowed:live.remove(old);retired+=1
        else:blocked+=1
assert live=={2} and bound==[2,2]
assert (created,retired,blocked,updates,cases,samples,delta)==(3,2,4,6,84,1176,84)
for marker,n in (("RAW",6),("PUBLISH",3),("BIND",7),("CASE",84),("RETIRE",6)):
    assert sum(x.startswith("BCJ_"+marker+" ") for x in lines)==n
# Require temporal order too: generation snapshot before publish, retirement
# decision after samples, and final snapshot after allowed retirement.
def position(prefix):
    match=[i for i,x in enumerate(lines) if x.startswith(prefix)]
    assert len(match)==1,prefix
    return match[0]
for gen,phase in ((0,"baseline"),(1,"published"),(2,"restore_published")):
    assert position(f"BCJ_RAW generation={gen} chain={int(gen==1)} phase=initial ") < position(f"BCJ_PUBLISH phase={phase} ")
for gen,phase in ((0,"refreshed_both"),(1,"restored")):
    assert position(f"BCJ_CASE phase={phase} slot=1 generation={gen+1} chain={int(gen+1==1)} layer=1 mip=2 ") < position(f"BCJ_RETIRE phase={phase} generation={gen} ") < position(f"BCJ_RAW generation={gen} chain={int(gen==1)} phase=final ")
exact("BCJ_PASS phases=7 slots=2 dispatches=84 samples=1176 words=4704 delta=84 restored=168 raw_bytes=1152 guard_bytes=672 created=3 retired=2 blocked_retire=4 image_writes=6 logical_id=17")
print("BCJ_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
