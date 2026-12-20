#!/usr/bin/env bash
# Exercise the actual EXIT trap without KVM, Unity or an Android SDK.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sandbox=$(mktemp -d)
trap 'rm -rf -- "$sandbox"' EXIT
sed -n '/^cleanup() {$/,/^trap cleanup EXIT$/p' "$here/emulator.sh" > "$sandbox/trap.sh"
grep -qx 'trap cleanup EXIT' "$sandbox/trap.sh"
export ANDROID_SERIAL=emulator-test
export PATH="$sandbox:$PATH"
printf '#!/bin/sh\nexit 0\n' > "$sandbox/adb"
chmod +x "$sandbox/adb"
for expected in 0 23; do
    export root="$sandbox/guest-$expected"
    mkdir -p "$root/avds/test.avd"
    status=0
    bash -euo pipefail -c '
        source "$1"
        (sleep .25; echo done > "$root/avds/test.avd/state"; echo finished > "$root.done") &
        pid=$!
        exit "$2"
    ' _ "$sandbox/trap.sh" "$expected" || status=$?
    test "$status" = "$expected"
    test -s "$root.done"
    test ! -e "$root"
done
for failures in 1 3; do
    export root="$sandbox/retry-$failures"
    mkdir "$root"
    status=0
    bash -euo pipefail -c '
        pid=
        attempts=0
        rm() {
            attempts=$((attempts+1))
            if (( attempts <= limit )); then return 1; fi
            command rm "$@"
        }
        limit=$2
        source "$1"
        exit 0
    ' _ "$sandbox/trap.sh" "$failures" || status=$?
    if [[ "$failures" == 1 ]]; then
        test "$status" = 0
        test ! -e "$root"
    else
        test "$status" = 1
        test -d "$root"
    fi
done
echo 'RAFT_CLEANUP_PASS late_writer=true exit_preserved=true retry=true permanent_failure_detected=true'
