#!/usr/bin/env bash
# Lab handoff: verify transferred OBB bytes, not Unity access or rendering.
set -euo pipefail
umask 077
export LC_ALL=C
reject() { printf 'RAFT_OBB_VERIFY status=REJECT phase=%s rc=%s\n' "$1" "$2"; exit 1; }
[[ $# == 4 ]] || reject arguments 2
pkg=$1 version=$2 size=$3 digest=$4
[[ "$pkg" == com.alwansan.raft.androidtest || "$pkg" == org.raft.qa.transport ]] || reject package 2
[[ "$version" =~ ^[1-9][0-9]{0,9}$ && "$size" =~ ^[1-9][0-9]{0,14}$ && "$digest" =~ ^[0-9a-f]{64}$ ]] || reject arguments 2
path="/sdcard/Android/obb/$pkg/main.$version.$pkg.obb"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
call() {
    (ulimit -f 16; exec timeout -k 2s "$1" adb shell -T "$2") > "$tmp/out" 2> "$tmp/err"
}
# Test remote exit propagation, not merely the feature advertisement.
rc=0
call 15s "printf 'RAFT_OBB_STATUS_CONTROL\\n'; exit 7" || rc=$?
printf 'RAFT_OBB_STATUS_CONTROL\n' > "$tmp/expected"
[[ "$rc" == 7 && ! -s "$tmp/err" ]] && cmp -s "$tmp/out" "$tmp/expected" || reject shell_status "$rc"
# Path consists only of a fixed package and validated decimal version.
# Keep the real shell status, both output channels, and exact destination name.
rc=0
call 180s "stat -c %s '$path' && sha256sum '$path'" || rc=$?
[[ "$rc" == 0 && ! -s "$tmp/err" ]] || reject remote_read "$rc"
printf '%s\n%s  %s\n' "$size" "$digest" "$path" > "$tmp/expected"
cmp -s "$tmp/out" "$tmp/expected" || reject bytes_or_destination 0
printf 'RAFT_OBB_VERIFY status=PASS remote_size_and_sha256_exact=true unity_open_verified=false game_verified=false\n'
