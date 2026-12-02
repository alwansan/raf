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
  echo "VDN_JOB_EXIT phase=$phase rc=$rc"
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
grep -iw swiftshader evidence/emulator-gpu-help.txt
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
sha256sum -c <<'SUM'
a3558324ebeb2350ea24a27d8c3fc2cfcd044cc12ebb7a737455cc76a26629bf  qa/vk_detail_npot_probe.vert
dc0ab2f1c3c49a47c722092cb6816ff882d57baca70bb2ac4568ac79200b2d35  qa/vk_detail_npot_probe.frag
86b527178aa785d962b23970080e09d734169bc9f587c5ab9de22a7bce4a2b61  qa/vk_detail_npot_probe.c
SUM
for stage in vert frag; do
  glslangValidator -V --target-env vulkan1.0 -S "$stage" -o "$tmp/$stage.spv" "qa/vk_detail_npot_probe.$stage"
  spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"
done
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"vk_detail_npot_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage,name in [("vert","grid_vertex_spv"),("frag","grid_fragment_spv")]:
        data=(p/(stage+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
251be8d2ff1c9b5c2ae874a5bfddbe557b22cd9bb7a600b14c773a6d428d6a2b  vert.spv
2019e3e71dbc0c5484b42edc9aed595b2f6bb6ac18e5930d3c1a9815f23ac185  frag.spv
5c199a1c6e71803c5099a1192d0817812d9f288b1456da12af22b2c75fa769c3  vk_detail_npot_spirv.h
SUM
)
sha256sum qa/vk_detail_npot_probe.vert qa/vk_detail_npot_probe.frag "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/vk_detail_npot_spirv.h" | tee evidence/vdn-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_detail_npot_probe.c -lvulkan -lm -o "$tmp/vdn"
(cd "$tmp"; sha256sum -c <<'SUM'
ffbb03750009b1bbb45b11b2d80fb063e1127506dfe842a5d7dd458981c989ac  vdn
SUM
)
echo "VDN_IDENTITY_PASS source=3 spirv=2 header=1 executable=1 reference_run=46990735476"
readelf -h "$tmp/vdn" | tee evidence/vdn-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vdn-elf.txt
sha256sum qa/vk_detail_npot_probe.c "$tmp/vdn" | tee evidence/vdn-host-sha256.txt
remote=/data/local/tmp/raft-qa-vdn
phase=guest
adb push "$tmp/vdn" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vdn" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vdn-executable-sha256.txt
[[ "$actual" == "$expected" ]]
# A single execution of the exact previously pinned guest binary.
# Separate remote stdout/stderr capture from the ADB execution transport.
remote_log="${remote}.log"
remote_status="${remote}.status"
capture_state(){
  local label=$1
  {
    printf 'VDN_HOST_STATE label=%s\n' "$label"
    if kill -0 "$emu_pid" 2>/dev/null; then
      echo 'emulator_pid_alive=1'
      ps -p "$emu_pid" -o pid=,stat=,rss=,etime= || true
    else
      echo 'emulator_pid_alive=0'
    fi
    grep -E '^(MemAvailable|SwapFree):' /proc/meminfo || true
    if [[ -r /sys/fs/cgroup/memory.events ]]; then cat /sys/fs/cgroup/memory.events; fi
    printf 'adb_state='
    timeout -k 2s 8s adb get-state 2>&1 || true
    printf 'boot_completed='
    timeout -k 2s 8s adb shell getprop sys.boot_completed 2>&1 || true
  } | tee "evidence/vdn-state-$label.txt"
}
phase=guest-capture-prepare
adb shell rm -f "$remote_log" "$remote_status"
capture_state before
phase=guest-execution
# All three paths are fixed, authored /data/local/tmp names.
guest_cmd="$remote > $remote_log 2>&1; status=\$?; printf '%s\\n' \"\$status\" > $remote_status; exit \"\$status\""
if timeout -k 5s 120s adb shell "$guest_cmd" > evidence/vdn-adb-exec.txt 2>&1; then
  guest_rc=0
else
  guest_rc=$?
fi
printf 'VDN_ADB_EXEC_EXIT rc=%s\n' "$guest_rc" | tee evidence/vdn-adb-exit.txt
cat evidence/vdn-adb-exec.txt
phase=guest-collection
capture_state after
# Never restart ADB/emulator or rerun the executable to recover evidence.
log_rc=0
status_rc=0
timeout -k 2s 15s adb pull "$remote_log" evidence/vdn-guest-raw.log > evidence/vdn-log-pull.txt 2>&1 || log_rc=$?
timeout -k 2s 15s adb pull "$remote_status" evidence/vdn-guest-status.txt > evidence/vdn-status-pull.txt 2>&1 || status_rc=$?
guest_status=missing
if [[ "$status_rc" == 0 && -f evidence/vdn-guest-status.txt ]]; then
  recorded=$(tr -d '\r\n' < evidence/vdn-guest-status.txt)
  if [[ "$recorded" =~ ^[0-9]{1,3}$ ]]; then guest_status="$recorded"; else guest_status=invalid; fi
fi
printf 'VDN_CAPTURE_RESULT adb_rc=%s log_pull_rc=%s status_pull_rc=%s guest_status=%s\n' "$guest_rc" "$log_rc" "$status_rc" "$guest_status" | tee evidence/vdn-capture-result.txt
if [[ -f evidence/vdn-guest-raw.log ]]; then
  tr -d '\r' < evidence/vdn-guest-raw.log > evidence/vdn-runtime.txt
  cat evidence/vdn-runtime.txt
fi
if [[ "$guest_rc" != 0 || "$log_rc" != 0 || "$status_rc" != 0 || "$guest_status" != 0 || ! -s evidence/vdn-runtime.txt ]]; then
  # Bounded diagnostic from this fresh synthetic emulator only.
  timeout -k 2s 10s adb logcat -b crash -d -t 60 > evidence/vdn-guest-crash.txt 2>&1 || true
  if [[ -f evidence/emulator.log ]]; then tail -n 60 evidence/emulator.log | tee evidence/vdn-emulator-failure-tail.txt; fi
  if [[ "$guest_rc" != 0 ]]; then exit "$guest_rc"; fi
  exit 2
fi
adb shell rm -f "$remote" "$remote_log" "$remote_status"
phase=validation
python3 qa/vk_detail_npot_swiftshader_validate.py evidence/vdn-runtime.txt | tee evidence/vdn-summary.txt
phase=measured
