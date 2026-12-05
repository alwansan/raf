#!/usr/bin/env bash
# Source-free layer attachment test in a disposable API30 x86_64 AVD.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/experiment/white-mesh-batch && "$(uname -m)" == x86_64 ]]
umask 077
apk="$(realpath "${1:?apk}")";priv="$(realpath "${2:?private directory}")";run="${3:?run}";build="$(realpath "${4:?build receipt}")";layer="$(realpath "${5:?layer library}")"
pkg=org.raft.qa.wm01native;gpu=lavapipe;android_api=30;phase=setup
test -f "$apk" && test -f "$layer" && test -d "$priv"
apk_sha=$(sha256sum "$apk"|cut -d ' ' -f1)
python3 - "$build" "$run" "$apk_sha" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]));b=r["build"]
assert r["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and r["run_id"]==sys.argv[2] and b["probe_mode"]=="boot" and b["graphics_api"]=="Vulkan" and b["apk_sha256"]==sys.argv[3]
PY
reset_layer(){
  adb shell settings put global enable_gpu_debug_layers 0 >/dev/null
  adb shell settings delete global gpu_debug_app >/dev/null
  adb shell settings delete global gpu_debug_layers >/dev/null
  adb shell settings delete global gpu_debug_layer_app >/dev/null
}
cleanup(){
  rc=$?
  if [[ -n "${emu_pid:-}" ]];then
    timeout 15 adb logcat -b all -d -v threadtime -t 20000 >"$priv/guest-private.log" 2>&1 || true
    reset_layer || true
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true
    adb shell rm -f /data/local/tmp/libVkLayer_GT_fire34_draw.so >/dev/null 2>&1 || true
    kill "$emu_pid" 2>/dev/null || true;wait "$emu_pid" 2>/dev/null || true
  fi
  if [[ -n "${avd_root:-}" ]];then rm -rf "$avd_root";fi
  printf 'WM01_LAYER_TRANSPORT_EXIT phase=%s rc=%s\n' "$phase" "$rc"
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
reset_layer
remote=files/wm01-layer-capture
teardown_failure=0
launch(){
  local mode="$1" deadline pid
  phase="launch_$mode"
  adb logcat -b all -c
  adb shell input keyevent KEYCODE_WAKEUP
  adb shell wm dismiss-keyguard
  timeout 30 adb shell am start -S -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n "$pkg/com.unity3d.player.UnityPlayerActivity" >"$priv/launch-$mode.log" 2>&1
  grep -qi '^Status: ok' "$priv/launch-$mode.log"
  deadline=$((SECONDS+180))
  while ((SECONDS<deadline));do
    if timeout 8 adb exec-out run-as "$pkg" cat "$remote/receipt.json" >"$priv/$mode-receipt.tmp" 2>/dev/null && python3 -c 'import json,sys;assert isinstance(json.load(open(sys.argv[1])),dict)' "$priv/$mode-receipt.tmp" 2>/dev/null;then break;fi
    sleep 2
  done
  # A nonempty last poll is not necessarily a complete JSON receipt.
  python3 -c 'import json,sys;assert isinstance(json.load(open(sys.argv[1])),dict)' "$priv/$mode-receipt.tmp"
  phase="pull_$mode"
  # ADB exec-out can deliver a short stream without a useful remote exit code.
  # Use a non-PTY shell with a remote exit status; never admit partial archives.
  local attempt bytes
  for attempt in 1 2 3;do
    rm -f "$priv/$mode.tar.tmp"
    if timeout 15 adb shell -T "run-as $pkg tar -C $remote -cf - ." 2>"$priv/$mode-tar-$attempt.log" | head -c 33554432 >"$priv/$mode.tar.tmp";then
      bytes=$(wc -c <"$priv/$mode.tar.tmp")
      if python3 - "$priv/$mode.tar.tmp" "$priv/$mode-receipt.tmp" <<'PY'
import sys
from pathlib import Path
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
p=Path(sys.argv[1]);n=p.stat().st_size
assert 1024<=n<33554432 and n%512==0
with p.open("rb") as stream:
    stream.seek(-1024,2)
    assert stream.read()==b"\0"*1024
assert read_tar(p)["receipt.json"]==Path(sys.argv[2]).read_bytes()
PY
      then
        mv "$priv/$mode.tar.tmp" "$priv/$mode.tar"
        printf 'WM01_LAYER_PULL mode=%s attempt=%s bytes=%s status=EXACT_RECEIPT_ARCHIVE\n' "$mode" "$attempt" "$bytes"
        break
      fi
      printf 'WM01_LAYER_PULL mode=%s attempt=%s bytes=%s status=INVALID_ARCHIVE\n' "$mode" "$attempt" "$bytes"
    else
      printf 'WM01_LAYER_PULL mode=%s attempt=%s status=TRANSPORT_FAILURE\n' "$mode" "$attempt"
    fi
    sleep 1
  done
  rm -f "$priv/$mode.tar.tmp"
  test -f "$priv/$mode.tar"
  python3 - "$priv/$mode.tar" "$priv/$mode-receipt.tmp" "$mode" "$run" <<'PY'
import json,sys
from pathlib import Path
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar,receipt
f=read_tar(Path(sys.argv[1]));assert f["receipt.json"]==Path(sys.argv[2]).read_bytes()
r=json.loads(f["receipt.json"]);print("WM01_LAYER_GUEST "+json.dumps(dict(mode=sys.argv[3],status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "UNKNOWN",phase=r.get("phase") if r.get("phase") in ("start","setup","draw","complete") else "unknown",files=len(f),capture_error="capture-error" in f,original_assets_loaded=False)))
receipt(f,sys.argv[4])
PY
  phase="ack_$mode"
  pid="$(adb shell pidof "$pkg" | tr -d '\r')";[[ "$pid" =~ ^[0-9]+$ ]]
  adb shell -T "run-as $pkg sh -c 'umask 077; printf ACK > $remote/ack'" >/dev/null
  deadline=$((SECONDS+50))
  while ((SECONDS<deadline));do
    if ! adb shell pidof "$pkg" >/dev/null 2>&1;then break;fi
    sleep 1
  done
  if adb shell pidof "$pkg" >/dev/null 2>&1;then echo "WM01_LAYER_GUEST_EXIT_PENDING mode=$mode";return 2;fi
  # The process must really have exited before a second launch is admitted.
  # Preserve the strict teardown gate, but do not lose an independent layer-on
  # measurement merely because the layer-OFF process had a fatal shutdown.
  sleep 2
  adb logcat -b all -d --pid="$pid" -v threadtime -t 20000 >"$priv/$mode-exit.log" 2>&1
  python3 - "$priv/$mode-exit.log" "$mode" <<'PY'
import json,re,sys
from pathlib import Path
s=Path(sys.argv[1]).read_text(errors="replace")
signals=sorted({int(x) for x in re.findall(r"(?i)fatal signal\s+([0-9]{1,2})\b",s) if 1<=int(x)<=64})
print("WM01_LAYER_TEARDOWN "+json.dumps(dict(mode=sys.argv[2],process_exit_observed=True,fatal_signal_count=len(re.findall(r"(?i)fatal signal",s)),signal_numbers=signals,java_fatal_count=len(re.findall(r"(?i)fatal exception",s))),sort_keys=True))
PY
  # debuggerd writes native backtraces under a different PID, so --pid alone
  # cannot identify the faulting library. Keep the crash buffer private.
  phase="crash_census_$mode"
  if timeout 15 adb logcat -b crash -d -v threadtime -t 2000 >"$priv/$mode-crash.log" 2>"$priv/$mode-crash-transport.log";then
    python3 - "$priv/$mode-crash.log" "$pid" "$pkg" "$mode" "$priv/$mode-crash-matched" <<'PY'
import json,re,sys
from pathlib import Path
def census(s,pid,pkg):
    # Match debuggerd's exact process header, not its own logcat PID.
    header=re.compile(r"\bpid:\s*(\d+),\s*tid:\s*\d+,\s*name:\s*(.*?)\s*>>>\s*([^<]+?)\s*<<<")
    headers=list(header.finditer(s))
    records=[]
    names={
        "libunity.so":"unity","libil2cpp.so":"il2cpp","libvulkan.so":"vulkan_loader",
        "libvulkan_lvp.so":"lavapipe","vulkan.lvp.so":"lavapipe",
        "libVkLayer_GT_fire34_draw.so":"observer","libc.so":"libc","libart.so":"art",
        "libandroid_runtime.so":"android_runtime","libc++_shared.so":"cxx",
        "libEGL.so":"egl","libGLESv2.so":"gles","libLLVM.so":"llvm",
        "libnativewindow.so":"native_window","libgui.so":"android_gui",
    }
    for i,h in enumerate(headers):
        if h.group(1)!=pid or h.group(3).strip()!=pkg:continue
        block=s[h.end():headers[i+1].start() if i+1<len(headers) else len(s)]
        # Do not retain text, addresses, symbols, paths or arbitrary names.
        signal=re.search(r"\bsignal\s+(\d{1,2})\s*\(",block)
        frames=[]
        for m in re.finditer(r"(?m)#(\d{2})\s+pc\s+[0-9a-fA-F]+\s+(\S+)",block):
            idx=int(m.group(1))
            if idx>=16:continue
            basename=m.group(2).rsplit("/",1)[-1]
            label=names.get(basename,"other")
            if label=="other" and re.fullmatch(r"libLLVM[-.][0-9.]+\.so",basename):label="llvm"
            frames.append((idx,label))
        frames=sorted(set(frames))[:16]
        thread=h.group(2).strip()
        thread_class=("unity_main" if thread=="UnityMain" else
                      "unity_gfx" if thread.startswith("UnityGfx") else
                      "main" if thread=="main" else "other")
        records.append(dict(signal=int(signal.group(1)) if signal and 1<=int(signal.group(1))<=64 else None,
                            thread_class=thread_class,frames=[dict(index=j,module=k) for j,k in frames]))
    return records[:4],len(records)
# Authored parser control: unrelated debuggerd PID and arbitrary path are not admitted.
fixture="pid: 42, tid: 44, name: UnityMain  >>> example.app <<<\nsignal 11 (SIGSEGV)\n#00 pc abcd /private/libunity.so\n#01 pc ef /private/unknown.so\npid: 43, tid: 45, name: main >>> example.app <<<\n#00 pc ff /private/libc.so\n"
q,n=census(fixture,"42","example.app")
assert n==1 and q==[dict(signal=11,thread_class="unity_main",frames=[dict(index=0,module="unity"),dict(index=1,module="other")])]
assert census(fixture,"42","wrong.app")==([],0)
p=Path(sys.argv[1])
assert p.stat().st_size<=4*1024*1024
rows,n=census(p.read_text(errors="replace"),sys.argv[2],sys.argv[3])
if n:Path(sys.argv[5]).touch()
print("WM01_LAYER_NATIVE_CRASH_CENSUS "+json.dumps(dict(mode=sys.argv[4],matched_process_records=n,records=rows),sort_keys=True))
PY
  else
    echo "WM01_LAYER_NATIVE_CRASH_CENSUS_UNAVAILABLE mode=$mode"
  fi
  if grep -Eiq 'Fatal signal|FATAL EXCEPTION' "$priv/$mode-exit.log" || [[ -f "$priv/$mode-crash-matched" ]];then
    echo "WM01_LAYER_GUEST_FATAL mode=$mode"
    teardown_failure=1
  else
    echo "WM01_LAYER_GUEST_EXIT_OBSERVED mode=$mode"
  fi
  phase="isolate_$mode"
  if adb shell pidof "$pkg" >/dev/null 2>&1;then return 2;fi
  adb shell run-as "$pkg" rm -rf "$remote"
  adb shell run-as "$pkg" test ! -e "$remote"
}
launch baseline
phase=layer_install
adb push "$layer" /data/local/tmp/libVkLayer_GT_fire34_draw.so >"$priv/layer-push.log" 2>&1
adb shell chmod 644 /data/local/tmp/libVkLayer_GT_fire34_draw.so
adb shell run-as "$pkg" cp /data/local/tmp/libVkLayer_GT_fire34_draw.so libVkLayer_GT_fire34_draw.so
adb exec-out run-as "$pkg" cat libVkLayer_GT_fire34_draw.so >"$priv/layer-readback.so"
cmp -s "$layer" "$priv/layer-readback.so"
rm -f "$priv/layer-readback.so"
adb shell settings put global enable_gpu_debug_layers 1
adb shell settings put global gpu_debug_app "$pkg"
adb shell settings put global gpu_debug_layers VK_LAYER_GT_fire34_draw_observer
[[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 1 ]]
[[ "$(adb shell settings get global gpu_debug_app | tr -d '\r')" == "$pkg" ]]
[[ "$(adb shell settings get global gpu_debug_layers | tr -d '\r')" == VK_LAYER_GT_fire34_draw_observer ]]
echo "WM01_LAYER_CONFIGURATION=PASS byte_readback_exact=true"
launch observed
reset_layer
phase=teardown_gate
if ((teardown_failure!=0));then
  echo 'WM01_LAYER_TEARDOWN_GATE=FAIL diagnostic_arms_may_be_available=true'
  exit 2
fi
echo 'WM01_LAYER_TEARDOWN_GATE=PASS'
phase=complete
