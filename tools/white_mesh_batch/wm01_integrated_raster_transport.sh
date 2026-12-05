#!/usr/bin/env bash
# Private same-run integrated A/B/A 56-frame raster bundles. No original bytes in CI logs.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/experiment/white-mesh-batch && "$(uname -m)" == x86_64 ]]
umask 077
apk="$(realpath "${1:?APK}")";priv="$(realpath "${2:?private input}")";run="${3:?run}";build="$(realpath "${4:?build receipt}")"
gpu=lavapipe;android_api=30;pkg=org.raft.qa.wm01native;remote=files/wm01-private;phase=setup
mode="${5:-actual}";[[ "$mode" == actual || "$mode" == control || "$mode" == mesh ]]
printf '%s\n' "$android_api" >"$priv/requested-android-api"
test -f "$priv/bundle" && test -f "$priv/integrated-bundle" && test -f "$priv/input.json" && test ! -e "$priv/receipt.json"
if [[ "$mode" == mesh ]];then test -f "$priv/mesh-bundle";else test ! -e "$priv/mesh-bundle";fi
apk_sha=$(sha256sum "$apk"|cut -d ' ' -f1)
printf '%s\n' "$apk_sha" >"$priv/apk-sha256"
python3 - "$priv/input.json" "$mode" <<'PY'
import json,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
assert r.get("transport_control") is (sys.argv[2]=="control")
assert r.get("mesh_probe",False) is (sys.argv[2]=="mesh")
PY
python3 - "$build" "$run" "$apk_sha" <<'PY'
import json,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text());b=r["build"]
assert r["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and r["run_id"]==sys.argv[2] and b["probe_mode"]=="bundle" and b["graphics_api"]=="Vulkan" and b["apk_sha256"]==sys.argv[3]
PY
cleanup(){
  rc=$?
  if [[ -n "${emu_pid:-}" ]];then
    timeout 15 adb logcat -b all -d -v threadtime -t 20000 >"$priv/guest-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys activity exit-info "$pkg" >"$priv/exit-info-private.log" 2>&1 || true
    timeout 5 adb shell pidof "$pkg" >"$priv/pid-private.log" 2>&1 || true
    python3 -B -m tools.white_mesh_batch.wm01_guest_exit_diag "$priv" "$phase" "$rc" "$gpu" --mode "$mode" || true
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true
    kill "$emu_pid" 2>/dev/null || true;wait "$emu_pid" 2>/dev/null || true
  fi
  if [[ -n "${avd_root:-}" ]];then rm -rf "$avd_root";fi
  printf 'WM01_ACTUAL_RUNTIME_TRANSPORT_EXIT phase=%s rc=%s\n' "$phase" "$rc"
}
trap cleanup EXIT
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
phase=sdk
image="system-images;android-$android_api;google_apis;x86_64"
bash tools/white_mesh_batch/wm01_sdkmanager_retry.sh "$priv/sdk" "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator >"$priv/sdk-private.log" 2>&1
qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64";test -x "$qemu"
if ldd "$qemu" | grep -Fq 'libpulse.so.0 => not found';then sudo apt-get update -qq && sudo apt-get install -y --no-install-recommends libpulse0;fi
phase=apk
"$root/build-tools/35.0.0/apksigner" verify "$apk" >"$priv/signature.log" 2>&1
python3 - "$apk" <<'PY'
import sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    libs={p.split("/")[1] for p in z.namelist() if p.startswith("lib/") and p.endswith(".so")}
    assert libs=={"x86_64"} and "lib/x86_64/libunity.so" in z.namelist() and "lib/x86_64/libil2cpp.so" in z.namelist()
PY
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]];then sudo setfacl -m "u:$(id -un):rw" /dev/kvm;fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check >"$priv/kvm.log" 2>&1
emulator -help-gpu >"$priv/gpu-help.log" 2>&1
grep -iw "$gpu" "$priv/gpu-help.log" >/dev/null
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android" ANDROID_SDK_HOME="$avd_root"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME" ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n wm01 -k "$image" -p "$ANDROID_AVD_HOME/wm01.avd" --force >"$priv/avd.log" 2>&1
phase=boot
emulator -avd wm01 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$gpu" -accel on >"$priv/emulator.log" 2>&1 &
emu_pid=$!;export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS+420))
while ((SECONDS<deadline));do
  kill -0 "$emu_pid"
  if [[ "$(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]];then break;fi
  sleep 2
done
[[ "$(timeout 8 adb shell getprop sys.boot_completed | tr -d '\r')" == 1 ]]
[[ "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" == x86_64 ]]
phase=guest_api
adb shell getprop ro.build.version.sdk | tr -d '\r' >"$priv/observed-android-api"
[[ "$(cat "$priv/observed-android-api")" == "$android_api" ]]
# Feature listings and vkjson are capability reports, not device execution.
timeout 15 adb shell pm list features >"$priv/features-private.log" 2>&1 || true
timeout 20 adb shell cmd gpu vkjson >"$priv/vkjson-private.log" 2>&1 || true
phase=install
timeout 120 adb install "$apk" >"$priv/install.log" 2>&1
grep -Fx Success "$priv/install.log" >/dev/null
phase=app_private_access
timeout 10 adb shell run-as "$pkg" id >"$priv/run-as-private.log" 2>&1
touch "$priv/run-as-admitted"
phase=resolve_launcher
adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" >"$priv/resolve-private.log" 2>&1
grep -Fx "$pkg/com.unity3d.player.UnityPlayerActivity" "$priv/resolve-private.log" >/dev/null
touch "$priv/launcher-resolved"
phase=launch
adb logcat -b all -c
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 30 adb shell am start -S -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n "$pkg/com.unity3d.player.UnityPlayerActivity" >"$priv/launch.log" 2>&1
grep -qi '^Status: ok' "$priv/launch.log"
phase=app_ready
deadline=$((SECONDS+180))
while ((SECONDS<deadline));do
  timeout 5 adb shell pidof "$pkg" >>"$priv/pid-history-private.log" 2>/dev/null || true
  if timeout 5 adb exec-out run-as "$pkg" cat "$remote/ready" >"$priv/ready-candidate" 2>/dev/null && [[ "$(cat "$priv/ready-candidate")" == WM01_READY_V1 ]];then
    mv "$priv/ready-candidate" "$priv/ready";break
  fi
  sleep 2
done
test -f "$priv/ready"
phase=input_publish
publish(){
  local name="$1" tag="$2" local_hash guest_hash
  case "$name:$tag" in bundle:bundle|integrated-bundle:integrated|input.json:input|mesh-bundle:mesh) ;; *) return 1;; esac
  local_hash=$(sha256sum "$priv/$name"|cut -d ' ' -f1)
  # Do not depend on exec-in support or guest sha256sum formatting. Disable
  # PTY for arbitrary binary data, check the remote shell exit, then stream
  # back the exact temporary file and compare independently on the host.
  phase="publish_${tag}_write"
  timeout 90 adb shell -T "run-as $pkg sh -c 'umask 077; test ! -e $remote/$name.tmp && test ! -e $remote/$name && cat > $remote/$name.tmp'" <"$priv/$name" >"$priv/push-$name.log" 2>&1
  printf 'WM01_TRANSPORT_CHECKPOINT file=%s step=write status=PASS\n' "$tag"
  phase="publish_${tag}_readback"
  timeout 90 adb exec-out run-as "$pkg" cat "$remote/$name.tmp" >"$priv/readback-$tag.private" 2>"$priv/readback-$tag.log"
  guest_hash=$(sha256sum "$priv/readback-$tag.private"|cut -d ' ' -f1)
  phase="publish_${tag}_compare"
  [[ "$guest_hash" == "$local_hash" ]] || return 1
  cmp -s "$priv/$name" "$priv/readback-$tag.private" || return 1
  printf 'WM01_TRANSPORT_CHECKPOINT file=%s step=byte_compare status=PASS\n' "$tag"
  phase="publish_${tag}_rename"
  timeout 10 adb shell -T "run-as $pkg sh -c 'test ! -e $remote/$name && mv $remote/$name.tmp $remote/$name'" >"$priv/rename-$tag.log" 2>&1
  touch "$priv/$tag-guest-exact"
  rm -f "$priv/readback-$tag.private"
  printf 'WM01_TRANSPORT_CHECKPOINT file=%s step=atomic_rename status=PASS\n' "$tag"
}
publish bundle bundle
publish integrated-bundle integrated
if [[ "$mode" == mesh ]];then publish mesh-bundle mesh;fi
publish input.json input
touch "$priv/input-published"
phase=receipt_wait
deadline=$((SECONDS+300))
while ((SECONDS<deadline));do
  timeout 5 adb shell pidof "$pkg" >>"$priv/pid-history-private.log" 2>/dev/null || true
  if timeout 15 adb exec-out run-as "$pkg" cat "$remote/receipt.json" >"$priv/receipt-candidate.private" 2>/dev/null;then
    if python3 - "$priv/receipt-candidate.private" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
try:assert 0<p.stat().st_size<=4*1024**2 and type(json.loads(p.read_bytes())) is dict
except (ValueError,AssertionError):raise SystemExit(1)
PY
    then mv "$priv/receipt-candidate.private" "$priv/receipt.json";break;fi
  fi
  sleep 2
done
test -f "$priv/receipt.json"
phase=receipt_observed
if [[ "$mode" == actual ]] && python3 -c 'import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get("direct_source_raster") is True else 1)' "$priv/input.json";then
  phase=direct_raster_pull
  test ! -e "$priv/direct-raster-captures.rgba"
  if timeout 40 adb exec-out run-as "$pkg" cat "$remote/direct-raster-captures.rgba" 2>/dev/null | head -c 3670017 >"$priv/direct-raster-captures.tmp";then
    if [[ "$(wc -c <"$priv/direct-raster-captures.tmp")" = 3670016 ]];then
      mv "$priv/direct-raster-captures.tmp" "$priv/direct-raster-captures.rgba"
    fi
  fi
  rm -f "$priv/direct-raster-captures.tmp"
  phase=receipt_observed
fi
if [[ "$mode" == control ]] && python3 -c 'import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get("authored_loaded_mesh_draw") is True else 1)' "$priv/input.json";then
  phase=authored_raster_pull
  test ! -e "$priv/authored-raster.rgba"
  # Retain the authenticated receipt even if the capture is absent or truncated.
  # The independent verifier still fails the raster gate; never call this a pass.
  if timeout 20 adb exec-out run-as "$pkg" cat "$remote/authored-raster.rgba" 2>"$priv/authored-raster-pull-private.log" | head -c 81921 >"$priv/authored-raster.tmp";then
    if [[ "$(wc -c <"$priv/authored-raster.tmp")" = 81920 ]];then
      mv "$priv/authored-raster.tmp" "$priv/authored-raster.rgba"
    fi
  fi
  rm -f "$priv/authored-raster.tmp"
  if [[ -f "$priv/authored-raster.rgba" ]];then
    echo WM01_AUTHORED_RASTER_PULL=EXACT_EXTENT
  else
    echo WM01_AUTHORED_RASTER_PULL=MISSING_OR_INVALID
  fi
  phase=receipt_observed
fi
if [[ "$mode" == control ]] && python3 -c 'import json,sys;r=json.load(open(sys.argv[1]));q=json.loads(r.get("authored_loaded_mesh_json") or "{}");sys.exit(0 if q.get("stream_warmup_json") else 1)' "$priv/receipt.json";then
  phase=authored_stream_raster_pull
  test ! -e "$priv/authored-stream-raster.rgba"
  if timeout 20 adb exec-out run-as "$pkg" cat "$remote/authored-stream-raster.rgba" 2>/dev/null | head -c 262145 >"$priv/authored-stream-raster.tmp";then
    if [[ "$(wc -c <"$priv/authored-stream-raster.tmp")" = 262144 ]];then
      mv "$priv/authored-stream-raster.tmp" "$priv/authored-stream-raster.rgba"
    fi
  fi
  rm -f "$priv/authored-stream-raster.tmp"
  if [[ -f "$priv/authored-stream-raster.rgba" ]];then
    echo WM01_AUTHORED_STREAM_RASTER_PULL=EXACT_EXTENT
  else
    echo WM01_AUTHORED_STREAM_RASTER_PULL=MISSING_OR_INVALID
  fi
  phase=receipt_observed
fi
if python3 -c 'import json,sys;r=json.load(open(sys.argv[1]));m=sys.argv[2];sys.exit(0 if (m=="mesh" and (r.get("mesh_raster_probe") is True or r.get("mesh_raster_measurement") is True)) or (m=="control" and r.get("authored_original_helper") is True) else 1)' "$priv/input.json" "$mode";then
  phase=original_raster_pull
  if [[ "$mode" == control ]];then phase=authored_original_helper_raster_pull;fi
  test ! -e "$priv/raster-captures.rgba"
  if timeout 30 adb exec-out run-as "$pkg" cat "$remote/raster-captures.rgba" 2>/dev/null | head -c 2097153 >"$priv/raster-captures.tmp";then
    if [[ "$(wc -c <"$priv/raster-captures.tmp")" = 2097152 ]];then
      mv "$priv/raster-captures.tmp" "$priv/raster-captures.rgba"
    fi
  fi
  rm -f "$priv/raster-captures.tmp"
  phase=receipt_observed
fi
python3 - "$priv" "$apk_sha" "$run" "$mode" <<'PY'
import json,sys,hashlib
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads((p/"receipt.json").read_bytes())
# Report only bounded counts/status; host independently validates raw samples.
allowed_phases={"start","input","environment","transport_control","calibration","bundle_load","native_texture","materials","mesh_readback","complete"}
phase=r.get("phase");status=r.get("status")
safe=dict(status=status if status in {"OBSERVED","INCONCLUSIVE","OBSERVED_TRANSPORT_ONLY"} else "UNKNOWN",phase=phase if phase in allowed_phases else "unknown",calibration_rows=len(r.get("calibration",[])),texture_rows=len(r.get("textures",[])),material_rows=len(r.get("materials",[])))
print("WM01_ACTUAL_RUNTIME_RECEIPT "+json.dumps(safe,sort_keys=True))
out=dict(apk_sha256=sys.argv[2],android_api=30,requested_gpu="lavapipe",bundle_guest_sha_exact=(p/"bundle-guest-exact").is_file(),input_guest_sha_exact=(p/"input-guest-exact").is_file(),run_id=sys.argv[3],mode=sys.argv[4])
out["integrated_guest_sha_exact"]=(p/"integrated-guest-exact").is_file()
assert out["bundle_guest_sha_exact"] and out["input_guest_sha_exact"] and out["integrated_guest_sha_exact"]
if sys.argv[4]=="mesh":
    out["mesh_guest_sha_exact"]=(p/"mesh-guest-exact").is_file()
    out["raster_private_capture_pulled"]=(p/"raster-captures.rgba").is_file()
    assert out["mesh_guest_sha_exact"]
    try:
        m=json.loads(r.get("mesh_receipt_json") or "{}")
        safe_mesh=dict(status=m.get("status") if m.get("status") in {"OBSERVED_MESH_READBACK_ONLY","OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS","INCONCLUSIVE"} else "UNKNOWN",phase=m.get("phase") if m.get("phase") in {"start","bundle_load","readback","unload","complete"} else "unknown",rows=len(m.get("rows",[])))
        print("WM01_ACTUAL_MESH_RECEIPT "+json.dumps(safe_mesh,sort_keys=True))
    except (TypeError,ValueError):pass
if sys.argv[4]=="control":
    out["authored_raster_pulled"]=(p/"authored-raster.rgba").is_file()
    out["authored_stream_raster_pulled"]=(p/"authored-stream-raster.rgba").is_file()
    out["authored_original_helper_raster_pulled"]=(p/"raster-captures.rgba").is_file()
if sys.argv[4]=="actual" and json.loads((p/"input.json").read_text()).get("direct_source_raster") is True:
    out["direct_raster_private_capture_pulled"]=(p/"direct-raster-captures.rgba").is_file()
(p/"guest-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
PY
if [[ "$mode" == control || "$mode" == mesh || -f "$priv/direct-raster-captures.rgba" ]];then
  # Ack only after receipt and bounded pull attempts; no payload or guest path from input.
  timeout 5 adb shell -T "run-as $pkg sh -c 'umask 077; printf ACK > $remote/authored-pull-ack'" >"$priv/authored-ack-private.log" 2>&1 || true
fi
phase=complete
