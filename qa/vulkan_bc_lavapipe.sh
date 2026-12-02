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
  echo "BCTR_LVP_EXIT phase=$phase rc=$rc"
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


phase=source-verification
sha256sum -c <<'SUM'
d02d9e0b242404d1dad87c7187a4fb589f8cbddc74d5f2a1ce7a88850cbef046  qa/vulkan_bc_transfer.c
5e0b9ed7ee3d46e7a6b1eda5a3fd4c4ec0ced24672cae3545c3772d40126b71e  qa/vulkan_bc_probe.comp
SUM
phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vulkan_bc_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vulkan_bc_transfer_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t bc_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/vulkan_bc_probe.comp "$tmp/bc.spv" "$tmp/vulkan_bc_transfer_spirv.h" | tee evidence/bctr-shaders.txt
sha256sum -c <<SUM
df3d1034aa5b744f4a193a4642cd30260aa5173389658d2fd40b64255167bb55  $tmp/bc.spv
92803880361459c43597e552aeae902ff475c71a240b60719c8fe2648fc034c8  $tmp/vulkan_bc_transfer_spirv.h
SUM
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vulkan_bc_transfer.c -lvulkan -o "$tmp/bctr"
readelf -h "$tmp/bctr" | tee evidence/bctr-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bctr-elf.txt
sha256sum qa/vulkan_bc_transfer.c "$tmp/bctr" | tee evidence/bctr-host-sha256.txt
remote=/data/local/tmp/raft-qa-bctr
phase=guest
adb push "$tmp/bctr" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bctr" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bctr-executable-sha256.txt
[[ "$actual" == "$expected" ]]
echo "BCTR_LVP_EXECUTABLE identical_swiftshader=$([[ "$expected" == 6d6753a0be1c777348d56d391f7e1a3119b0a1405e27877109df1c84f8109708 ]] && echo 1 || echo 0)"

set +e
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bctr-runtime.txt
statuses=("${PIPESTATUS[@]}")
set -e
adb shell rm -f "$remote"
[[ "${statuses[1]}" == 0 && "${statuses[2]}" == 0 ]]
guest_rc="${statuses[0]}"
export BCTR_GUEST_RC="$guest_rc"
phase=diagnostic-validation
python3 - <<'PY'
from pathlib import Path
import re,os
lines=Path("evidence/bctr-runtime.txt").read_text().splitlines()
backends=[x for x in lines if x.startswith("BCTR_BACKEND device=")]
assert len(backends)==1 and re.search(r"llvmpipe|lavapipe",backends[0],re.I) and not re.search(r"SwiftShader",backends[0],re.I),"Actual guest Vulkan device must identify Mesa lavapipe/llvmpipe, no fallback"
print("BCTR_LVP_BACKEND_CONFIRMED",backends[0])
def exact(s):
    assert lines.count(s)==1,s
def unique(p):
    ms=[m for x in lines if (m:=re.fullmatch(p,x))]
    assert len(ms)==1,p
    return ms[0]
bc=int(unique(r"BCTR_FEATURE textureCompressionBC=([01])")[1])
def expected(f,i):
    x,y=i%4,i//4
    if f=="BC1_ALPHA":return [(0,0,0,255),(255,0,0,255),(0,0,0,0),(255,0,0,255)][x]
    return (0 if x%2 else 255,255 if x%2 else 0,0,255 if f=="BC1_OPAQUE" else (64 if y%2 else 192))
literal={"BC1_ALPHA":bytes([0,0,0,248,116,116,116,116]),"BC1_OPAQUE":bytes([0,248,224,7,68,68,68,68]),"BC3_ALPHA":bytes([192,64,0,144,36,0,144,36,0,248,224,7,68,68,68,68])}
passed=failed=unsupported=byte_rows=pixel_rows=0
for fmt,fs in [("RGBA8",tuple(literal)),("BC1_RGBA",("BC1_ALPHA","BC1_OPAQUE")),("BC3",("BC3_ALPHA",))]:
    for route in ("split","roundtrip"):
        m=unique(rf"BCTR_CAP format={fmt} route={route} feature=([01]) sampled=([01]) dst=([01]) src=([01]) query=(0|-11) extent=([01]) admitted=([01])")
        f,s,d,t,r,e,a=map(int,m.groups())
        assert f==(1 if fmt=="RGBA8" else bc) and (r==0 or e==0)
        assert a==int(f and s and d and e and r==0 and (route=="split" or t))
        if not a:
            assert fmt!="RGBA8"
            exact(f"BCTR_UNSUPPORTED format={fmt} route={route}")
            unsupported+=1
            continue
        for fix in fs:
            bad=zero=0
            for i in range(16):
                got=tuple(map(int,unique(rf"BCTR_PIXEL format={fmt} fixture={fix} route={route} index={i} got=(\d+),(\d+),(\d+),(\d+)").groups()))
                bad+=got!=expected(fix,i);zero+=got==(0,0,0,0);pixel_rows+=1
            m=unique(rf"BCTR_SAMPLE format={fmt} fixture={fix} route={route} pixels=16 bad={bad} zeros={zero} guard_bad=(\d+)")
            g=int(m[1]);assert 0<=g<=4
            mismatch=bool(bad or g)
            if route=="roundtrip":
                data=bytes(n for i in range(16) for n in expected(fix,i)) if fmt=="RGBA8" else literal[fix]
                m=unique(rf"BCTR_BYTES format={fmt} fixture={fix} length={len(data)} bad=(\d+) guard_bad=(\d+) sent=([0-9a-f]+) got=([0-9a-f]+)")
                n,g,sent,got=m.groups();assert bytes.fromhex(sent)==data and len(got)==2*len(data)
                assert int(n)==sum(x!=y for x,y in zip(data,bytes.fromhex(got))) and 0<=int(g)<=16
                mismatch|=bool(int(n) or int(g));byte_rows+=1
            exact(f"BCTR_ROUTE format={fmt} fixture={fix} route={route} result={'MISMATCH' if mismatch else 'PASS'}")
            passed+=not mismatch;failed+=mismatch
assert sum(x.startswith("BCTR_PIXEL ") for x in lines)==pixel_rows
assert sum(x.startswith("BCTR_BYTES ") for x in lines)==byte_rows
assert sum(x.startswith("BCTR_SAMPLE ") for x in lines)==passed+failed
assert sum(x.startswith("BCTR_ROUTE ") for x in lines)==passed+failed
assert sum(x.startswith("BCTR_CAP ") for x in lines)==6
assert sum(x.startswith("BCTR_UNSUPPORTED ") for x in lines)==unsupported
exact(f"BCTR_COMPLETE passed={passed} mismatched={failed} unsupported_format_routes={unsupported}")
assert int(os.environ["BCTR_GUEST_RC"])==int(failed!=0)
print(f"BCTR_DIAGNOSTIC_COMPLETE passed={passed} mismatched={failed} unsupported_format_routes={unsupported}")
assert failed==0,"An admitted transfer or sample route mismatched"
print(f"BCTR_LVP_PASS host=x86_64 guest=x86_64 backend=lavapipe complete_bc={int(unsupported==0)} game=false phone=false")
PY
phase=passed
