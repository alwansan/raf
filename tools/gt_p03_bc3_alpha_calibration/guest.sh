#!/usr/bin/env bash
set -euo pipefail
# Source-free authored calibration; launcher derived from the proven private probe.
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/feature/android-native-port ]]
[[ $# == 1 && "$1" == "$RUNNER_TEMP/gt-p03-alpha-calibration" ]]
private="$1"
[[ -d "$private" && -f "$private/authored.bc3" && $(stat -c %s "$private/authored.bc3") == 1048576 ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -m 700 "$private/emulator-evidence"
evidence="$private/emulator-evidence"
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "GT_P03_ALPHA_CAL_EXIT phase=$phase rc=$rc arms_completed=${count:-0}"
  if [[ -n "${ANDROID_SERIAL:-}" && -n "${remote:-}" ]]; then timeout 15 adb shell -n rm -rf "$remote" >/dev/null 2>&1 || true; fi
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
  ldd "$qemu" > "$evidence"/qemu-dependencies-before.txt
  if grep -Fq 'libpulse.so.0 => not found' "$evidence"/qemu-dependencies-before.txt; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libpulse0
  fi
  ldd "$qemu" > "$evidence"/qemu-dependencies-after.txt
  # Raw QEMU ldd does not inherit the emulator launcher's bundled library paths.
  # Retain diagnostics, but use the supported launcher as the execution gate.
  if grep -F '=> not found' "$evidence"/qemu-dependencies-after.txt; then
    echo 'Raw QEMU loader diagnostic only; checking official emulator launcher'
  fi
fi
phase=emulator-launcher
emulator -version 2>&1 | tee "$evidence"/emulator-version.txt
phase=gpu-mode
emulator -help-gpu > "$evidence"/emulator-gpu-help.txt 2>&1
grep -iw lavapipe "$evidence"/emulator-gpu-help.txt
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check 2>&1 | tee "$evidence"/kvm-check.txt
phase=avd-creation
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-qa -k "$image" -p "$ANDROID_AVD_HOME/raft-qa.avd" --force 2>&1 | tee "$evidence"/avd-create.txt
ls -la "$ANDROID_AVD_HOME" | tee "$evidence"/avd-directory.txt
test -s "$ANDROID_AVD_HOME/raft-qa.ini"
test -s "$ANDROID_AVD_HOME/raft-qa.avd/config.ini"
emulator -list-avds | tee "$evidence"/avd-list.txt
grep -Fx raft-qa "$evidence"/avd-list.txt
phase=boot
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > "$evidence"/emulator.log 2>&1 &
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
{ uname -m; adb shell getprop ro.build.fingerprint; adb shell getprop ro.build.version.sdk; adb shell getprop ro.product.cpu.abilist; adb shell wm size; adb shell pm list features | grep -i vulkan || true; } > "$evidence"/device.txt
timeout 15 adb shell cmd gpu vkjson > "$evidence"/vulkan-reported.json 2>&1 || true


phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" tools/gt_p03_bc3_alpha_calibration/probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 -B -m scripts.gt_p03_bc3_alpha_calibration --phase derive --work "$private" --build "$tmp"
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -DGT_P03_FLOAT_READBACK=1 -I "$tmp" "$tmp/probe.c" -lvulkan -o "$tmp/probe"
readelf -h "$tmp/probe" | grep -F 'Advanced Micro Devices X86-64'
phase=guest
remote=/data/local/tmp/gt-p03-alpha-calibration-${GITHUB_RUN_ID}
adb shell -n "test ! -e '$remote' && mkdir -m 700 '$remote'"
adb push "$tmp/probe" "$remote/probe" >/dev/null
adb shell -n chmod 700 "$remote/probe"
[[ $(sha256sum "$tmp/probe" | cut -d ' ' -f1) == $(adb shell -n sha256sum "$remote/probe" | tr -d '\r' | cut -d ' ' -f1) ]]
[[ $(adb shell -n getprop ro.build.version.sdk | tr -d '\r') == 35 ]]
digest=$(sha256sum "$private/authored.bc3" | cut -d ' ' -f1)
adb push "$private/authored.bc3" "$remote/input.bc3" >/dev/null
[[ $(adb shell -n sha256sum "$remote/input.bc3" | tr -d '\r' | cut -d ' ' -f1) == "$digest" ]]
count=0
for fmt in 100 101; do
  phase=authored_probe
  if timeout -k 5s 300s adb shell -n "$remote/probe" "$remote/input.bc3" 1 "$fmt" "$remote/raw" "$remote/first" "$remote/second" > "$private/format-$fmt.log" 2>&1; then
    tr -d '\r' < "$private/format-$fmt.log" > "$private/format-$fmt.clean"
    mv "$private/format-$fmt.clean" "$private/format-$fmt.log"
  else
    rc=$?
    cat "$private/format-$fmt.log"
    exit "$rc"
  fi
  grep -Fx GT_P03_VK_ARRAY_PASS "$private/format-$fmt.log"
  phase=authored_pull
  for name in raw first second; do adb pull "$remote/$name" "$private/format-$fmt.$name" >/dev/null; done
  [[ $(adb shell -n sha256sum "$remote/input.bc3" | tr -d '\r' | cut -d ' ' -f1) == "$digest" ]]
  adb shell -n rm -f "$remote/raw" "$remote/first" "$remote/second"
  count=$((count+1))
done
[[ "$count" == 2 ]]
adb shell -n rm -rf "$remote"
adb shell -n "test ! -e '$remote'"
printf '%s\n' '{"api":35,"abi":"x86_64","requested_backend":"lavapipe","executable_hash_match":true,"source_guest_hash_matches":3,"arms":2,"guest_cleanup":true}' > "$private/transport.json"
phase=passed
echo GT_P03_ALPHA_CAL_GUEST_PASS
