#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
[[ "${GITHUB_REF:-}" == refs/heads/qa/android-visual-validation ]]
[[ "$(git rev-parse HEAD)" == "${GITHUB_SHA:?}" ]]
[[ "$(uname -m)" == x86_64 ]]
d="$PWD/qa/android-visual-validation/water"
out="$PWD/evidence-water"
mkdir -p "$out"
tmp=$(mktemp -d)
phase=setup
cleanup() {
  rc=$?
  printf 'phase=%s\nexit=%s\n' "$phase" "$rc" > "$out/result.txt"
  if [[ -n "${emu_pid:-}" ]]; then
    if [[ $(timeout 5 adb get-state 2>/dev/null || true) == device ]]; then
      timeout 15 adb logcat -d -s RaftWaterQA:I > "$out/last-fixture.log" 2>&1 || true
    fi
    kill "$emu_pid" 2>/dev/null || true
    if (( rc != 0 )); then tail -n 70 "$out/emulator.log" || true; fi
  fi
  rm -rf "$tmp"
}
trap cleanup EXIT
exec > >(tee "$out/runner.log") 2>&1
printf 'head=%s\nrun_id=%s\nrun_attempt=%s\nhost_arch=%s\nscope=authored-only\nbackend_requested=Vulkan_compute_GLES_visual\n' \
  "$GITHUB_SHA" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" "$(uname -m)" > "$out/provenance.txt"
phase=sdk
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
image='system-images;android-35;google_apis;x86_64'
sdkmanager "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
printf 'avd_image=%s\n' "$image" >> "$out/provenance.txt"
cp "$root/system-images/android-35/google_apis/x86_64/source.properties" "$out/avd-image.properties"
qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64"
test -x "$qemu"
ldd "$qemu" > "$out/qemu-dependencies.txt"
if grep -Fq 'libpulse.so.0 => not found' "$out/qemu-dependencies.txt"; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends libpulse0
fi
emulator -version > "$out/emulator-version.txt" 2>&1
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check | tee "$out/kvm-check.txt"
phase=avd
avd_root="$tmp/avd-root"
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-water -k "$image" -p "$ANDROID_AVD_HOME/raft-water.avd" --force
test -s "$ANDROID_AVD_HOME/raft-water.ini"
test -s "$ANDROID_AVD_HOME/raft-water.avd/config.ini"
emulator -list-avds | grep -Fx raft-water
phase=build
bt="$root/build-tools/35.0.0"
jar="$root/platforms/android-35/android.jar"
mkdir "$tmp/classes" "$tmp/dex"
javac --release 8 -cp "$jar" -d "$tmp/classes" "$d/WaterProbe.java"
mapfile -t classes < <(find "$tmp/classes" -name '*.class' -type f | sort)
"$bt/d8" --min-api 23 --lib "$jar" --output "$tmp/dex" "${classes[@]}"
"$bt/aapt2" link -o "$tmp/unsigned.apk" -I "$jar" --manifest "$d/AndroidManifest.xml"
(cd "$tmp/dex"; zip -q "$tmp/unsigned.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/unsigned.apk" "$tmp/aligned.apk"
keytool -genkeypair -keystore "$tmp/fixture.jks" -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=Ephemeral Authored QA' >/dev/null 2>&1
"$bt/apksigner" sign --ks "$tmp/fixture.jks" --ks-pass pass:android --out "$out/water-authored.apk" "$tmp/aligned.apk"
(cd "$out"; sha256sum water-authored.apk > SHA256SUMS)
"$bt/apksigner" verify --print-certs "$out/water-authored.apk" > "$out/apk-signature.txt"
"$bt/aapt2" dump badging "$out/water-authored.apk" > "$out/apk-badging.txt"
unzip -Z1 "$out/water-authored.apk" > "$out/apk-members.txt"
grep -Fx classes.dex "$out/apk-members.txt"
if grep -E '^lib/|^assets/' "$out/apk-members.txt"; then echo 'unexpected native code or assets'; exit 2; fi
python3 -m venv "$tmp/venv"
"$tmp/venv/bin/python" -m pip -q install 'Pillow==11.3.0'
phase=ui-control-self-test
"$tmp/venv/bin/python" "$PWD/qa/android-visual-validation/fire34/prepare_ui.py" --self-test | tee "$out/ui-self-test.txt"
phase=boot
emulator -avd raft-water -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > "$out/emulator.log" 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS+420))
booted=0
while (( SECONDS < deadline )); do
  kill -0 "$emu_pid" || exit 2
  if [[ $(timeout 8 adb get-state 2>/dev/null || true) == device ]] &&
     [[ $(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true) == 1 ]]; then
    booted=1; break
  fi
  sleep 2
done
(( booted == 1 ))
guest=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')
[[ "$guest" == x86_64 ]]
{
  printf 'guest_abi=%s\n' "$guest"
  adb shell getprop ro.product.cpu.abilist
  adb shell getprop ro.build.fingerprint
  adb shell getprop ro.build.version.sdk
  adb shell wm size
  adb shell wm density
  printf 'gpu_launch=swiftshader\napp_packaged_abi=DEX_ONLY_NO_NATIVE_LIBRARIES\n'
} > "$out/device.txt"
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
phase=vulkan-compute
bash "$d/compute.sh" "$root" "$tmp" "$out"
phase=readback-bridge
"$tmp/venv/bin/python" "$d/bridge.py" "$out" > "$tmp/texture-arguments.txt"
read -r normal sentinel < "$tmp/texture-arguments.txt"
[[ "$normal" =~ ^[0-9a-f]{128}$ && "$sentinel" =~ ^[0-9a-f]{128}$ ]]
phase=install
pkg=org.raft.qa.water
adb install "$out/water-authored.apk" | tee "$out/install.txt"
grep -Fx Success < <(tr -d '\r' < "$out/install.txt")
adb shell dumpsys package "$pkg" | grep -E 'primaryCpuAbi=|secondaryCpuAbi=|versionCode=|versionName=' > "$out/package-abi.txt"
wait_frame() {
  for i in {1..35}; do
    adb logcat -d -s RaftWaterQA:I > "$tmp/frame.log"
    grep -Fq "FRAME stage=$1 " "$tmp/frame.log" && return
    sleep 1
  done
  return 1
}
for rep in 1 2; do
  phase="repeat-$rep-launch"
  adb shell am force-stop "$pkg"
  adb logcat -c
  adb shell am start -W -n "$pkg/.WaterProbe" --es normal "$normal" --es sentinel "$sentinel" | tee "$out/r$rep-launch.txt"
  grep -qi '^Status: ok' "$out/r$rep-launch.txt"
  wait_frame 0
  pid=$(adb shell pidof "$pkg" | tr -d '\r')
  [[ "$pid" =~ ^[0-9]+$ ]]
  printf 'pid=%s\n' "$pid" > "$out/r$rep-adb.txt"
  phase="repeat-$rep-ui-preparation"
  sleep 1
  "$tmp/venv/bin/python" "$PWD/qa/android-visual-validation/fire34/prepare_ui.py" --out "$out" --repeat "$rep"
  adb logcat -d -s RaftWaterQA:I > "$tmp/frame.log"
  if grep -Eq 'TOUCH stage=|FRAME stage=[12] ' "$tmp/frame.log"; then
    echo 'UI preparation unexpectedly advanced fixture stage'; exit 2
  fi
  [[ "$(adb shell pidof "$pkg" | tr -d '\r')" == "$pid" ]]
  for stage in 0 1 2; do
    phase="repeat-$rep-stage-$stage"
    if (( stage > 0 )); then
      printf 'tap=%s,%s stage=%s\n' "$x" "$y" "$stage" >> "$out/r$rep-adb.txt"
      adb shell input tap "$x" "$y"
      wait_frame "$stage"
    fi
    sleep 1
    [[ "$(adb shell pidof "$pkg" | tr -d '\r')" == "$pid" ]]
    adb exec-out screencap -p > "$out/r$rep-s$stage.png"
    if (( stage == 0 )); then
      read -r x y < <("$tmp/venv/bin/python" -c 'from PIL import Image; import sys; i=Image.open(sys.argv[1]); print(i.width//2, i.height//2)' "$out/r$rep-s0.png")
    fi
  done
  adb logcat -d -s RaftWaterQA:I > "$out/r$rep-fixture.log"
done
phase=verify
"$tmp/venv/bin/python" "$d/check.py" "$out"
phase=passed
