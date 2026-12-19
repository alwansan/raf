#!/usr/bin/env bash
# Private player on a clean CI emulator only. Reuse the original exact APK,
# OBB, ABI and clean-device checks. No touch/mouse helper is dispatched.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
cd "$GITHUB_WORKSPACE"
host=clients/IN_GAME_PROOF/touch-menu/input-path-resolution/private_guest_continuous_shared.sh
test "$(git hash-object "$host")" = b2cf1c0111f5e9fd9573e5fe0f89499f0103648c
mkdir -m 700 proof-native-private/source-cases "$RUNNER_TEMP/wm01-scope-safe/gamepad"
runner="$RUNNER_TEMP/pad-guest.sh"
python3 - "$host" "$runner" <<'PY'
from pathlib import Path
import sys
source=Path(sys.argv[1]).read_text()
prefix, boundary, _=source.partition("# New app installation, same private guest.")
assert boundary
assert prefix.count("in touch|mouse)") == 1
assert "RAFT_INDEPENDENT_OBB_STAGE" in prefix and "trap cleanup EXIT" in prefix
Path(sys.argv[2]).write_text(prefix.replace("in touch|mouse)","in gamepad)"))
PY
cat >> "$runner" <<'PAD'
phase=gamepad
test "$ANDROID_SERIAL" = emulator-5554
test "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(adb shell id -u | tr -d '\r')" = 2000
test -c /dev/kvm
bounded pad_root 20s adb root
bounded pad_connect 30s adb wait-for-device
test "$(adb shell id -u | tr -d '\r')" = 0
bounded pad_install 30s adb push "$RUNNER_TEMP/raft-pad" /data/local/tmp/raft-pad
adb shell chmod 755 /data/local/tmp/raft-pad
phase=gamepad_navigation
rc=0
bounded pad_menu 1020s python3 -B clients/IN_GAME_PROOF/pad-menu/drive.py || rc=$?
bounded pad_unroot 30s adb unroot
bounded pad_reconnect 30s adb wait-for-device
test "$(adb shell id -u | tr -d '\r')" = 2000
exit "$rc"
PAD
bash -n "$runner"
if [[ "${1:-}" != --check-only ]]; then
    export RAFT_SOURCE_CASE=gamepad
    timeout --kill-after=20s 3000s bash "$runner"
fi
