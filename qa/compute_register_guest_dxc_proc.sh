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
  echo "DXCPROC_JOB_EXIT phase=$phase rc=$rc"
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
python3 -B qa/compute_register_guest_dxc_generation.py sources evidence
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelA -Fo evidence/a.spv "$src"
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelB -Fo evidence/b.spv "$src"
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelA -Fo evidence/updated-a.spv evidence/generation-b.hlsl
"$dxc" -spirv -fspv-target-env=vulkan1.0 -T cs_6_0 -E KernelA -Fo evidence/restored-a.spv evidence/generation-restored.hlsl
unset LD_LIBRARY_PATH
cmp evidence/a.spv evidence/restored-a.spv
phase=link
spirv-link --target-env vulkan1.0 evidence/a.spv evidence/b.spv -o evidence/linked.spv
spirv-link --target-env vulkan1.0 evidence/updated-a.spv evidence/b.spv -o evidence/generation-b.spv
spirv-link --target-env vulkan1.0 evidence/restored-a.spv evidence/b.spv -o evidence/generation-restored.spv
sha256sum -c <<'SUM'
913a0386199fa8c28398b7194bcb293019771e7ff0f80fc0876f49ca037fa65c  evidence/a.spv
6c085bdce823a0d26761fe486a36640bc66101c80d1e116e209a7cb3cd351fb9  evidence/b.spv
f9bcae2bdd8bcb2f6f60733acc401ef576d744e8f309b8780ec6aad0932476fd  evidence/linked.spv
SUM
for module in evidence/*.spv; do
  spirv-val --target-env vulkan1.0 "$module"
  spirv-dis --raw-id "$module" -o "$module.spvasm"
done
sha256sum evidence/*.spv | tee evidence/dxc-generation-modules-sha256.txt
python3 -B qa/compute_register_guest_dxc_generation.py structure evidence
sha256sum -c <<'SUM'
a0b951f794dfe1cbeeac8035d9c7db6fdfea952622d891d7ca29a3dc29ecb183  evidence/generation-b.spv
f9bcae2bdd8bcb2f6f60733acc401ef576d744e8f309b8780ec6aad0932476fd  evidence/generation-restored.spv
aa77a1c8a3e0362be8538f52044b40550631374bfaffd1c2ba3e3fed4f6f7ace  evidence/updated-a.spv
SUM
python3 -B qa/compute_register_guest_dxc_sweep.py generate "$tmp" evidence
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "$tmp/dxc-sweep.c" -lvulkan -o "$tmp/mec-generation"
readelf -h "$tmp/mec-generation" > evidence/mec-generation-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/mec-generation-elf.txt
phase=guest
remote=/data/local/tmp/raft-qa-mec-generation
adb push "$tmp/mec-generation" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/mec-generation" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/mec-generation-executable.txt
[[ "$expected" == "$actual" ]]
for cap in baseline 32 33 40 44 48 64 128; do
  if [[ "$cap" == baseline ]]; then dest=evidence/baseline; else dest="evidence/cap-$cap"; fi
  mkdir -p "$dest"
  phase="guest-$cap"
  rc=0
  timeout -k 3s 45s adb shell "DXCSWEEP_CAPACITY=$cap $remote" 2>&1 | tr -d '\r' | tee "$dest/mec-generation-runtime.txt" || rc=$?
  echo "$rc" | tee "$dest/exit.txt"
  echo "DXCSWEEP_PROCESS capacity=$cap exit=$rc"
  if [[ "$cap" == baseline ]]; then
    [[ "$rc" == 0 ]]
    python3 -B qa/compute_register_guest_dxc_cache.py runtime "$dest" "$mode"
  fi
done
adb shell rm -f "$remote"
phase=validation
python3 -B qa/compute_register_guest_dxc_sweep.py runtime evidence "$mode"
sha256sum qa/compute_register_guest_dxc_sweep.{py,sh} qa/compute_register_guest_dxc_cache.py qa/compute_register_guest_dxc_generation.py "$tmp/dxc-sweep.c" "$tmp/compute_entry_spirv.h" "$tmp/mec-generation" evidence/*.spv evidence/baseline/mec-generation-runtime.txt evidence/cap-*/mec-generation-runtime.txt evidence/dxc-cache-sweep.json | tee evidence/dxc-sweep-sha256.txt
if [[ "$mode" == lavapipe ]]; then
  phase=host-reference-dependencies
  mkdir -p evidence/linux-reference
  if ! dpkg-query -W -f='${Status}\n' libvulkan-dev mesa-vulkan-drivers 2>/dev/null | grep -c '^install ok installed$' | grep -qx 2; then
    sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
    sudo apt-get install -y --no-install-recommends libvulkan-dev mesa-vulkan-drivers
  fi
  dpkg-query -W libvulkan-dev libvulkan1 mesa-vulkan-drivers | tee evidence/linux-reference/packages.txt
  phase=host-reference-identity
  # Observe loaded emulator libraries if readable; never claim the system ICD matches.
  if [[ -r "/proc/$emu_pid/maps" ]]; then
    grep -Ei 'vulkan|lavapipe|swiftshader|graft|gfxstream' "/proc/$emu_pid/maps" > evidence/linux-reference/emulator-maps.txt || true
  fi
  mapfile -t icds < <(find /usr/share/vulkan/icd.d -maxdepth 1 -type f -name 'lvp_icd*.json' | sort)
  [[ "${#icds[@]}" == 1 ]]
  icd="${icds[0]}"
  cp "$icd" evidence/linux-reference/icd.json
  python3 - "$icd" <<'PY' | tee evidence/linux-reference/icd-identity.txt
import json,sys,pathlib,hashlib,subprocess
p=pathlib.Path(sys.argv[1]); v=json.loads(p.read_text())["ICD"]["library_path"]
c=pathlib.Path(v)
if not c.is_absolute():
    candidates=[p.parent/c,pathlib.Path("/usr/lib/x86_64-linux-gnu")/c]
    c=next((x for x in candidates if x.is_file()),c)
assert c.is_file(),str(c)
print(str(c.resolve()),hashlib.sha256(c.read_bytes()).hexdigest())
PY
  phase=host-reference-compile
  cc -std=c11 -Wall -Wextra -Werror -O2 -I "$tmp" "$tmp/dxc-sweep.c" -lvulkan -o "$tmp/mec-linux"
  readelf -h "$tmp/mec-linux" | tee evidence/linux-reference/elf.txt
  grep -Fq 'Advanced Micro Devices X86-64' evidence/linux-reference/elf.txt
  ldd "$tmp/mec-linux" > evidence/linux-reference/ldd.txt
  sha256sum "$tmp/mec-linux" "$tmp/dxc-sweep.c" "$tmp/compute_entry_spirv.h" > evidence/linux-reference/sha256.txt
  phase=host-reference-runtime
  for cap in baseline 32 64; do
    if [[ "$cap" == baseline ]]; then dest=evidence/linux-reference/baseline; else dest="evidence/linux-reference/cap-$cap"; fi
    mkdir -p "$dest"
    env -u VK_ADD_DRIVER_FILES -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd" DXCSWEEP_CAPACITY="$cap" timeout -k 3s 45s "$tmp/mec-linux" 2>&1 | tee "$dest/mec-generation-runtime.txt"
  done
  phase=host-reference-validation
  python3 -B qa/compute_register_guest_dxc_host.py evidence
  phase=mapped-icd-discovery
  dest=evidence/mapped-reference
  mkdir -p "$dest"
  python3 -B qa/compute_register_guest_dxc_mapped.py discover "$dest" "$root/emulator" "$emu_pid"
  if [[ -s "$dest/selected-path.txt" ]]; then
    selected=$(cat "$dest/selected-path.txt")
    manifest=$(realpath "$dest/mapped-icd.json")
    paths="$(dirname "$selected"):$root/emulator/lib64:$root/emulator/lib64/vulkan"
    phase=mapped-icd-runtime
    for cap in baseline 32 64; do
      if [[ "$cap" == baseline ]]; then out="$dest/baseline"; else out="$dest/cap-$cap"; fi
      mkdir -p "$out"
      rc=0
      env -u VK_ADD_DRIVER_FILES -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH VK_DRIVER_FILES="$manifest" VK_ICD_FILENAMES="$manifest" LD_LIBRARY_PATH="$paths" LD_DEBUG=libs LD_DEBUG_OUTPUT="$(realpath "$out")/loader" DXCSWEEP_CAPACITY="$cap" timeout -k 3s 45s "$tmp/mec-linux" 2>&1 | tee "$out/mec-generation-runtime.txt" || rc=$?
      echo "$rc" | tee "$out/exit.txt"
    done
    find "$dest" -name 'loader.*' -type f -exec grep -hF "$selected" {} + > "$dest/loader-trace.txt" || true
  fi
  phase=mapped-icd-validation
  python3 -B qa/compute_register_guest_dxc_mapped.py validate "$dest"
else
  echo "DXCHOST_NOT_APPLICABLE backend=swiftshader native_reference=system_mesa_only"
fi
phase=empty-cache-guest
mkdir -p evidence/empty-cache
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie qa/compute_register_guest_dxc_empty.c -lvulkan -o "$tmp/empty-guest"
readelf -h "$tmp/empty-guest" > evidence/empty-cache/guest-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/empty-cache/guest-elf.txt
remote_empty=/data/local/tmp/raft-qa-empty-cache
adb push "$tmp/empty-guest" "$remote_empty"
adb shell chmod 700 "$remote_empty"
expected=$(sha256sum "$tmp/empty-guest" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote_empty" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/empty-cache/executable.txt
[[ "$expected" == "$actual" ]]
timeout -k 3s 45s adb shell "$remote_empty" 2>&1 | tr -d '\r' | tee evidence/empty-cache/guest.txt
adb shell rm -f "$remote_empty"
if [[ "$mode" == lavapipe ]]; then
  phase=empty-cache-system-linux
  cc -std=c11 -Wall -Wextra -Werror -O2 qa/compute_register_guest_dxc_empty.c -lvulkan -o "$tmp/empty-linux"
  sha256sum "$tmp/empty-linux" qa/compute_register_guest_dxc_empty.c | tee evidence/empty-cache/linux-sha256.txt
  env -u VK_ADD_DRIVER_FILES -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd" timeout -k 3s 45s "$tmp/empty-linux" 2>&1 | tee evidence/empty-cache/system-linux.txt
  if python3 -c 'import json; from pathlib import Path; raise SystemExit(0 if json.loads(Path("evidence/mapped-reference/mapped-icd-comparison.json").read_text())["mapped_driver_execution_verified"] else 1)'; then
    phase=empty-cache-mapped-linux
    rc=0
    env -u VK_ADD_DRIVER_FILES -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH VK_DRIVER_FILES="$manifest" VK_ICD_FILENAMES="$manifest" LD_LIBRARY_PATH="$paths" LD_DEBUG=libs LD_DEBUG_OUTPUT="$(realpath evidence/empty-cache)/loader" timeout -k 3s 45s "$tmp/empty-linux" 2>&1 | tee evidence/empty-cache/mapped-linux.txt || rc=$?
    echo "$rc" | tee evidence/empty-cache/mapped-exit.txt
    find evidence/empty-cache -name 'loader.*' -type f -exec grep -hF "$selected" {} + > evidence/empty-cache/mapped-loader.txt || true
  fi
fi
phase=empty-cache-validation
python3 -B qa/compute_register_guest_dxc_empty.py evidence "$mode"
phase=proc-cache-guest
mkdir -p evidence/proc-cache
python3 -B qa/compute_register_guest_dxc_proc.py generate "$tmp/dxc-proc.c"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie "$tmp/dxc-proc.c" -lvulkan -ldl -o "$tmp/proc-guest"
remote_proc=/data/local/tmp/raft-qa-proc-cache
adb push "$tmp/proc-guest" "$remote_proc"
adb shell chmod 700 "$remote_proc"
expected=$(sha256sum "$tmp/proc-guest" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote_proc" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/proc-cache/executable.txt
[[ "$expected" == "$actual" ]]
for route in linked device; do
  timeout -k 3s 45s adb shell "DXCPROC_ROUTE=$route $remote_proc" 2>&1 | tr -d '\r' | tee "evidence/proc-cache/guest-$route.txt"
done
adb shell rm -f "$remote_proc"
if [[ "$mode" == lavapipe ]]; then
  phase=proc-cache-system-linux
  cc -std=c11 -Wall -Wextra -Werror -O2 "$tmp/dxc-proc.c" -lvulkan -ldl -o "$tmp/proc-linux"
  sha256sum "$tmp/proc-linux" "$tmp/dxc-proc.c" | tee evidence/proc-cache/linux-sha256.txt
  for route in linked device; do
    env -u VK_ADD_DRIVER_FILES -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd" DXCPROC_ROUTE="$route" timeout -k 3s 45s "$tmp/proc-linux" 2>&1 | tee "evidence/proc-cache/system-linux-$route.txt"
  done
  if python3 -c 'import json; from pathlib import Path; raise SystemExit(0 if json.loads(Path("evidence/mapped-reference/mapped-icd-comparison.json").read_text())["mapped_driver_execution_verified"] else 1)'; then
    phase=proc-cache-mapped-linux
    for route in linked device; do
      env -u VK_ADD_DRIVER_FILES -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH VK_DRIVER_FILES="$manifest" VK_ICD_FILENAMES="$manifest" LD_LIBRARY_PATH="$paths" LD_DEBUG=libs LD_DEBUG_OUTPUT="$(realpath evidence/proc-cache)/mapped-$route-loader" DXCPROC_ROUTE="$route" timeout -k 3s 45s "$tmp/proc-linux" 2>&1 | tee "evidence/proc-cache/mapped-linux-$route.txt"
      find evidence/proc-cache -name "mapped-$route-loader.*" -type f -exec grep -hF "$selected" {} + > "evidence/proc-cache/mapped-$route-loader.txt" || true
    done
  fi
fi
phase=proc-cache-validation
python3 -B qa/compute_register_guest_dxc_proc.py runtime evidence "$mode"
echo "DXCPROC_JOB_PASS host=x86_64 guest=x86_64 backend=$mode admission=false game=false phone=false"
phase=passed
