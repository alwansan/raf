#!/usr/bin/env bash
set -euo pipefail
# Keep private queue input separate from adb stdin; emit only authored labels.
read_queue_row() { IFS=$'\t' read -r -u 3 ordinal depth format size digest; }
safe_probe_failure() {
  local ordinal="$1" rc="$2" log="$3" tag
  printf 'GT_P03_GUEST_PROBE_FAILED ordinal=%s rc=%s\n' "$ordinal" "$rc"
  if [[ ! -f "$log" ]]; then return 0; fi
  for tag in instance enumerate capability device pipeline input allocation transfer raw_check sampling sample_check finish; do
    if grep -Fxq "GT_P03_VK_PHASE $tag" "$log"; then
      printf 'GT_P03_GUEST_REACHED %s\n' "$tag"
    fi
  done
  grep -m1 -Ex 'GT_P03_VK_CAP feature=[01] query=-?[0-9]{1,10} admitted=[01]' "$log" || true
  grep -m1 -Ex 'GT_P03_VK_CAP_DETAIL sampled=[01] transfer_src=[01] transfer_dst=[01] width=[01] height=[01] mips=[01] layers=[01] samples=[01]' "$log" || true
}
if [[ $# == 1 && "$1" == --selftest ]]; then
  t=$(mktemp -d)
  trap 'rm -rf "$t"' EXIT
  printf '00\t1\t100\t16\tfirst\n01\t2\t101\t32\tsecond\n02\t3\t100\t48\tthird\n' > "$t/queue"
  printf 'unrelated stdin\n' > "$t/stdin"
  seen=()
  while read_queue_row; do
    cat >/dev/null
    seen+=("$ordinal:$depth:$format:$size:$digest")
  done 3< "$t/queue" < "$t/stdin"
  [[ "${seen[*]}" == '00:1:100:16:first 01:2:101:32:second 02:3:100:48:third' ]]
  printf '%s\n' 'GT_P03_VK_PHASE capability' 'GT_P03_VK_CAP feature=1 query=-11 admitted=0' 'GT_P03_VK_CAP_DETAIL sampled=1 transfer_src=0 transfer_dst=1 width=1 height=1 mips=1 layers=1 samples=1' 'private-canary' 'GT_P03_VK_PHASE forged-private-canary' 'GT_P03_VK_CAP feature=1 query=-11 admitted=0 private-canary' > "$t/log"
  result=$(safe_probe_failure 00 1 "$t/log")
  [[ "$result" == $'GT_P03_GUEST_PROBE_FAILED ordinal=00 rc=1\nGT_P03_GUEST_REACHED capability\nGT_P03_VK_CAP feature=1 query=-11 admitted=0\nGT_P03_VK_CAP_DETAIL sampled=1 transfer_src=0 transfer_dst=1 width=1 height=1 mips=1 layers=1 samples=1' ]]
  [[ "$(safe_probe_failure 01 124 "$t/absent")" == 'GT_P03_GUEST_PROBE_FAILED ordinal=01 rc=124' ]]
  echo GT_P03_GUEST_TRANSPORT_CONTROLS_PASS=3
  exit 0
fi
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/feature/android-native-port ]]
[[ $# == 1 && "$1" == "$RUNNER_TEMP/gt-p03-android-private" ]]
private="$1"
[[ -d "$private" && -s "$private/queue.tsv" ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -m 700 "$private/emulator-evidence"
evidence="$private/emulator-evidence"
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "BCA_JOB_EXIT phase=$phase rc=$rc arrays_completed=${count:-0}"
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" tools/gt_p03_android_array/probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_array_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" tools/gt_p03_android_array/probe.c -lvulkan -o "$tmp/probe"
readelf -h "$tmp/probe" | grep -F 'Advanced Micro Devices X86-64'
phase=compile_float
mkdir -m 700 "$tmp/float"
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/float/bc.spv" tools/gt_p03_android_array/probe_float.comp
spirv-val --target-env vulkan1.0 "$tmp/float/bc.spv"
python3 - "$tmp/float" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_array_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -DGT_P03_FLOAT_READBACK=1 -I "$tmp/float" tools/gt_p03_android_array/probe.c -lvulkan -o "$tmp/probe_float"
readelf -h "$tmp/probe_float" | grep -F 'Advanced Micro Devices X86-64'
phase=guest_create
remote=/data/local/tmp/gt-p03-private-${GITHUB_RUN_ID}
adb shell -n "test ! -e '$remote' && mkdir -m 700 '$remote'"
phase=guest_executable_push
adb push "$tmp/probe" "$remote/probe" >/dev/null
adb shell -n chmod 700 "$remote/probe"
phase=guest_executable_hash
expected=$(sha256sum "$tmp/probe" | cut -d ' ' -f1)
actual=$(adb shell -n sha256sum "$remote/probe" | tr -d '\r' | cut -d ' ' -f1)
[[ "$expected" == "$actual" ]]
phase=guest_float_executable
adb push "$tmp/probe_float" "$remote/probe_float" >/dev/null
adb shell -n chmod 700 "$remote/probe_float"
expected=$(sha256sum "$tmp/probe_float" | cut -d ' ' -f1)
actual=$(adb shell -n sha256sum "$remote/probe_float" | tr -d '\r' | cut -d ' ' -f1)
[[ "$expected" == "$actual" ]]
phase=guest_api
[[ $(adb shell -n getprop ro.build.version.sdk | tr -d '\r') == 35 ]]
count=0
float_count=0
phase=guest_queue
while read_queue_row; do
  phase=guest_queue_row
  [[ "$ordinal" == "$(printf '%02d' "$count")" && "$depth" =~ ^[1-9][0-9]?$ && "$format" =~ ^10[01]$ && "$size" =~ ^[1-9][0-9]*$ && "$digest" =~ ^[a-f0-9]{64}$ ]]
  stem="$private/array-$ordinal"
  phase=guest_source_host_hash
  [[ $(stat -c %s "$stem.bc3") == "$size" && $(sha256sum "$stem.bc3" | cut -d ' ' -f1) == "$digest" ]]
  phase=guest_source_push
  adb push "$stem.bc3" "$remote/input.bc3" >/dev/null 2>&1
  phase=guest_source_hash
  [[ $(adb shell -n sha256sum "$remote/input.bc3" | tr -d '\r' | cut -d ' ' -f1) == "$digest" ]]
  phase=guest_probe
  if timeout -k 5s 240s adb shell -n "$remote/probe" "$remote/input.bc3" "$depth" "$format" "$remote/raw" "$remote/first" "$remote/second" > "$stem.log" 2>&1; then
    tr -d '\r' < "$stem.log" > "$stem.log.clean"; mv "$stem.log.clean" "$stem.log"
  else
    probe_rc=$?
    tr -d '\r' < "$stem.log" > "$stem.log.clean"
    safe_probe_failure "$ordinal" "$probe_rc" "$stem.log.clean"
    exit "$probe_rc"
  fi
  phase=guest_probe_marker
  if ! grep -Fx GT_P03_VK_ARRAY_PASS "$stem.log" >/dev/null; then
    safe_probe_failure "$ordinal" 1 "$stem.log"
    exit 1
  fi
  phase=guest_readback_pull
  for name in raw first second; do adb pull "$remote/$name" "$stem.$name" >/dev/null 2>&1; done
  if [[ "$format" == 100 ]]; then
    # Same authenticated BC3 bytes, isolated format intervention; no source rewrite.
    for arm in 100 101; do
      phase=guest_float_clear
      adb shell -n rm -f "$remote/raw" "$remote/first" "$remote/second"
      phase=guest_float_probe
      flog="$stem.float$arm.log"
      if timeout -k 5s 240s adb shell -n "$remote/probe_float" "$remote/input.bc3" "$depth" "$arm" "$remote/raw" "$remote/first" "$remote/second" > "$flog" 2>&1; then
        tr -d '\r' < "$flog" > "$flog.clean"; mv "$flog.clean" "$flog"
      else
        probe_rc=$?
        tr -d '\r' < "$flog" > "$flog.clean"
        safe_probe_failure "$ordinal" "$probe_rc" "$flog.clean"
        exit "$probe_rc"
      fi
      phase=guest_float_marker
      if ! grep -Fx GT_P03_VK_ARRAY_PASS "$flog" >/dev/null; then
        safe_probe_failure "$ordinal" 1 "$flog"
        exit 1
      fi
      phase=guest_float_readback
      for name in raw first second; do adb pull "$remote/$name" "$stem.float$arm.$name" >/dev/null 2>&1; done
      [[ $(adb shell -n sha256sum "$remote/input.bc3" | tr -d '\r' | cut -d ' ' -f1) == "$digest" ]]
      float_count=$((float_count+1))
    done
  fi
  phase=guest_array_cleanup
  adb shell -n rm -f "$remote/input.bc3" "$remote/raw" "$remote/first" "$remote/second"
  count=$((count+1))
done 3< "$private/queue.tsv" </dev/null
phase=guest_population
[[ "$count" == 9 && "$float_count" == 10 ]]
phase=guest_cleanup
adb shell -n rm -rf "$remote"
adb shell -n "test ! -e '$remote'"
python3 - "$private" <<'PY'
import json,sys
from pathlib import Path
(Path(sys.argv[1])/"transport-safe.json").write_text(json.dumps(dict(api=35,abi="x86_64",requested_backend="lavapipe",booted=True,executable_hash_match=True,source_guest_hash_matches=9,guest_cleanup=True,array_executions=9)))
(Path(sys.argv[1])/"alpha-transport-safe.json").write_text(json.dumps(dict(float_executable_hash_match=True,float_executions=10,post_float_source_hash_matches=10,guest_cleanup=True)))
PY
phase=passed
echo GT_P03_ANDROID_PRIVATE_TRANSPORT_PASS
