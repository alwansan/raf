#!/usr/bin/env bash
# CI-only, disposable Android 11 Google APIs emulator. Never use on a device.
# Stage the package's own OBB using the debug emulator's backing media directory.
# No policy changes, app permission grants, system file edits, or game launch.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
test "${ANDROID_SERIAL:-}" = emulator-5554
test "$#" = 4
obb="$1"; pkg="$2"; version="$3"; digest="$4"
test -s "$obb"
test "$pkg" = com.alwansan.raft.androidtest
[[ "$version" =~ ^[0-9]+$ ]] && [[ "$digest" =~ ^[0-9a-f]{64}$ ]]
test "$(sha256sum "$obb" | cut -d' ' -f1)" = "$digest"
exec 3>&1
phase=identity
root_requested=0
bounded() {
    local label="$1" limit="$2" rc=0
    shift 2
    phase="$label"
    printf 'RAFT_OBB_STAGE_BEGIN phase=%s\n' "$label" >&3
    timeout --kill-after=5s "$limit" "$@" || rc=$?
    printf 'RAFT_OBB_STAGE_END phase=%s exit=%s\n' "$label" "$rc" >&3
    return "$rc"
}
guest() { local label="$1" limit="$2"; shift 2; bounded "$label" "$limit" adb -s emulator-5554 "$@"; }
finish() {
    local rc=$?
    if [ "$root_requested" = 1 ]; then
        timeout --kill-after=5s 25s adb -s emulator-5554 unroot >/dev/null 2>&1 || true
        timeout --kill-after=5s 30s adb -s emulator-5554 wait-for-device >/dev/null 2>&1 || true
    fi
    printf 'RAFT_OBB_STAGE_EXIT phase=%s exit=%s\n' "$phase" "$rc"
}
trap finish EXIT
test "$(guest api 15s shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(guest qemu 15s shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(guest debug 15s shell getprop ro.debuggable | tr -d '\r')" = 1
test "$(guest build_type 15s shell getprop ro.build.type | tr -d '\r')" = userdebug
test "$(guest shell_uid 15s shell id -u | tr -d '\r')" = 2000
test -n "$(guest package 15s shell pm path "$pkg" | tr -d '\r' | grep '^package:')"
root_requested=1
guest debug_root 25s root >/dev/null
guest root_reconnect 40s wait-for-device >/dev/null
test "$(guest root_uid 15s shell id -u | tr -d '\r')" = 0
base=/data/media/0/Android/obb
dir="$base/$pkg"
target="$dir/main.$version.$pkg.obb"
guest backing_parent 15s shell test -d "$base"
guest scoped_directory 20s shell mkdir -p "$dir"
guest directory_owner 20s shell chown media_rw:media_rw "$dir"
guest directory_mode 20s shell chmod 0775 "$dir"
guest obb_push 480s push "$obb" "$target" >/dev/null
guest file_owner 20s shell chown media_rw:media_rw "$target"
guest file_mode 20s shell chmod 0664 "$target"
guest labels 30s shell restorecon -R "$dir"
actual="$(guest guest_sha256 180s shell sha256sum "$target" | tr -d '\r' | cut -d' ' -f1)"
test "$actual" = "$digest"
guest debug_unroot 25s unroot >/dev/null
guest shell_reconnect 40s wait-for-device >/dev/null
test "$(guest restored_shell_uid 15s shell id -u | tr -d '\r')" = 2000
root_requested=0
phase=complete
printf 'RAFT_OBB_STAGE_PASS api=30 qemu=true userdebug=true backing_media=true guest_sha_exact=true shell_uid_restored=true policy_changed=false app_launched=false\n'
