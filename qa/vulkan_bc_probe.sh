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
  echo "VKBC_JOB_EXIT phase=$phase rc=$rc"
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
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > evidence/emulator.log 2>&1 &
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vulkan_bc_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vulkan_bc_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t bc_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/vulkan_bc_probe.comp "$tmp/bc.spv" "$tmp/vulkan_bc_spirv.h" | tee evidence/vkbc-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vulkan_bc_probe.c -lvulkan -o "$tmp/vkbc"
readelf -h "$tmp/vkbc" | tee evidence/vkbc-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vkbc-elf.txt
sha256sum qa/vulkan_bc_probe.c "$tmp/vkbc" | tee evidence/vkbc-host-sha256.txt
remote=/data/local/tmp/raft-qa-vkbc
phase=guest
adb push "$tmp/vkbc" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vkbc" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vkbc-executable-sha256.txt
[[ "$actual" == "$expected" ]]
set +e
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vkbc-runtime.txt
statuses=("${PIPESTATUS[@]}")
set -e
adb shell rm -f "$remote"
[[ "${statuses[1]}" == 0 && "${statuses[2]}" == 0 ]]
guest_rc="${statuses[0]}"
export VKBC_GUEST_RC="$guest_rc"
phase=diagnostic-validation
python3 - <<'PY'
from pathlib import Path
import re,os
lines=Path("evidence/vkbc-runtime.txt").read_text().splitlines()
def exact(s):
    assert lines.count(s)==1,s
def unique(p):
    ms=[m for x in lines if (m:=re.fullmatch(p,x))]
    assert len(ms)==1,p
    return ms[0]
bc=int(unique(r"VKBC_FEATURE textureCompressionBC=([01])")[1])
def cap(name,feature):
    m=unique(rf"VKBC_CAP format={name} feature=([01]) sampled=([01]) transfer_dst=([01]) query=(0|-11) extent=([01]) admitted=([01])")
    f,s,t,r,e,a=map(int,m.groups())
    assert f==feature and (r==0 or e==0) and a==int(f and s and t and e and r==0)
    return a
assert cap("RGBA8",1)==1
a,b=cap("BC1_RGBA",bc),cap("BC3",bc)
routes=[("RGBA8",f,"rgba8",64) for f in ("BC1_ALPHA","BC1_OPAQUE","BC3_ALPHA")]
if a: routes += [("BC1_RGBA",f,"compressed",8) for f in ("BC1_ALPHA","BC1_OPAQUE")]
else: exact("VKBC_UNSUPPORTED format=BC1_RGBA no_compressed_execution=true")
if b: routes += [("BC3","BC3_ALPHA","compressed",16)]
else: exact("VKBC_UNSUPPORTED format=BC3 no_compressed_execution=true")
def expected(f,index):
    x,y=index%4,index//4
    if f=="BC1_ALPHA": return [(0,0,0,255),(255,0,0,255),(0,0,0,0),(255,0,0,255)][x]
    return (0 if x%2 else 255,255 if x%2 else 0,0,255 if f=="BC1_OPAQUE" else (64 if y%2 else 192))
rgba_pass=compressed_pass=failed=pixel_rows=0
for fmt,fixture,mode,size in routes:
    mismatch=False
    for n,rej in [("normal",0),("mirrored_x",16),("normalized_lod",0),("restored",0)]:
        m=unique(rf"VKBC_CASE format={fmt} fixture={fixture} mode={mode} name={n} bytes={size} pixels=16 expected_bad=(\d+) baseline_bad=(\d+) guard_bad=(\d+)")
        bad,baseline,guards=map(int,m.groups())
        assert 0<=bad<=16 and 0<=baseline<=16 and 0<=guards<=4
        mismatches={}
        pat=rf"VKBC_PIXEL format={fmt} fixture={fixture} name={n} index=(\d+) want=(\d+),(\d+),(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+)"
        for line in lines:
            m=re.fullmatch(pat,line)
            if not m: continue
            idx,*values=map(int,m.groups())
            assert 0<=idx<16 and idx not in mismatches
            want=tuple(values[:4]);got=tuple(values[4:])
            assert want==expected(fixture,idx//4*4+3-idx%4 if n=="mirrored_x" else idx) and got!=want
            mismatches[idx]=got
        assert len(mismatches)==bad
        pixel_rows+=bad
        actual_baseline_bad=0
        for idx in range(16):
            source=idx//4*4+3-idx%4 if n=="mirrored_x" else idx
            got=mismatches.get(idx,expected(fixture,source))
            actual_baseline_bad+=got!=expected(fixture,idx)
        assert actual_baseline_bad==baseline
        mismatch |= bad!=0 or baseline!=rej or guards!=0
    exact(f"VKBC_ROUTE format={fmt} fixture={fixture} result={'MISMATCH' if mismatch else 'PASS'}")
    failed+=int(mismatch)
    if not mismatch:
        if mode=="rgba8": rgba_pass+=1
        else: compressed_pass+=1
assert sum(x.startswith("VKBC_CASE ") for x in lines)==4*len(routes)
assert sum(x.startswith("VKBC_ROUTE ") for x in lines)==len(routes)
assert sum(x.startswith("VKBC_PIXEL ") for x in lines)==pixel_rows
exact(f"VKBC_COMPLETE rgba8_passed={rgba_pass} compressed_fixture_passed={compressed_pass} compressed_format_unsupported={2-a-b} mismatched_routes={failed}")
assert int(os.environ["VKBC_GUEST_RC"])==int(failed!=0)
print(f"VKBC_DIAGNOSTIC_COMPLETE rgba8={rgba_pass} compressed_fixtures={compressed_pass} unsupported_formats={2-a-b} mismatched_routes={failed}")
assert rgba_pass==3 and failed==0,"At least one admitted route mismatched; direct compressed support not accepted"
print(f"VKBC_JOB_PASS host=x86_64 guest=x86_64 rgba8=3 compressed_fixtures={compressed_pass} unsupported_formats={2-a-b} game=false phone=false")
PY
phase=passed
