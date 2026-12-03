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
  echo "BCZ_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_chain_color_route_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_chain_color_route_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_chain_color_route_probe.comp "$tmp/bc.spv" "$tmp/bc_chain_color_route_spirv.h" | tee evidence/bcz-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_chain_color_route_probe.c -lvulkan -lm -o "$tmp/bcz"
readelf -h "$tmp/bcz" | tee evidence/bcz-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bcz-elf.txt
sha256sum qa/bc_chain_color_route_probe.c "$tmp/bcz" | tee evidence/bcz-host-sha256.txt
remote=/data/local/tmp/raft-qa-bcz
phase=guest
adb push "$tmp/bcz" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bcz" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bcz-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bcz-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re,math
lines=Path("evidence/bcz-runtime.txt").read_text().splitlines()
back=[x for x in lines if x.startswith("BCZ_BACKEND device=")]
assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
def exact(s):assert lines.count(s)==1,s
def prefix(s):
    rows=[x for x in lines if x.startswith(s)]
    assert len(rows)==1,s
    return rows[0]
formats=("BC3_UNORM","BC3_SRGB")
for fmt in formats:
    for mutable in (0,1):
        exact(f"BCZ_CAP format={fmt} mutable={mutable} feature=1 query=0 admitted=1")
block=bytes((192,64))+sum(((i//4)%2)<<(3*i) for i in range(16)).to_bytes(6,"little")+bytes.fromhex("863179ce")+sum((i%2)<<(2*i) for i in range(16)).to_bytes(4,"little")
def expected(fmt,mode,i):
    x,y=i%4,i//4
    v=[0.0]*4
    for dy in range(mode+1):
        for dx in range(mode+1):
            xx,yy=min(x+dx,3),min(y+dy,3)
            c=(0x3186,0xce79)[xx%2]
            r,g,b=(c>>11)&31,(c>>5)&63,c&31
            p=((r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),64 if yy%2 else 192)
            for k,a in enumerate(p):
                a=a/255.0
                if fmt and k<3:a=a/12.92 if a<=0.04045 else ((a+0.055)/1.055)**2.4
                v[k]+=a/((mode+1)**2)
    return [math.floor(a*255+0.5) for a in v]
def swap(v):return [v[3],v[1],v[2],v[0]]
for phase in ("initial","final"):
    exact(f"BCZ_RAW image=shared phase={phase} bytes=16 guard_bytes=32 bad=0 guard_bad=0 input_bad=0 payload={block.hex()}")
exact("BCZ_LAYOUT images=1 mutable_images=1 views=4")
for f in formats:
    for s in range(2):exact(f"BCZ_VIEW format={f} swap={s}")
ref={}
cases=pairs=restored=wrong_total=writes=0
bound=None
for phase,fmt,vs,ss in [
    ("u_identity",0,0,0),
    ("u_view_swap",0,1,0),
    ("u_shader_swap",0,0,1),
    ("s_identity",1,0,0),
    ("s_view_swap",1,1,0),
    ("s_shader_swap",1,0,1),
    ("s_double_swap",1,1,1),
    ("u_restored",0,0,0)
]:
    changed=int(bound!=(fmt,vs));writes+=changed;bound=(fmt,vs)
    exact(f"BCZ_BIND phase={phase} format={formats[fmt]} view_swap={vs} shader_swap={ss} writes={changed} total_writes={writes}")
    for mode in range(2):
        wrong=16 if fmt and (vs^ss) and mode==0 else 0
        p=f"BCZ_CASE phase={phase} mode={mode} pixels=16 ideal_bad=0 exact_bad=0 alpha_route_bad=0 wrong_order={wrong} guard_bad=0 max_error="
        row=prefix(p)
        match=re.fullmatch(r"([0-2]) values=([a-f0-9]{128})",row[len(p):])
        assert match,row
        values=bytes.fromhex(match[2]);maxerr=0;rejects=0
        for i in range(16):
            a=values[4*i:4*i+4];want=expected(fmt,mode,i)
            if vs^ss:want=swap(want)
            maxerr=max(maxerr,max(abs(x-y) for x,y in zip(a,want)))
            ac=0 if vs^ss else 3
            assert a[ac]==want[ac]
            if wrong:
                v=expected(0,0,i)[3]/255.0
                bad=math.floor((v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4)*255+0.5)
                rejects+=abs(a[0]-bad)>2
            if phase not in ("u_identity","s_identity"):
                v=list(ref[(fmt,mode)][4*i:4*i+4])
                assert list(a)==(swap(v) if vs^ss else v)
        assert rejects==wrong and maxerr==int(match[1])
        if phase in ("u_identity","s_identity"):ref[(fmt,mode)]=values
        else:pairs+=16
        if phase=="u_restored":restored+=16
        wrong_total+=wrong;cases+=1
assert (cases,pairs,restored,wrong_total,writes)==(16,192,32,32,8)
for marker,n in (("CAP",4),("RAW",2),("VIEW",4),("BIND",8),("CASE",16)):
    assert sum(x.startswith("BCZ_"+marker+" ") for x in lines)==n
exact("BCZ_PASS images=1 views=4 cases=16 pixels=256 words=1024 exact_route_pixels=192 restored=32 wrong_order_rejected=32 raw_bytes=32 guard_bytes=64 image_writes=8 ideal_tolerance=2")
print("BCZ_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
