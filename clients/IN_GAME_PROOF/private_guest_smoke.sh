#!/usr/bin/env bash
# Same-run first real Player observation, never an APK delivery. No fabricated
# camera, scene force-load, synthetic game or guessed menu interactions.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
d="$GITHUB_WORKSPACE/proof-native-private"
safe="$RUNNER_TEMP/wm01-scope-safe"
apk="$(find "$d/builds" -type f -name '*.apk' -print -quit)"
test -n "$apk" && test -s "$apk"
test "$(find "$d/builds" -type f -name '*.apk' | wc -l)" -eq 1
obb="$(find "$d/builds" -type f -name '*.obb' -print -quit)"
test -n "$obb" && test -s "$obb"
test "$(find "$d/builds" -type f -name '*.obb' | wc -l)" -eq 1
phase=package_audit
trap 'rc=$?; printf "RAFT_INDEPENDENT_GUEST_END phase=%s exit=%s\n" "$phase" "$rc"; if [ -n "$emu_pid" ]; then kill "$emu_pid" 2>/dev/null || true; fi' EXIT
emu_pid=
sdk="$ANDROID_HOME"
export PATH="$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$sdk/build-tools/35.0.0:$PATH"
phase=guest_dependencies
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
# Reuse the official API35 x86_64 Google APIs image (historical translated
# ARM64 guest); do not claim native ARM64 or Vulkan until observed.
image='system-images;android-35;google_apis;x86_64'
timeout 600s sdkmanager "$image" platform-tools emulator 'build-tools;35.0.0' > "$d/sdk-private.log" 2>&1
phase=package_audit
apksigner verify "$apk" > "$d/signature-private.log" 2>&1
python3 - "$apk" "$obb" "$safe/package-safe.json" <<'PY'
import hashlib,json,sys,zipfile
from pathlib import Path
a,b,o=map(Path,sys.argv[1:])
with zipfile.ZipFile(a) as z:
    names=set(z.namelist())
    assert "lib/arm64-v8a/libunity.so" in names and "lib/arm64-v8a/libil2cpp.so" in names
with zipfile.ZipFile(b) as z:
    assert len(z.namelist())>0
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
q=dict(apk_bytes=a.stat().st_size,obb_bytes=b.stat().st_size,apk_sha256=digest(a),obb_sha256=digest(b),signature_verified=True,arm64_unity_il2cpp_present=True,private_package=True,delivery_authorized=False,runtime_verified=False)
o.write_text(json.dumps(q,sort_keys=True)+"\n")
print("RAFT_INDEPENDENT_PRIVATE_PACKAGE "+json.dumps(q,sort_keys=True))
PY
phase=emulator_boot
export ANDROID_AVD_HOME="$d/avd"
mkdir "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-proof -k "$image" -p "$ANDROID_AVD_HOME/raft-proof.avd" --force > "$d/avd-private.log" 2>&1
emulator -avd raft-proof -partition-size 12288 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > "$d/guest-private.log" 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
booted=0
for i in $(seq 1 100); do
  if [ "$(timeout 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1;break;fi
  kill -0 "$emu_pid" 2>/dev/null || exit 2
  sleep 5
done
test "$booted" = 1
abis="$(adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
case "$abis" in *arm64-v8a*) ;; *) echo 'RAFT_INDEPENDENT_GUEST arm64TranslationAdvertised=false';exit 2;; esac
phase=install
pkg="$(aapt dump badging "$apk" 2>/dev/null | sed -n "s/^package: name='\([^']*\)'.*/\1/p" | head -n1)"
version="$(aapt dump badging "$apk" 2>/dev/null | sed -n "s/^package: .*versionCode='\([0-9]*\)'.*/\1/p" | head -n1)"
test "$pkg" = com.alwansan.raft.androidtest
test -n "$version"
timeout 300s adb install "$apk" > "$d/install-private.log" 2>&1
adb shell mkdir -p "/sdcard/Android/obb/$pkg"
timeout 300s adb push "$obb" "/sdcard/Android/obb/$pkg/main.$version.$pkg.obb" > "$d/obb-private.log" 2>&1
# New app installation, same private guest. Owner log admission additionally
# requires a fresh startup directory before launch; absence is not assumed.
owner_startup="/sdcard/Android/data/$pkg/files/raft-logs/startup"
owner_fresh=0
if timeout 8s adb shell "test ! -e '$owner_startup'" > "$d/owner-fresh-private.log" 2>&1; then owner_fresh=1; fi
phase=start
adb logcat -c
timeout 30s adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 > "$d/start-private.log" 2>&1
# Observe the normal startup. Bind Unity markers to the unique live package
# PID before/after each private threadtime snapshot and this CI attempt.
phase=observe
snapshot_pid(){
  local p
  p="$(timeout 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
  if [[ "$p" =~ ^[1-9][0-9]*$ ]]; then printf '%s' "$p"; fi
}
python3 clients/IN_GAME_PROOF/guest_receipt.py --self-test
for i in $(seq 1 30); do
  sleep 10
  before="$(snapshot_pid)"
  if ! timeout 20s adb logcat -d -v threadtime > "$d/runtime-private.log" 2>&1; then
    : > "$d/runtime-private.log"
    before=
  fi
  after="$(snapshot_pid)"
  args=()
  if [ -n "$before" ]; then args+=(--pid-before "$before"); fi
  if [ -n "$after" ]; then args+=(--pid-after "$after"); fi
  python3 clients/IN_GAME_PROOF/guest_receipt.py --log "$d/runtime-private.log" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --out "$d/callback-audit-private.json" > "$d/callback-audit-private.log"
  if python3 - "$d/callback-audit-private.json" <<'PY'
import json,sys
sys.exit(0 if json.load(open(sys.argv[1]))['target_stable_callbacks_admitted'] else 1)
PY
  then break; fi
done
python3 - "$d/callback-audit-private.json" "$safe/runtime-safe.json" <<'PY'
import json,sys
from pathlib import Path
q=json.loads(Path(sys.argv[1]).read_text())
q.update(android_guest=True,arm64_translated_guest=True,launcher_command_succeeded=True,
    original_game_started=q['unity_process_log_observed'],
    target_observer_ready=q['target_ready_count']>0,
    target_camera_submission=q['target_submission_count']>0,
    target_stable_callbacks=q['target_stable_callbacks_admitted'],
    target_binding_rejected=q['target_rejection_count']>0,
    vulkan_callback_claim_admitted=q['target_stable_callbacks_admitted'])
# Process-scoped Unity log observation is not world entry or actual GPU draw.
Path(sys.argv[2]).write_text(json.dumps(q,sort_keys=True)+'\n')
print('RAFT_INDEPENDENT_RUNTIME_STARTUP '+json.dumps(q,sort_keys=True))
PY
# Classify additional distinct observations from the same final PID snapshot.
phase=reachability_audit
python3 -B -m clients.IN_GAME_PROOF.scene_watch_receipt --log "$d/runtime-private.log" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --out "$safe/scene-watch-safe.json"
python3 -B -m clients.IN_GAME_PROOF.menu_route_receipt guest --log "$d/runtime-private.log" --run-id "$WM01_LAYOUT_RUN_ID" "${args[@]}" --build "$safe/menu-build-safe.json" --out "$safe/menu-runtime-safe.json"
# Read at most one bounded startup JSONL from the fresh app-owned directory.
# No guest-controlled filenames, payloads, paths or stderr reach public logs.
phase=owner_startup_audit
owner_args=()
if [ "$owner_fresh" = 1 ]; then owner_args+=(--fresh); fi
: > "$d/owner-startup-private.jsonl"
owner_before="$(snapshot_pid)"
if [ "$owner_fresh" = 1 ] && [ -n "$after" ] && [ "$owner_before" = "$after" ]; then
    if timeout 10s adb shell ls -1 "$owner_startup" > "$d/owner-list-private.log" 2> "$d/owner-list-error-private.log"; then
        filename="$(tr -d '\r' < "$d/owner-list-private.log")"
        if [[ "$filename" =~ ^startup-[0-9]{8}T[0-9]{9}-[0-9a-f]{8}\.jsonl$ ]]; then
            if timeout 15s adb exec-out cat "$owner_startup/$filename" 2> "$d/owner-read-error-private.log" | head -c 262145 > "$d/owner-startup-private.jsonl"; then
                owner_args+=(--single)
            else
                : > "$d/owner-startup-private.jsonl"
            fi
        fi
    fi
fi
owner_after="$(snapshot_pid)"
if [ -n "$before" ] && [ "$before" = "$after" ] && [ "$owner_before" = "$after" ] && [ "$owner_after" = "$after" ]; then owner_args+=(--pid-stable); fi
python3 -B -m clients.IN_GAME_PROOF.owner_startup_receipt --log "$d/owner-startup-private.jsonl" --watch "$safe/scene-watch-safe.json" --run-id "$WM01_LAYOUT_RUN_ID" "${owner_args[@]}" --out "$safe/owner-startup-safe.json"
phase=complete
# This job is not a successful repair proof, even if callbacks were observed.
