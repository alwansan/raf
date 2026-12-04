#!/usr/bin/env bash
# Adapted from qa/android-emulator qa/smoke.sh + vulkan_bc_lavapipe.sh
# pinned 2c3005796eb0c947e2c8bd8f0a330e1164ca12e5. Authored player only.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/experiment/white-mesh-batch ]]
[[ "$(uname -m)" == x86_64 ]]
apk="$(realpath "${1:?apk}")";priv="$(realpath "${2:?private}")";run="${3:?run id}"
pkg=org.raft.qa.wm01native
phase=setup
remote="/sdcard/Android/data/$pkg/files/wm01-private"
cleanup(){
  rc=$?
  if [[ -n "${emu_pid:-}" ]]; then
    timeout 10 adb logcat -d -s Unity AndroidRuntime libc ActivityManager >"$priv/guest-private.log" 2>&1 || true
    timeout 5 adb shell pidof "$pkg" >"$priv/pid-private.log" 2>&1 || true
    timeout 5 adb shell ls -ld "$remote" "$remote/ready" "$remote/boot-input.json" "$remote/boot-receipt.json" >"$priv/files-private.log" 2>&1 || true
    python3 - "$priv" "$phase" "$rc" <<'PY'
import json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);log=(p/"guest-private.log").read_text(errors="replace")
allowed={"component_awake","start_enter","first_frame","ready_written","ready_write_failed","input_seen","input_missing_or_ambiguous","boot_enter","boot_input","boot_compute","boot_compute_exact","boot_receipt_written","boot_receipt_write_failed"}
markers=[x for x in re.findall(r"WM01_PHASE:([a-z_]+)",log) if x in allowed]
out=dict(phase=sys.argv[2],exit=int(sys.argv[3]),markers=markers,android_fatal_exception=bool(re.search(r"FATAL EXCEPTION",log)),native_fatal_signal=bool(re.search(r"Fatal signal",log)),process_alive=bool(re.fullmatch(r"\s*\d+(?:\s+\d+)*\s*", (p/"pid-private.log").read_text(errors="replace"))),ready_pulled=(p/"ready").is_file(),input_published=(p/"input-published").is_file(),receipt_pulled=(p/"boot-receipt.json").is_file(),original_assets_loaded=False)
(p/"boot-diagnostic-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
print("WM01_AUTHORED_PLAYER_BOOT_DIAGNOSTIC "+json.dumps(out,sort_keys=True))
PY
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true;kill "$emu_pid" 2>/dev/null || true;wait "$emu_pid" 2>/dev/null || true
  fi
  if [[ -n "${avd_root:-}" ]];then rm -rf "$avd_root";fi
  printf 'WM01_AUTHORED_PLAYER_BOOT_EXIT phase=%s rc=%s\n' "$phase" "$rc"
}
trap cleanup EXIT
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
phase=sdk
image='system-images;android-35;google_apis;x86_64'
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
grep -iw lavapipe "$priv/gpu-help.log" >/dev/null
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android" ANDROID_SDK_HOME="$avd_root"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME" ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n wm01 -k "$image" -p "$ANDROID_AVD_HOME/wm01.avd" --force >"$priv/avd.log" 2>&1
phase=boot
emulator -avd wm01 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on >"$priv/emulator.log" 2>&1 &
emu_pid=$!;export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS+420))
while ((SECONDS<deadline));do
  kill -0 "$emu_pid"
  if [[ "$(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]];then break;fi
  sleep 2
done
[[ "$(timeout 8 adb shell getprop sys.boot_completed | tr -d '\r')" == 1 ]]
[[ "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" == x86_64 ]]
phase=install
timeout 120 adb install "$apk" >"$priv/install.log" 2>&1
grep -Fx Success "$priv/install.log" >/dev/null
phase=launch
adb logcat -c
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 30 adb shell am start -W -n "$pkg/com.unity3d.player.UnityPlayerActivity" >"$priv/launch.log" 2>&1
grep -qi '^Status: ok' "$priv/launch.log"
phase=app_ready
deadline=$((SECONDS+90))
while ((SECONDS<deadline));do
  if timeout 5 adb shell test -f "$remote/ready" >/dev/null 2>&1;then break;fi
  sleep 2
done
timeout 15 adb pull "$remote/ready" "$priv/ready" >"$priv/ready-pull.log" 2>&1
test "$(cat "$priv/ready")" = WM01_READY_V1
phase=input_publish
python3 - "$priv/boot-input.json" "$run" <<'PY'
import json,sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps({"run_id":sys.argv[2]},sort_keys=True,separators=(",",":"))+"\n")
PY
adb push "$priv/boot-input.json" "$remote/boot-input.json.tmp" >"$priv/push.log" 2>&1
local_hash=$(sha256sum "$priv/boot-input.json"|cut -d ' ' -f1)
guest_hash=$(adb shell sha256sum "$remote/boot-input.json.tmp"|tr -d '\r'|cut -d ' ' -f1)
test "$guest_hash" = "$local_hash"
adb shell mv "$remote/boot-input.json.tmp" "$remote/boot-input.json"
touch "$priv/input-published"
phase=receipt_wait
deadline=$((SECONDS+150))
while ((SECONDS<deadline));do
  if timeout 5 adb shell test -f "$remote/boot-receipt.json" >/dev/null 2>&1;then break;fi
  sleep 2
done
phase=receipt_pull
timeout 15 adb pull "$remote/boot-receipt.json" "$priv/boot-receipt.json" >"$priv/pull.log" 2>&1
phase=receipt_verify
python3 - "$priv" "$run" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads((p/"boot-receipt.json").read_text())
assert r["run_id"]==sys.argv[2] and r["input_sha256"]==hashlib.sha256((p/"boot-input.json").read_bytes()).hexdigest()
# Preserve safe actual failed receipt phase and capabilities before enforcing pass.
safe=dict(status=r.get("status"),phase=r.get("phase"),failure_category=r.get("failure_category"),device_family=r.get("device_family"),android_player=r.get("android_player"),linear=r.get("linear"),compute_supported=r.get("compute_supported"),bc1_supported=r.get("bc1_supported"),bc3_supported=r.get("bc3_supported"),readback_exact=r.get("readback_exact"),backend=r.get("backend"))
(p/"boot-observed-safe.json").write_text(json.dumps(safe,sort_keys=True)+"\n")
assert r["status"]=="OBSERVED_BOOT_ONLY" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan"
assert all(r[k] is True for k in ("android_player","linear","compute_supported","readback_exact"))
assert type(r["bc1_supported"]) is bool and type(r["bc3_supported"]) is bool
out=dict(status="OBSERVED_AUTHORED_ANDROID_PLAYER_BOOT",guest_abi="x86_64",requested_emulator_gpu="lavapipe",observed_device_family=r["device_family"],unity_version=r["unity_version"],backend=r["backend"],compute_readback_exact=True,bc1_supported=r["bc1_supported"],bc3_supported=r["bc3_supported"],original_assets_loaded=False,game_runtime=False,physical_phone=False,XAPK=False)
(p/"boot-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
print("WM01_AUTHORED_PLAYER_BOOT "+json.dumps(out,sort_keys=True))
PY
phase=complete
