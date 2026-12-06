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
  echo "AEB_JOB_EXIT phase=$phase rc=$rc"
  if [[ -n "${emu_pid:-}" ]]; then kill "$emu_pid" 2>/dev/null || true; wait "$emu_pid" 2>/dev/null || true; fi
  if [[ -n "${avd_root:-}" ]]; then rm -rf "$avd_root"; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
phase=source-pin-preflight
test "$(git hash-object qa/astc_encoder_quality.py)" = 98ae12b13d888f364cef87918a5272d34f7335f4
test "$(git hash-object qa/astc_encoder_quality.c)" = ebd601b1cf6522b72bd07606c7dfc9a7c0f1f288
test "$(git hash-object qa/astc_encoder_search.py)" = 60e692e9f193372a35cccae83e018ff30cd6c7f4
test "$(git hash-object qa/astc_encoder_weighted.py)" = 7d726caaeb99ca1206473f888fe471ce94d3aead
test "$(git hash-object qa/normal_edge_filter_contract.py)" = ada2c870dcc0c403ceaa900d31f6fc14db835a42
test "$(git hash-object qa/normal_filter_source_contract.py)" = c6f5eb6b2b526f5d6ab63f73549f1d947d1263e8
test "$(git hash-object qa/astc_edge_probe.c)" = 475e35512a8bb486ebddc77bdb265d1a4ee3824e
test "$(git hash-object qa/astc_edge_audit.py)" = 2b72c074da86c316f0200c132207102618b05df5
phase=codec-preflight
# Ubuntu Noble exact package version; apt verifies signed repository metadata.
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends 'astcenc=4.7.0+ds-2build3'
test "$(dpkg-query -W -f='${Version}' astcenc)" = '4.7.0+ds-2build3'
dpkg-query -W astcenc | tee evidence/aeq-encoder-version.txt
encoder=$(command -v astcenc)
test -x "$encoder"
sha256sum "$encoder" | tee evidence/aeq-encoder-sha256.txt
python3 -m venv "$tmp/venv"
printf '%s\n' 'texture2ddecoder==1.0.6 --hash=sha256:09b98ea4d66e21aca42558727dc609a8a952e2b6eb09d0ee8e0e52ba14b7848a' > "$tmp/requirements.txt"
"$tmp/venv/bin/python" -m pip install --no-deps --only-binary=:all: --require-hashes -r "$tmp/requirements.txt"
"$tmp/venv/bin/python" -m pip freeze | tee evidence/aeq-decoder-version.txt
phase=authored-reference
"$tmp/venv/bin/python" qa/astc_encoder_weighted.py --self-test
phase=encode
"$tmp/venv/bin/python" qa/astc_encoder_weighted.py prepare "$tmp/fixtures" "$encoder"
sha256sum "$tmp/fixtures/astc_quality_data.h" | tee evidence/aeq-fixture-header-sha256.txt
cp "$tmp/fixtures/manifest.json" evidence/aeq-encode-manifest.json
shader=qa/astc_edge_probe.comp
test -s "$shader"
test "$(git hash-object "$shader")" = 929de5eed627eb881ec636f5a7f0c3b178c6e3af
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
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" "$shader"
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"bc_filter_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum "$shader" "$tmp/bc.spv" "$tmp/bc_filter_spirv.h" | tee evidence/anf-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" -I "$tmp/fixtures" qa/astc_edge_probe.c -lvulkan -o "$tmp/anf"
readelf -h "$tmp/anf" | tee evidence/anf-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/anf-elf.txt
sha256sum qa/astc_edge_probe.c "$tmp/anf" | tee evidence/anf-host-sha256.txt
remote=/data/local/tmp/raft-qa-aeb
phase=guest
adb push "$tmp/anf" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/anf" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/anf-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/anf-runtime.txt
adb shell rm -f "$remote"
phase=validation
"$tmp/venv/bin/python" qa/astc_edge_audit.py audit "$tmp/fixtures" evidence/anf-runtime.txt | tee evidence/aeq-audit.txt
phase=passed
