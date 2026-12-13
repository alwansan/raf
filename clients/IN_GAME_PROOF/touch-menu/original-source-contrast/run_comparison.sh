#!/usr/bin/env bash
# Two independently installed original players, one exact candidate, no repeat.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
base="$GITHUB_WORKSPACE/proof-native-private"
safe="$RUNNER_TEMP/wm01-scope-safe"
dir=clients/IN_GAME_PROOF/touch-menu/original-source-contrast
mkdir -m 700 "$base/source-cases" "$safe/touch" "$safe/mouse"
rcs=()
for trial in touch mouse; do
    # Do not send any input if the prior guest is still attached.
    if adb devices | grep -q '^emulator-5554[[:space:]]'; then
        echo "RAFT_ORIGINAL_SOURCE_CASE_BLOCK trial=$trial kind=prior_guest_present"
        rcs+=(125)
        continue
    fi
    echo "RAFT_ORIGINAL_SOURCE_CASE_BEGIN trial=$trial clean_avd=true"
    rc=0
    RAFT_SOURCE_CASE="$trial" timeout --kill-after=20s 3000s bash "$dir/private_guest_continuous.sh" || rc=$?
    rcs+=("$rc")
    echo "RAFT_ORIGINAL_SOURCE_CASE_END trial=$trial exit=$rc"
    # The guest wrapper owns its emulator and collector. Confirm disconnect
    # before deleting only that trial's AVD; retain evidence for final audit.
    for i in $(seq 1 20); do
        if ! adb devices | grep -q '^emulator-5554[[:space:]]'; then break;fi
        sleep 1
    done
    if adb devices | grep -q '^emulator-5554[[:space:]]'; then
        echo "RAFT_ORIGINAL_SOURCE_CASE_BLOCK trial=$trial kind=guest_not_disconnected"
        rcs[-1]=125
        continue
    fi
    rm -rf "$base/source-cases/$trial/avd"
done
PYTHONPATH="$GITHUB_WORKSPACE" python3 -B "$dir/compare_cases.py" "${rcs[@]}"
