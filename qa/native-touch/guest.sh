#!/usr/bin/env bash
# Run on an empty disposable API 30 emulator after verifying the signed build.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/feature/android-native-port
test "$GITHUB_ACTIONS" = true
test "$#" = 2
apk=$1
obb=$2
test -s "$apk" && test -s "$obb"
export ANDROID_SERIAL=emulator-5554
pkg=com.alwansan.raft.androidtest
test "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
adb shell getprop ro.product.cpu.abilist | grep -qw arm64-v8a
test -z "$(adb shell pm list packages "$pkg" | tr -d '\r')"
tools=$(find "$ANDROID_HOME/build-tools" -name apksigner -type f | sort -V | tail -1)
"$tools" verify "$apk"
badging=$(dirname "$tools")/aapt
"$badging" dump badging "$apk" > "$RUNNER_TEMP/trial-badging.txt"
line=$(head -1 "$RUNNER_TEMP/trial-badging.txt")
[[ "$line" == "package: name='$pkg' "* ]]
version=$(sed -n "s/.*versionCode='\\([0-9]*\\)'.*/\\1/p" <<< "$line")
[[ "$version" =~ ^[0-9]+$ ]]
timeout 300s adb install "$apk"
installed=$(adb shell pm path "$pkg" | tr -d '\r' | sed -n 's/^package://p')
[[ "$installed" =~ ^/data/app/[a-zA-Z0-9_./=~-]+/base.apk$ ]]
test "$(adb shell sha256sum "$installed" | cut -d' ' -f1)" = "$(sha256sum "$apk" | cut -d' ' -f1)"
adb shell dumpsys package "$pkg" > "$RUNNER_TEMP/trial-package.txt"
grep -q 'primaryCpuAbi=arm64-v8a' "$RUNNER_TEMP/trial-package.txt"
digest=$(sha256sum "$obb" | cut -d' ' -f1)
timeout 900s bash qa/native-touch/stage_obb.sh "$obb" "$pkg" "$version" "$digest"
test "$(adb shell id -u | tr -d '\r')" = 2000
echo NATIVE_TOUCH_INSTALL signed=true apk_digest_match=true obb_digest_match=true
trial=0
timeout 1080s python3 -B qa/native-touch/drive.py || trial=$?
diagnostic=0
timeout 100s python3 -B qa/native-touch/diagnostics.py || diagnostic=$?
if (( trial != 0 )); then exit "$trial"; fi
exit "$diagnostic"
