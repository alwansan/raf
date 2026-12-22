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
        # The AVD can still write state after adb acknowledges shutdown.
        # Wait for the launched child before removing its private data.
        if ! timeout 15s tail --pid="$pid" -f /dev/null -s 0.2; then
            kill "$pid" 2>/dev/null || true
            timeout 5s tail --pid="$pid" -f /dev/null -s 0.2 || kill -KILL "$pid" 2>/dev/null || true
        fi
        wait "$pid" 2>/dev/null || true
    fi
    # A helper can briefly outlive the emulator. Keep genuine cleanup errors visible.
    for attempt in 1 2 3; do
        if rm -rf -- "$root"; then break; fi
        if [[ "$attempt" == 3 ]]; then
            echo 'NATIVE_GUEST_CLEANUP_FAILED' >&2
            if [[ "$rc" == 0 ]]; then rc=1; fi
            break
        fi
        sleep 1
    done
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
    if [[ "${RAFT_EDITOR_PROBE:-0}" == 1 ]]; then
        timeout 150s bash qa/native-touch/editor_probe.sh
    fi
    echo 'NATIVE_GUEST_TRANSPORT_ONLY game_installed=false'
    exit 0
fi
test "$#" = 2
timeout --kill-after=20s 2600s bash qa/native-touch/guest.sh "$1" "$2"
