#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
mode=${1:?backend required}
[[ "$mode" == lavapipe || "$mode" == swiftshader ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "DXCLINK_JOB_EXIT phase=$phase rc=$rc"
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
bash qa/sdkmanager_retry.sh evidence/sdk-base "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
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
grep -iw "$mode" evidence/emulator-gpu-help.txt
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
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$mode" -accel on > evidence/emulator.log 2>&1 &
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
if ! command -v spirv-link >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null; then
  sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
  sudo apt-get install -y --no-install-recommends spirv-tools
fi
spirv-val --version | tee evidence/spirv-tools-version.txt
sha256sum -c <<'SUM'
ba15dca842cb9be9e7a4b35c50aa4a3bcdf61a3dd13cb165aceae3d6593dc4cf  qa/compute_entry_probe.c
80d23b4a2b8a3898054b85490fd3f45c79133e0e6a4533e3d5d94abdeb23a162  qa/compute_entry_validate.py
SUM
phase=dxc-download
url=https://github.com/microsoft/DirectXShaderCompiler/releases/download/v1.8.2505.1/linux_dxc_2025_07_14.x86_64.tar.gz
archive="$tmp/dxc.tar.gz"
curl --fail --location --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 20 --max-time 180 --output "$archive" "$url"
echo "f2213da1fc99dc8778c8823078e16ba97c7f80f86a1d4520ab1adf4b462bc48c  $archive" | sha256sum -c | tee evidence/dxc-archive-check.txt
mkdir "$tmp/dxc"
tar -xzf "$archive" --no-same-owner --no-same-permissions -C "$tmp/dxc"
export LD_LIBRARY_PATH="$tmp/dxc/lib:$tmp/dxc/lib64"
dxc="$tmp/dxc/bin/dxc"
"$dxc" --version | tee evidence/dxc-version.txt
phase=dxc-compile
src=qa/compute_register_guest_dxc_link.hlsl
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelA -Fo evidence/a.spv "$src"
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelB -Fo evidence/b.spv "$src"
python3 - "$src" evidence/duplicate-b.hlsl <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
assert s.count("void KernelA(")==s.count("void KernelB(")==1
a=s.replace("void KernelA(","void UnusedA(").replace("void KernelB(","void KernelA(")
assert a.replace("void KernelA(","void KernelB(").replace("void UnusedA(","void KernelA(")==s
Path(sys.argv[2]).write_text(a)
PY
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelA -Fo evidence/duplicate-b.spv evidence/duplicate-b.hlsl
unset LD_LIBRARY_PATH
for variant in a b duplicate-b; do spirv-val --target-env vulkan1.0 "evidence/$variant.spv"; done
phase=link
spirv-link --target-env vulkan1.0 evidence/a.spv evidence/b.spv -o evidence/linked.spv
spirv-val --target-env vulkan1.0 evidence/linked.spv
dup_rc=0
spirv-link --target-env vulkan1.0 evidence/a.spv evidence/duplicate-b.spv -o evidence/duplicate-linked.spv > evidence/duplicate-link.txt 2>&1 || dup_rc=$?
echo "$dup_rc" | tee evidence/duplicate-link-exit.txt
cat evidence/duplicate-link.txt
if [[ "$dup_rc" == 0 ]]; then
  val_rc=0
  spirv-val --target-env vulkan1.0 evidence/duplicate-linked.spv > evidence/duplicate-validator.txt 2>&1 || val_rc=$?
  echo "$val_rc" | tee evidence/duplicate-validator-exit.txt
fi
for module in evidence/*.spv; do spirv-dis --raw-id "$module" -o "$module.spvasm"; done
sha256sum evidence/*.spv | tee evidence/dxc-link-modules-sha256.txt
python3 -B qa/compute_register_guest_dxc_link.py structure evidence
cp evidence/linked.spv "$tmp/entry.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]);data=(p/"entry.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"compute_entry_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t entry_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/compute_entry_probe.c -lvulkan -o "$tmp/mec"
readelf -h "$tmp/mec" | tee evidence/mec-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/mec-elf.txt
sha256sum qa/compute_entry_probe.c qa/compute_entry_validate.py qa/compute_register_guest_dxc_link.{hlsl,py,sh} "$tmp/entry.spv" "$tmp/compute_entry_spirv.h" "$tmp/mec" | tee evidence/mec-sha256.txt
remote=/data/local/tmp/raft-qa-mec
phase=guest
adb push "$tmp/mec" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/mec" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/mec-executable.txt
[[ "$expected" == "$actual" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/mec-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 -B qa/compute_register_guest_dxc_link.py runtime evidence "$mode"
echo "DXCLINK_JOB_PASS host=x86_64 guest=x86_64 backend=$mode admission=false game=false phone=false"
phase=passed
