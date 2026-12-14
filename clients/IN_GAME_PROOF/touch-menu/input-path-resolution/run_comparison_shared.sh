#!/usr/bin/env bash
# Two independently installed original players, one exact candidate, no repeat.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
base="$GITHUB_WORKSPACE/proof-native-private"
safe="$RUNNER_TEMP/wm01-scope-safe"
dir=clients/IN_GAME_PROOF/touch-menu/original-source-contrast
v=clients/IN_GAME_PROOF/touch-menu/input-path-resolution
sdk="${ANDROID_HOME:?}"
export PATH="$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$sdk/build-tools/35.0.0:$PATH"
test -s "$base/source-helper/helper.apk" && test -s "$base/source-helper/hash-private"
sha256sum -c --status "$base/source-helper/hash-private"
mkdir -m 700 "$base/source-cases" "$safe/touch" "$safe/mouse"
# Return 0 only on confirmed absence. ADB errors never count as clean.
guest_absent() {
    local devices
    devices="$(timeout 20s adb devices 2>/dev/null)" || return 2
    if [[ "$devices" == "List of devices attached" || "$devices" == $'List of devices attached\n' ]]; then return 0; fi
    return 1
}
rcs=()
for trial in touch mouse; do
    # Do not send any input if the prior guest is still attached.
    if ! guest_absent; then
        echo "RAFT_ORIGINAL_SOURCE_CASE_BLOCK trial=$trial kind=prior_guest_present"
        rcs+=(125)
        continue
    fi
    echo "RAFT_ORIGINAL_SOURCE_CASE_BEGIN trial=$trial clean_avd=true"
    rc=0
    RAFT_SOURCE_CASE="$trial" timeout --kill-after=20s 3000s bash "$v/private_guest_continuous_shared.sh" || rc=$?
    rcs+=("$rc")
    echo "RAFT_ORIGINAL_SOURCE_CASE_END trial=$trial exit=$rc"
    # The guest wrapper owns its emulator and collector. Confirm disconnect
    # before deleting only that trial's AVD; retain evidence for final audit.
    for i in $(seq 1 20); do
        if guest_absent; then break;fi
        sleep 1
    done
    if ! guest_absent; then
        echo "RAFT_ORIGINAL_SOURCE_CASE_BLOCK trial=$trial kind=guest_not_disconnected"
        rcs[-1]=125
        continue
    fi
    rm -rf "$base/source-cases/$trial/avd"
done
PYTHONPATH="$GITHUB_WORKSPACE" python3 -B "$dir/compare_cases.py" "${rcs[@]}"
