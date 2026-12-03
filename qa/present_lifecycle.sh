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
  echo "VWL_JOB_EXIT phase=$phase rc=$rc"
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
bash qa/sdkmanager_retry.sh evidence/sdk-install "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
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
# Retain the exact native graphics implementation and both original shader sources.
sha256sum -c <<'SUM'
7f03c3a5c1e434830a940cf9ba4e3740ed2beeb49cba13523e36a3ddfd83583e  qa/probe.vert
c847fd833662e8080e3037f3e7dbb3750e6d115aa1156f253b2160236a9d9716  qa/present_probe.frag
8c207c9352426f2c6c72eaba6d9851ccd7e5e02cb8558653c8c57b6743d1137f  qa/present_probe.c
bfa84ea8fe9396a99b3e7cc5c0ff34c9cc0bc67dc5d87763d45585c500b2217c  qa/present_validate.py
SUM
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
glslangValidator -V --target-env vulkan1.0 -S vert -o "$tmp/vert.spv" qa/probe.vert
glslangValidator -V --target-env vulkan1.0 -S frag -o "$tmp/frag.spv" qa/present_probe.frag
for stage in vert frag; do spirv-val --target-env vulkan1.0 "$tmp/$stage.spv"; done
python3 - "$tmp" <<'PY'
from pathlib import Path
import struct,sys
p=Path(sys.argv[1])
with (p/"present_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for stage in ("vert","frag"):
        d=(p/(stage+".spv")).read_bytes()
        assert len(d)>=20 and len(d)%4==0
        w=struct.unpack("<"+"I"*(len(d)//4),d)
        assert w[0]==0x07230203
        f.write("static const uint32_t present_"+stage+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
mkdir -p "$tmp/apk/lib/x86_64" "$tmp/classes" "$tmp/dex"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIC -shared -I "$tmp" qa/present_probe.c -lvulkan -landroid -llog -o "$tmp/apk/lib/x86_64/libraftpresent.so"
# The original two software-backend builds produced identical native bytes.
(cd "$tmp"; sha256sum -c <<'SUM'
ebc5c12b4c55b322bc1a61165e108bd3feb7b09d72f4d9a22b6f9d2a9c3143c9  vert.spv
7830696707dda12443227e2fc8ce337849b35ca7ac2c344c015547a1270664ac  frag.spv
ebd93de4880aa4ef37bc2eea7eff4044b53ce3cef8b6012d019bcd5e64012e07  present_spirv.h
015a672bd2932b15c9cc3237df2eee3d16cc1f37dd87014ca3a2c9f13064b45f  apk/lib/x86_64/libraftpresent.so
SUM
)
echo "VWP_NATIVE_IDENTITY_PASS source=4 generated=4 reference_run=47137679359"
readelf -h "$tmp/apk/lib/x86_64/libraftpresent.so" | tee evidence/vwp-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vwp-elf.txt
bt="$root/build-tools/35.0.0"
jar="$root/platforms/android-35/android.jar"
javac --release 8 -cp "$jar" -d "$tmp/classes" qa/present_lifecycle/PresentProbe.java
"$bt/d8" --min-api 24 --lib "$jar" --output "$tmp/dex" "$tmp/classes/org/raft/qa/present/PresentProbe.class"
"$bt/aapt2" link -o "$tmp/unsigned.apk" -I "$jar" --manifest qa/PresentManifest.xml
cp "$tmp/dex/classes.dex" "$tmp/apk/classes.dex"
(cd "$tmp/apk"; zip -q "$tmp/unsigned.apk" classes.dex lib/x86_64/libraftpresent.so)
"$bt/zipalign" -f 4 "$tmp/unsigned.apk" "$tmp/aligned.apk"
keytool -genkeypair -keystore "$tmp/fixture.jks" -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=Ephemeral Vulkan Presentation Fixture' >/dev/null 2>&1
"$bt/apksigner" sign --ks "$tmp/fixture.jks" --ks-pass pass:android --out "$tmp/fixture.apk" "$tmp/aligned.apk"
"$bt/apksigner" verify --print-certs "$tmp/fixture.apk" | tee evidence/vwp-signature.txt
[[ $(unzip -Z1 "$tmp/fixture.apk" | grep -E '^lib/.*\.so$') == lib/x86_64/libraftpresent.so ]]
libhash=$(sha256sum "$tmp/apk/lib/x86_64/libraftpresent.so" | cut -d ' ' -f1)
[[ $(unzip -p "$tmp/fixture.apk" lib/x86_64/libraftpresent.so | sha256sum | cut -d ' ' -f1) == "$libhash" ]]
sha256sum qa/probe.vert qa/present_probe.frag qa/present_probe.c qa/present_lifecycle/PresentProbe.java qa/PresentManifest.xml qa/present_validate.py qa/present_lifecycle.sh qa/present_lifecycle_validate.py "$tmp/vert.spv" "$tmp/frag.spv" "$tmp/present_spirv.h" "$tmp/apk/lib/x86_64/libraftpresent.so" "$tmp/fixture.apk" | tee evidence/vwp-sha256.txt
phase=install
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb install --abi x86_64 "$tmp/fixture.apk" | tr -d '\r' | tee evidence/vwp-install.txt
grep -Fx Success evidence/vwp-install.txt
adb shell dumpsys package org.raft.qa.present | grep -E 'primaryCpuAbi=|secondaryCpuAbi=' | tee evidence/vwp-package-abi.txt
grep -Eq 'primaryCpuAbi=x86_64([[:space:]]|$)' evidence/vwp-package-abi.txt
python3 -m venv "$tmp/venv"
"$tmp/venv/bin/python" -m pip -q install 'Pillow==11.3.0'
adb logcat -c
adb shell am start -W -n org.raft.qa.present/.PresentProbe | tee evidence/vwp-launch.txt
grep -qi '^Status: ok' evidence/vwp-launch.txt
wait_marker(){
  local marker=$1
  for i in {1..40}; do
    adb logcat -d -s RaftQaPresent:I AndroidRuntime:E > evidence/vwp-runtime.txt
    if grep -Eq 'VWP_FAIL|VWP_JNI_FAIL|VWL_FAIL' evidence/vwp-runtime.txt; then cat evidence/vwp-runtime.txt; return 1; fi
    if grep -Fq "$marker" evidence/vwp-runtime.txt; then return 0; fi
    sleep 1
  done
  cat evidence/vwp-runtime.txt
  return 1
}
# Verify that a real application window owns focus around every capture.
# No system setting or permission changes to suppress overlays, and no dialog taps.
require_fixture_focus(){
  local label=$1 line count
  for i in {1..10}; do
    timeout -k 2s 8s adb shell dumpsys window | tr -d '\r' | awk '/mCurrentFocus=/{print}' > "evidence/vwp-focus-$label.txt"
    count=$(wc -l < "evidence/vwp-focus-$label.txt")
    if [[ "$count" == 1 ]] && grep -Eq 'org\.raft\.qa\.present/(org\.raft\.qa\.present\.)?PresentProbe([[:space:]}]|$)' "evidence/vwp-focus-$label.txt"; then
      echo "VWP_FOCUS_PASS label=$label"
      return 0
    fi
    sleep 1
  done
  cat "evidence/vwp-focus-$label.txt"
  echo "VWP_FOCUS_FAIL label=$label"
  return 1
}
phase=controls
"$tmp/venv/bin/python" qa/present_lifecycle_validate.py selftest
pid=$(adb shell pidof org.raft.qa.present | tr -d '\r')
[[ "$pid" =~ ^[0-9]+$ ]]
require_pid(){
  local actual
  actual=$(adb shell pidof org.raft.qa.present | tr -d '\r')
  [[ "$actual" == "$pid" ]]
}
phase=surface-lifecycle
for gen in 1 2; do
  for frame in 0 1 2; do
    wait_marker "VWL_READY gen=$gen frame=$frame"
    require_pid
    require_fixture_focus "g$gen-frame$frame-before"
    "$tmp/venv/bin/python" qa/present_validate.py capture "$frame"
    require_fixture_focus "g$gen-frame$frame-after"
    case "$frame" in 0) name=baseline;; 1) name=flipped;; 2) name=restored;; esac
    read -r x y < <("$tmp/venv/bin/python" -c 'from PIL import Image; i=Image.open("evidence/vwp-"+__import__("sys").argv[1]+".png"); print(i.width//2,i.height//2)' "$name")
    for suffix in .png -attempts.jsonl -first-mismatch.png; do
      if [[ -f "evidence/vwp-$name$suffix" ]]; then mv "evidence/vwp-$name$suffix" "evidence/vwp-g$gen-$name$suffix"; fi
    done
    if [[ "$frame" != 2 ]]; then adb shell input tap "$x" "$y"; fi
  done
  if [[ "$gen" == 1 ]]; then
    phase=background
    adb shell input keyevent KEYCODE_HOME
    wait_marker "VWL_RELEASE_COMPLETE gen=1"
    wait_marker "VWL_STOP gen=1"
    require_pid
    timeout -k 2s 8s adb shell dumpsys window | tr -d '\r' | awk '/mCurrentFocus=/{print}' > evidence/vwl-background-focus.txt
    [[ $(wc -l < evidence/vwl-background-focus.txt) == 1 ]]
    grep -Eq 'mCurrentFocus=Window\{' evidence/vwl-background-focus.txt
    ! grep -Fq 'org.raft.qa.present/' evidence/vwl-background-focus.txt
    echo "VWL_BACKGROUND_PASS same_pid=true"
    phase=resume
    adb shell am start -W -n org.raft.qa.present/.PresentProbe | tee evidence/vwl-resume.txt
    grep -qi '^Status: ok' evidence/vwl-resume.txt
  fi
done
require_pid
adb logcat -d -s RaftQaPresent:I AndroidRuntime:E > evidence/vwp-runtime.txt
cat evidence/vwp-runtime.txt
phase=validation
"$tmp/venv/bin/python" qa/present_lifecycle_validate.py check "$mode" "$pid"
adb uninstall org.raft.qa.present
echo "VWL_JOB_PASS backend=$mode game=false phone=false"
phase=passed
