#!/usr/bin/env bash
# Same-run original Player observation and at most one verified ordinary touch.
# No fabricated camera, force-load, synthetic game or guessed coordinates.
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
emu_pid=
exec 3>&1
bounded() {
  local label="$1" limit="$2" rc=0
  shift 2
  phase="$label"
  printf 'RAFT_NATIVE_GUEST_BEGIN phase=%s\n' "$label" >&3
  timeout --kill-after=5s "$limit" "$@" || rc=$?
  printf 'RAFT_NATIVE_GUEST_END phase=%s exit=%s\n' "$label" "$rc" >&3
  return "$rc"
}
cleanup() {
  local rc=$?
  if [ -n "$emu_pid" ]; then
    timeout --kill-after=5s 10s adb -s emulator-5554 emu kill >/dev/null 2>&1 || true
    kill "$emu_pid" 2>/dev/null || true
    for i in $(seq 1 5); do
      if ! kill -0 "$emu_pid" 2>/dev/null; then break; fi
      sleep 1
    done
    if kill -0 "$emu_pid" 2>/dev/null; then kill -KILL "$emu_pid" 2>/dev/null || true; fi
    if ! kill -0 "$emu_pid" 2>/dev/null; then wait "$emu_pid" 2>/dev/null || true; fi
  fi
  printf 'RAFT_INDEPENDENT_GUEST_END phase=%s exit=%s\n' "$phase" "$rc"
}
trap cleanup EXIT
sdk="$ANDROID_HOME"
export PATH="$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$sdk/build-tools/35.0.0:$PATH"
phase=guest_dependencies
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
# API30 lavapipe was verified with an authored ARM64-translated Vulkan
# lifecycle fixture. The original game's graphics API must still be observed.
image='system-images;android-30;google_apis;x86_64'
bounded sdk_install 600s sdkmanager "$image" platform-tools emulator 'build-tools;35.0.0' > "$d/sdk-private.log" 2>&1
phase=package_audit
bounded signature 60s apksigner verify "$apk" > "$d/signature-private.log" 2>&1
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
phase=gpu_preflight
bounded gpu_help 30s emulator -help-gpu > "$d/gpu-help-private.log" 2>&1
grep -iw lavapipe "$d/gpu-help-private.log" >/dev/null
phase=emulator_boot
export ANDROID_AVD_HOME="$d/avd"
mkdir "$ANDROID_AVD_HOME"
printf 'no\n' | bounded avd_create 60s avdmanager create avd -n raft-proof -k "$image" -p "$ANDROID_AVD_HOME/raft-proof.avd" --force > "$d/avd-private.log" 2>&1
phase=emulator_boot
emulator -avd raft-proof -partition-size 12288 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > "$d/guest-private.log" 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
booted=0
for i in $(seq 1 100); do
  if [ "$(timeout --kill-after=3s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1;break;fi
  kill -0 "$emu_pid" 2>/dev/null || exit 2
  sleep 5
done
test "$booted" = 1
test "$(bounded api_identity 15s adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(bounded cpu_identity 15s adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
abis="$(bounded abi_list 15s adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
case "$abis" in *arm64-v8a*) ;; *) echo 'RAFT_INDEPENDENT_GUEST arm64TranslationAdvertised=false';exit 2;; esac
printf 'RAFT_NATIVE_GUEST_ENV api=30 host_abi=x86_64 arm64_advertised=true gpu_requested=lavapipe\n'
phase=install
bounded package_badging 60s aapt dump badging "$apk" > "$d/badging-private.log" 2>&1
pkg="$(sed -n "s/^package: name='\([^']*\)'.*/\1/p" "$d/badging-private.log" | head -n1)"
version="$(sed -n "s/^package: .*versionCode='\([0-9]*\)'.*/\1/p" "$d/badging-private.log" | head -n1)"
test "$pkg" = com.alwansan.raft.androidtest
[[ "$version" =~ ^[0-9]+$ ]]
python3 - "$apk" "$obb" "$safe/package-safe.json" <<'PY'
import hashlib,json,sys
from pathlib import Path
q=json.loads(Path(sys.argv[3]).read_text())
for path,k in [(sys.argv[1],"apk_sha256"),(sys.argv[2],"obb_sha256")]:
    with open(path,"rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==q[k]
print("RAFT_NATIVE_GUEST_PACKAGE_REHASH apk=true obb=true")
PY
bounded install 300s adb install "$apk" > "$d/install-private.log" 2>&1
bounded package_dump 20s adb shell dumpsys package "$pkg" > "$d/package-private.log" 2>&1
python3 - "$d/package-private.log" "$safe/guest-environment-safe.json" <<'PY'
import json,re,sys
from pathlib import Path
abis=re.findall(r"(?m)^\s*primaryCpuAbi=(arm64-v8a|x86_64)\s*$",Path(sys.argv[1]).read_text(errors="replace"))
assert abis and set(abis)=={"arm64-v8a"}
q=dict(android_api=30,guest_primary_abi="x86_64",installed_primary_abi="arm64-v8a",arm64_translated_guest=True,requested_gpu="lavapipe",package_rehash_exact=True,graphics_api_proven=False,white_mesh_repair_verified=False)
Path(sys.argv[2]).write_text(json.dumps(q,sort_keys=True)+"\n")
print("RAFT_NATIVE_GUEST_PLATFORM "+json.dumps(q,sort_keys=True))
PY
# Use the exact helper verified in 48521561724 (both small and original-size
# opaque OBB fixture read under a normal app UID). Only this disposable CI
# guest uses temporary adb root; the helper restores shell UID before return.
digest="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["obb_sha256"])' "$safe/package-safe.json")"
[[ "$digest" =~ ^[0-9a-f]{64}$ ]]
bounded obb_stage 900s bash clients/IN_GAME_PROOF/integrated-menu/private_obb_stage.sh "$obb" "$pkg" "$version" "$digest" > "$d/obb-private.log" 2>&1 || {
    rc=$?
    # Only allowlisted aggregate phase markers leave the private log.
    grep -E '^RAFT_OBB_STAGE_(BEGIN phase=[a-z_]+|END phase=[a-z_]+ exit=[0-9]+|EXIT phase=[a-z_]+ exit=[0-9]+)$' "$d/obb-private.log" || true
    exit "$rc"
}
python3 - "$d/obb-private.log" "$safe/obb-stage-safe.json" "$WM01_LAYOUT_RUN_ID" <<'PY'
import json,re,sys
from pathlib import Path
log,out,run=sys.argv[1:]
assert re.fullmatch(r"[0-9]+-[0-9]+",run)
lines=Path(log).read_text(errors="replace").splitlines()
phases="api qemu debug build_type shell_uid package debug_root root_reconnect root_uid backing_parent scoped_directory directory_owner directory_mode obb_push file_owner file_mode labels guest_sha256 debug_unroot shell_reconnect restored_shell_uid".split()
expected=[f"RAFT_OBB_STAGE_END phase={p} exit=0" for p in phases]
actual=[x for x in lines if x.startswith("RAFT_OBB_STAGE_END ")]
assert actual==expected
assert lines.count("RAFT_OBB_STAGE_PASS api=30 qemu=true userdebug=true backing_media=true guest_sha_exact=true shell_uid_restored=true policy_changed=false app_launched=false")==1
assert lines.count("RAFT_OBB_STAGE_EXIT phase=complete exit=0")==1
q=dict(run_id=run,api=30,helper_run=48521561724,guest_sha_exact=True,shell_uid_restored=True,policy_changed=False,stages_passed=len(phases),original_obb_staged=True,original_obb_read_by_app=False,game_runtime=False,white_mesh_repair_verified=False)
Path(out).write_text(json.dumps(q,sort_keys=True)+"\n")
print("RAFT_INDEPENDENT_OBB_STAGE "+json.dumps(q,sort_keys=True))
PY
# New app installation, same private guest. Owner log admission additionally
# requires a fresh startup directory before launch; absence is not assumed.
owner_startup="/sdcard/Android/data/$pkg/files/raft-logs/startup"
owner_fresh=0
if bounded owner_fresh 8s adb shell "test ! -e '$owner_startup'" > "$d/owner-fresh-private.log" 2>&1; then owner_fresh=1; fi
phase=start
bounded log_clear 20s adb logcat -c
bounded launcher 30s adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 > "$d/start-private.log" 2>&1
# Observe the normal startup. Bind Unity markers to the unique live package
# PID before/after each private threadtime snapshot and this CI attempt.
phase=observe
snapshot_pid(){
  local p
  p="$(timeout --kill-after=3s 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
  if [[ "$p" =~ ^[1-9][0-9]*$ ]]; then printf '%s' "$p"; fi
}
python3 clients/IN_GAME_PROOF/guest_receipt.py --self-test
test "$(cat "$d/touch-route-opt-in")" = "$WM01_LAYOUT_RUN_ID"
# Original input is admitted once only by the actual Android-tested witness.
# Even if no point is admitted, keep the passive original runtime observation.
export PYTHONPATH="$GITHUB_WORKSPACE"
bounded original_touch 480s python3 -B clients/IN_GAME_PROOF/touch-menu/private_original_touch_driver.py
touch_pid="$(python3 - "$d/original-touch/pid.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))['pid']
if type(p) is int and p>0:print(p)
PY
)"
for i in $(seq 1 60); do
  sleep 10
  before="$(snapshot_pid)"
  if ! timeout --kill-after=5s 20s adb logcat -d -v threadtime > "$d/runtime-private.log" 2>&1; then
    : > "$d/runtime-private.log"
    before=
  fi
  after="$(snapshot_pid)"
  args=()
  # Require the same original PID from the attempted menu observation through
  # the final scene/callback snapshot. A restarted process cannot prove continuity.
  if [ -n "$touch_pid" ] && [ "$before" = "$touch_pid" ] && [ "$after" = "$touch_pid" ]; then
    args+=(--pid-before "$before" --pid-after "$after")
  else
    before=
    after=
  fi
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
q.update(android_guest=True,android_api=30,requested_emulator_gpu="lavapipe",arm64_translated_guest=True,launcher_command_succeeded=True,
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
    if bounded owner_list 10s adb shell ls -1 "$owner_startup" > "$d/owner-list-private.log" 2> "$d/owner-list-error-private.log"; then
        filename="$(tr -d '\r' < "$d/owner-list-private.log")"
        if [[ "$filename" =~ ^startup-[0-9]{8}T[0-9]{9}-[0-9a-f]{8}\.jsonl$ ]]; then
            if bounded owner_read 15s adb exec-out cat "$owner_startup/$filename" 2> "$d/owner-read-error-private.log" | head -c 262145 > "$d/owner-startup-private.jsonl"; then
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
phase=touch_progression_audit
python3 - "$safe" "$WM01_LAYOUT_RUN_ID" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);run=sys.argv[2]
def read(n):return json.loads((p/n).read_text())
t=read("touch-dispatch-safe.json")
w=read("scene-watch-safe.json")
r=read("runtime-safe.json")
assert t["run_id"]==run and t["dispatch_attempts"] in (0,1)
same_process=bool(w["admitted"] and w["pid_stable"] and r["package_pid_stable_across_snapshot"])
q=dict(run_id=run,dispatch_attempts=t["dispatch_attempts"],tap_transport_success=t["tap_transport_success"],
    same_process_observed=same_process,pre_target_scene_seen=t["pre_target_scene_seen"],
    post_target_scene_seen=bool(same_process and w["target_scene_seen"]),
    post_target_scene_active=bool(same_process and w.get("latest") and w["latest"]["target_active"]),
    post_target_observer_exact=bool(same_process and w["peak_exact"]==1),
    post_target_renderer_enabled=bool(same_process and w["peak_enabled"]==1),
    post_target_stable_callbacks=bool(same_process and r["target_stable_callbacks_admitted"]),
    post_vulkan_observed=bool(same_process and w["vulkan_observed"]),
    target_scene_first_observed_after_touch=bool(t["tap_transport_success"] and t["pre_scene_watch_admitted"] and
        t["pre_target_scene_seen"] is False and same_process and w["target_scene_seen"]),
    original_menu_handler_executed=False,world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,
    white_mesh_repair_verified=False)
(p/"touch-progression-safe.json").write_text(json.dumps(q,sort_keys=True)+"\n")
print("RAFT_INDEPENDENT_TOUCH_PROGRESSION "+json.dumps(q,sort_keys=True))
PY
phase=complete
# Transport and passive camera/scene callbacks do not constitute pixel proof.
