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
  echo "MSA_JOB_EXIT phase=$phase rc=$rc"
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
sha256sum -c <<'SUM'
ba15dca842cb9be9e7a4b35c50aa4a3bcdf61a3dd13cb165aceae3d6593dc4cf  qa/compute_entry_probe.c
6c238a9f88b8365adf78316fae67af40839068e543b2373c2b79e079eb92a338  qa/compute_entry_probe.spvasm
80d23b4a2b8a3898054b85490fd3f45c79133e0e6a4533e3d5d94abdeb23a162  qa/compute_entry_validate.py
729e7a6114369c360037cf0ece566223454f67c34513457dbb718cc9f1be804a  qa/compute_same_name_generate.py
7e832292437c9098953799ca0c05b52e90b4329a16a6314cda07bc3309176eca  qa/compute_same_name_validate.py
SUM
test "$(git hash-object qa/evidence/compute_entry_47115043921.json)" = 87a961149d3ea115eb59160eb93c306cfd7bcfd3
python3 qa/compute_same_name_aba_generate.py "$tmp"
if ! command -v spirv-as >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends spirv-tools
fi
for module in a b; do
  spirv-as --target-env vulkan1.0 "$tmp/module_$module.spvasm" -o "$tmp/module_$module.spv"
  spirv-val --target-env vulkan1.0 "$tmp/module_$module.spv"
  spirv-dis "$tmp/module_$module.spv" -o "evidence/msa-$module.spvasm"
done
! cmp -s "$tmp/module_a.spv" "$tmp/module_b.spv"
python3 -B qa/compute_same_name_validate.py reflect evidence/msa-a.spvasm evidence/msa-b.spvasm
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"compute_entry_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("a","b"):
        data=(p/f"module_{name}.spv").read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t entry_"+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
b9ce1878c2baab9ca5a6bbe5bda6b3dc116c6da8fe5d3aa259ced86a7dcadb5e  compute_same_name.c
0d3e782580909f16bad10400f66804848d5b2a8b016664c9da774a14cca9eacb  module_a.spvasm
6c333694e60df85a766857857ff551194538ae81a2d217ecb81cda2de977cc40  module_b.spvasm
dd3db1e4638f0250b66a796c3344bee688e5a104355dd3093eecb940d98c6875  module_a.spv
e8f9237ac8f38eae87f34402ee04f48d2668452c6abb86888237248f497e3195  module_b.spv
1b56079a739cc580ed9e67c0e3b0e8262dc3a2617f2017fb3569f5a9ea71f335  compute_entry_spirv.h
SUM
)
echo "MSA_BASE_IDENTITY_PASS source=5 generated=6 reference_run=47151720820"
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "$tmp/compute_same_name_aba.c" -lvulkan -o "$tmp/msa"
readelf -h "$tmp/msa" | tee evidence/msa-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/msa-elf.txt
sha256sum qa/compute_entry_probe.c qa/compute_entry_probe.spvasm qa/compute_entry_validate.py qa/compute_same_name_generate.py qa/compute_same_name_validate.py qa/compute_same_name_aba.sh qa/compute_same_name_aba_generate.py qa/compute_same_name_aba_validate.py "$tmp/compute_same_name.c" "$tmp/compute_same_name_aba.c" "$tmp/module_a.spvasm" "$tmp/module_b.spvasm" "$tmp/module_a.spv" "$tmp/module_b.spv" "$tmp/compute_entry_spirv.h" "$tmp/msa" | tee evidence/msa-sha256.txt
remote=/data/local/tmp/raft-qa-msa
phase=guest
adb push "$tmp/msa" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/msa" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/msa-executable.txt
[[ "$expected" == "$actual" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/msa-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 -B qa/compute_same_name_aba_validate.py "$mode" evidence/msa-runtime.txt
echo "MSA_JOB_PASS host=x86_64 guest=x86_64 backend=$mode admission=false game=false phone=false"
phase=passed
