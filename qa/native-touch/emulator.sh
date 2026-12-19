#!/usr/bin/env bash
# Isolated CI only. The dry run exercises launch and graphics prerequisites only.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/feature/android-native-port
test "$GITHUB_ACTIONS" = true
test -c /dev/kvm
sdk="${ANDROID_HOME:?}"
export PATH="$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$PATH"
export ANDROID_SERIAL=emulator-5554
root=$(mktemp -d "$RUNNER_TEMP/native-guest.XXXXXXXX")
export ANDROID_AVD_HOME="$root/avds"
mkdir -m 700 "$ANDROID_AVD_HOME"
pid=
cleanup() {
    rc=$?
    trap - EXIT
    if test -n "$pid"; then
        timeout 15s adb -s "$ANDROID_SERIAL" emu kill >/dev/null 2>&1 || true
        kill "$pid" 2>/dev/null || true
    fi
    rm -rf -- "$root"
    exit "$rc"
}
trap cleanup EXIT
sudo chmod a+rw /dev/kvm
image='system-images;android-30;google_apis;x86_64'
timeout 600s sdkmanager "$image" platform-tools emulator 'platforms;android-30' 'build-tools;35.0.0' > "$root/sdk.log" 2>&1
timeout 30s adb start-server
devices=$(timeout 20s adb devices)
test -z "$(tail -n +2 <<< "$devices" | tr -d '[:space:]')"
printf 'no\n' | timeout 90s avdmanager create avd -n raft-trial -k "$image" -p "$ANDROID_AVD_HOME/raft-trial.avd" --force > "$root/avd.log" 2>&1
emulator -avd raft-trial -partition-size 12288 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > "$root/emu.log" 2>&1 &
pid=$!
timeout 300s adb wait-for-device
timeout 300s adb shell 'until [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done'
kill -0 "$pid"
test "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
adb shell getprop ro.product.cpu.abilist | grep -qw arm64-v8a
adb shell pm list features | grep -q 'android.hardware.vulkan.version'
test "$(adb shell id -u | tr -d '\r')" = 2000
echo 'NATIVE_GUEST_BOOT_PASS api=30 arm64_advertised=true vulkan_advertised=true'
if [[ "$#" = 1 && "$1" = --boot-only ]]; then
    echo 'NATIVE_GUEST_TRANSPORT_ONLY game_installed=false'
    exit 0
fi
test "$#" = 2
timeout --kill-after=20s 2600s bash qa/native-touch/guest.sh "$1" "$2"
