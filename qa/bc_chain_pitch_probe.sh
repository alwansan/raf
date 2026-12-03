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
  echo "BCP_JOB_EXIT phase=$phase rc=$rc"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/bc_chain_pitch_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_chain_pitch_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/bc_chain_pitch_probe.comp "$tmp/bc.spv" "$tmp/bc_chain_pitch_spirv.h" | tee evidence/bcp-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/bc_chain_pitch_probe.c -lvulkan -o "$tmp/bcp"
readelf -h "$tmp/bcp" | tee evidence/bcp-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bcp-elf.txt
sha256sum qa/bc_chain_pitch_probe.c "$tmp/bcp" | tee evidence/bcp-host-sha256.txt
remote=/data/local/tmp/raft-qa-bcp
phase=guest
adb push "$tmp/bcp" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bcp" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bcp-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bcp-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/bcp-runtime.txt").read_text().splitlines()
back=[x for x in lines if x.startswith("BCP_BACKEND device=")]
assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
def exact(s):assert lines.count(s)==1,s
def block(kind,l,m,b):
    a0,a1=200-30*l-20*m-3*b,20+50*l+10*m+2*b
    if kind and m:a0,a1=255-a0,255-a1
    a=sum(((i%4+i//4)&1)<<(3*i) for i in range(16))
    c=sum((((i%4+l+m)&1)^int(bool(kind and m)))<<(2*i) for i in range(16))
    return bytes((a0,a1))+a.to_bytes(6,"little")+bytes((0,248,224,7))+c.to_bytes(4,"little")
def layout(phase,reading):
    partial=phase!="baseline" and not reading
    fill=165 if reading else 109
    data=bytearray([fill]*1024)
    valid=set()
    end=16
    regs=[]
    config=((1,3,2),(2,2,3),(0,4,4)) if reading else ((2,4,2),(0,3,3),(1,2,3))
    direction="readback" if reading else "upload"
    for m,r,h in config:
        if partial and m==0:continue
        first,nl=(1,1) if partial else (0,2)
        bx,by=((7>>m)+3)//4,((5>>m)+3)//4
        off=end
        exact(f"BCP_REGION phase={phase} direction={direction} index={len(regs)} mip={m} layer={first} layers={nl} offset={off} row_length={4*r} image_height={4*h}")
        for l in range(nl):
            for y in range(by):
                for x in range(bx):
                    a=off+16*(l*r*h+y*r+x)
                    assert not valid.intersection(range(a,a+16))
                    valid.update(range(a,a+16))
                    data[a:a+16]=block(phase=="selected" and l+first==1,l+first,m,y*bx+x)
        regs.append((off,r,h,nl,bx,by))
        end+=16*r*h*nl+16
    wr=wl=0
    for off,r,h,nl,bx,by in regs:
        for l in range(nl):
            for y in range(by):
                for x in range(bx):
                    a=off+16*(l*r*h+y*r+x)
                    b=off+16*(l*r*h+y*bx+x)
                    c=off+16*(l*r*by+y*r+x)
                    wr+=sum(p!=q for p,q in zip(data[a:a+16],data[b:b+16]))
                    wl+=sum(p!=q for p,q in zip(data[a:a+16],data[c:c+16]))
    exact(f"BCP_LAYOUT phase={phase} direction={direction} bytes={end} payload={len(valid)} padding={end-len(valid)} wrong_row={wr} wrong_layer={wl}")
    if phase=="baseline":assert wr>0 and wl>0
    return len(regs),len(valid),end
exact("BCP_CAP format=BC3 feature=1 query=0 admitted=1")
exact("BCP_MANIFEST chains=2 bytes_per_chain=192 shared_top_bytes=128 lower_bytes_per_chain=64")
for p in ("initial","final"):exact(f"BCP_RAW chain=0 phase={p} bytes=192 guard_bytes=112 bad=0 guard_bad=0 input_bad=0")
cases=samples=delta=cross=upreg=rdreg=upbytes=upsize=rdpad=0
for phase in ("baseline","selected","restored"):
    u,p,sz=layout(phase,False)
    r,q,rz=layout(phase,True)
    upreg+=u;rdreg+=r;upbytes+=p;upsize+=sz;rdpad+=rz-q
    exact(f"BCP_RAW_PITCH phase={phase} upload_regions={u} read_regions={r} upload_payload={p} read_payload={q} bad=0 padding_bad=0 input_bad=0")
    for l in range(2):
        for m in range(3):
            n=(7>>m)*(5>>m)
            for s in range(2):
                changed=phase=="selected" and s==1 and l==1
                id=l+2*changed
                d=n if changed and m else 0
                exact(f"BCP_CASE phase={phase} slot={s} source={id} dest={l} mip={m} pixels={n} delta={d} cross_delta={d} bad=0 guard_bad=0")
                cases+=1;samples+=n;delta+=d;cross+=d
assert (cases,samples,delta,cross,upreg,rdreg,upbytes,rdpad,upsize)==(36,504,7,7,7,9,256,2304,1344)
for marker,n in (("CASE",36),("RAW",2),("RAW_PITCH",3),("LAYOUT",6),("REGION",16)):
    assert sum(x.startswith("BCP_"+marker+" ") for x in lines)==n
exact("BCP_PASS phases=3 slots=2 dispatches=36 samples=504 words=2016 delta=7 cross_delta=7 restored=168 reference_raw=384 pitched_raw=576 upload_payload=256 upload_regions=7 read_regions=9 padding_read=2304 input_bytes=1344")
print("BCP_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
