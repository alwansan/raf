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
  echo "BC_JOB_EXIT phase=$phase rc=$rc"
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
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie qa/compressed_mip_probe.c -lEGL -lGLESv3 -o "$tmp/bc_probe"
readelf -h "$tmp/bc_probe" | tee evidence/bc-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/bc-elf.txt
sha256sum qa/compressed_mip_probe.c "$tmp/bc_probe" | tee evidence/bc-host-sha256.txt
remote=/data/local/tmp/raft-qa-bc-probe
phase=guest
adb push "$tmp/bc_probe" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/bc_probe" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/bc-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 90s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/bc-runtime.txt
adb shell rm -f "$remote"

python3 - <<'PY'
from pathlib import Path
lines=Path("evidence/bc-runtime.txt").read_text().splitlines()
def exact(s):
    assert lines.count(s)==1, s
passed=0
for fmt,sw,wrong,bs in [("DXT1",20,6,8),("DXT5",35,6,16)]:
    yes=lines.count(f"BC_SUPPORT format={fmt} reported=1")
    no=lines.count(f"BC_SUPPORT format={fmt} reported=0")
    assert yes+no==1
    for mode in (["rgba8","compressed"] if yes else ["rgba8"]):
        for case,t,src,n,rejected in [("normal",0,0,35,0),("normal",1,1,6,0),("normal",2,2,1,0),("swapped_blocks",0,0,35,sw),("wrong_mip",1,0,6,wrong),("restored",0,0,35,0)]:
            exact(f"BC_CASE format={fmt} mode={mode} name={case} target={t} source={src} pixels={n} expected_bad=0 baseline_bad={rejected}")
        exact(f"BC_PASS format={fmt} mode={mode} normal=42 swapped_rejected={sw} wrong_mip_rejected={wrong} restored=35")
    if yes:
        for swap in (0,1):
            for level,w,h,blocks in [(0,7,5,4),(1,3,2,1),(2,1,1,1)]:
                exact(f"BC_UPLOAD format={fmt} swapped={swap} level={level} width={w} height={h} bytes={blocks*bs}")
        assert not any(x.startswith(f"BC_UNSUPPORTED format={fmt} ") for x in lines)
        passed+=1
    else:
        exact(f"BC_UNSUPPORTED format={fmt} no_compressed_execution=true")
        assert not any(x.startswith(f"BC_UPLOAD format={fmt} ") or x.startswith(f"BC_PASS format={fmt} mode=compressed") for x in lines)
exact(f"BC_COMPLETE rgba8_passed=2 compressed_passed={passed} compressed_unsupported={2-passed}")
print(f"BC_JOB_PASS host=x86_64 guest=x86_64 rgba8=2 compressed={passed} unsupported={2-passed} game=false phone=false")
PY
phase=passed
