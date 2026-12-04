#!/usr/bin/env bash
# Adapted from qa/android-emulator qa/smoke.sh + vulkan_bc_lavapipe.sh
# pinned 2c3005796eb0c947e2c8bd8f0a330e1164ca12e5. Authored player only.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/experiment/white-mesh-batch ]]
[[ "$(uname -m)" == x86_64 ]]
apk="$(realpath "${1:?apk}")";priv="$(realpath "${2:?private}")";run="${3:?run id}";gpu="${4:?gpu}"
[[ "$gpu" == lavapipe || "$gpu" == swiftshader ]]
umask 077
pkg=org.raft.qa.wm01native
phase=setup
remote="files/wm01-boot-autonomous"
expected_input="$(realpath "${5:?embedded authored input}")"
expected_api="${6:-Vulkan}"
[[ "$expected_api" == Vulkan || "$expected_api" == OpenGLES3 ]]
android_api="${7:-35}"
[[ "$android_api" == 30 || "$android_api" == 35 ]]
printf '%s\n' "$android_api" >"$priv/requested-android-api"
sha256sum "$apk" | cut -d ' ' -f1 >"$priv/apk-sha256"
input_hash=$(sha256sum "$expected_input"|cut -d ' ' -f1)
python3 - "$expected_input" "$run" "$expected_api" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);assert 0<p.stat().st_size<=1024 and json.loads(p.read_text())=={"run_id":sys.argv[2],"expected_backend":sys.argv[3]}
PY
touch "$priv/autonomous-input-admitted"
snapshot(){
  timeout 8 adb shell dumpsys activity activities >>"$priv/activity-private.log" 2>&1 || true
  timeout 8 adb shell dumpsys window windows >>"$priv/window-private.log" 2>&1 || true
  timeout 8 adb shell dumpsys SurfaceFlinger --list >>"$priv/surface-private.log" 2>&1 || true
  timeout 8 adb shell dumpsys power >>"$priv/power-private.log" 2>&1 || true
}
collect_markers(){
  local name
  if timeout 5 adb exec-out run-as "$pkg" cat files/wm01-before-scene >"$priv/before-scene.private" 2>/dev/null && [[ "$(cat "$priv/before-scene.private")" == "$input_hash" ]];then
    touch "$priv/before-scene-verified"
  fi
  for name in awake first-frame;do
    if timeout 5 adb exec-out run-as "$pkg" cat "$remote/$name" >"$priv/$name.private" 2>/dev/null && [[ "$(cat "$priv/$name.private")" == "$input_hash" ]];then
      touch "$priv/$name-verified"
    fi
  done
}
cleanup(){
  rc=$?
  if [[ -n "${emu_pid:-}" ]]; then
    # Capture all buffers including linker, debuggerd, events and ActivityManager.
    # All text is private; export only app-scoped classifications.
    timeout 15 adb logcat -b all -d -v threadtime -t 20000 >"$priv/guest-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys activity exit-info "$pkg" >"$priv/exit-info-private.log" 2>&1 || true
    timeout 5 adb shell pidof "$pkg" >"$priv/pid-private.log" 2>&1 || true
    snapshot;collect_markers
    timeout 5 adb shell run-as "$pkg" ls -ld "$remote" "$remote/awake" "$remote/first-frame" "$remote/boot-receipt.json" >"$priv/files-private.log" 2>&1 || true
    python3 -B -m tools.white_mesh_batch.wm01_guest_exit_diag "$priv" "$phase" "$rc" "$gpu" || true
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true;kill "$emu_pid" 2>/dev/null || true;wait "$emu_pid" 2>/dev/null || true
  fi
  if [[ -n "${avd_root:-}" ]];then rm -rf "$avd_root";fi
  printf '%s\n' "$rc" >"$priv/boot-exit-code"
  printf 'WM01_AUTHORED_PLAYER_BOOT_EXIT phase=%s rc=%s\n' "$phase" "$rc"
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
phase=autonomous_receipt_wait
snapshot
deadline=$((SECONDS+120))
next_snapshot=$((SECONDS+15))
while ((SECONDS<deadline));do
  timeout 5 adb shell pidof "$pkg" >>"$priv/pid-history-private.log" 2>/dev/null || true
  collect_markers
  if timeout 5 adb exec-out run-as "$pkg" cat "$remote/boot-receipt.json" >"$priv/receipt-candidate.private" 2>/dev/null;then
    # Atomic app rename means a valid JSON object is the completed receipt.
    if python3 - "$priv/receipt-candidate.private" <<'PY'
import json,sys
from pathlib import Path
try:
    p=Path(sys.argv[1]);assert 0<p.stat().st_size<=16384 and isinstance(json.loads(p.read_bytes()),dict)
except (ValueError,AssertionError,UnicodeError):
    raise SystemExit(1)
PY
    then
      mv "$priv/receipt-candidate.private" "$priv/boot-receipt.json"
      break
    fi
  fi
  if ((SECONDS>=next_snapshot));then snapshot;next_snapshot=$((SECONDS+15));fi
  sleep 2
done
test -f "$priv/boot-receipt.json"
collect_markers
test -f "$priv/before-scene-verified" && test -f "$priv/awake-verified" && test -f "$priv/first-frame-verified"
phase=receipt_verify
python3 - "$priv" "$run" "$gpu" "$expected_input" "$expected_api" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads((p/"boot-receipt.json").read_text())
assert r["run_id"]==sys.argv[2] and r["input_sha256"]==hashlib.sha256(Path(sys.argv[4]).read_bytes()).hexdigest()
# Preserve safe actual failed receipt phase and capabilities before enforcing pass.
safe=dict(status=r.get("status"),phase=r.get("phase"),failure_category=r.get("failure_category"),device_family=r.get("device_family"),android_player=r.get("android_player"),linear=r.get("linear"),compute_supported=r.get("compute_supported"),bc1_supported=r.get("bc1_supported"),bc3_supported=r.get("bc3_supported"),readback_exact=r.get("readback_exact"),backend=r.get("backend"))
(p/"boot-observed-safe.json").write_text(json.dumps(safe,sort_keys=True)+"\n")
api=sys.argv[5]
assert r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["backend"]==api
assert all(r[k] is True for k in ("android_player","linear"))
assert type(r["bc1_supported"]) is bool and type(r["bc3_supported"]) is bool
if api=="Vulkan":
    assert r["status"]=="OBSERVED_BOOT_ONLY" and r["compute_supported"] is True and r["readback_exact"] is True
    status="OBSERVED_AUTHORED_ANDROID_PLAYER_BOOT"
else:
    assert api=="OpenGLES3" and r["status"]=="OBSERVED_GLES3_LIFECYCLE_ONLY" and r["readback_exact"] is False
    status="OBSERVED_AUTHORED_GLES3_LIFECYCLE_ONLY"
out=dict(status=status,guest_abi="x86_64",android_api=int((p/"observed-android-api").read_text().strip()),apk_sha256=(p/"apk-sha256").read_text().strip(),before_scene_hash_verified=True,autonomous_embedded_input=True,internal_storage_awake_and_frame_verified=True,requested_emulator_gpu=sys.argv[3],expected_graphics_api=api,observed_device_family=r["device_family"],unity_version=r["unity_version"],backend=r["backend"],compute_readback_exact=api=="Vulkan",vulkan_runtime_verified=api=="Vulkan",bc1_supported=r["bc1_supported"],bc3_supported=r["bc3_supported"],original_assets_loaded=False,game_runtime=False,physical_phone=False,XAPK=False)
(p/"boot-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
print("WM01_AUTHORED_PLAYER_BOOT "+json.dumps(out,sort_keys=True))
PY
phase=complete
