#!/usr/bin/env bash
# Authored Android x86_64 Vulkan raster only; no Unity or original assets.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/experiment/white-mesh-batch && "$(uname -m)" == x86_64 ]]
umask 077
p="$(realpath "${1:?private work directory}")"
root="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}"
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
pkg=org.raft.qa.wm02descriptor
layer=VK_LAYER_WM02_authored_graphics_descriptor_observer
lib=libVkLayer_WM02_authored_graphics_descriptor_observer.so
phase=setup
reset_layer(){
  adb shell settings put global enable_gpu_debug_layers 0 >/dev/null
  for x in gpu_debug_app gpu_debug_layers gpu_debug_layer_app;do adb shell settings delete global "$x" >/dev/null;done
}
cleanup(){
  rc=$?
  if [[ -n "${emu_pid:-}" ]];then
    timeout 15 adb logcat -b all -d -t 3000 >"$p/guest-private.log" 2>&1 || true
    reset_layer || true
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true
    kill "$emu_pid" 2>/dev/null || true
    wait "$emu_pid" 2>/dev/null || true
  fi
  if [[ -n "${avd_root:-}" ]];then rm -rf "$avd_root";fi
  printf 'WM02_ANDROID_DESCRIPTOR_TRANSPORT_EXIT phase=%s rc=%s\n' "$phase" "$rc"
}
trap cleanup EXIT
src=tools/white_mesh_batch/wm02_descriptor_calibration
phase=sdk
image='system-images;android-30;google_apis;x86_64'
bash tools/white_mesh_batch/wm01_sdkmanager_retry.sh "$p/sdk" "$image" 'platforms;android-35' 'build-tools;35.0.0' 'ndk;27.2.12479018' platform-tools emulator >"$p/sdk.log" 2>&1
bt="$root/build-tools/35.0.0";jar="$root/platforms/android-35/android.jar"
ndk="$root/ndk/27.2.12479018"
grep -F 'Pkg.Revision = 27.2.12479018' "$ndk/source.properties" >/dev/null
cc="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android30-clang++"
phase=build
python3 "$src/stage_android.py" --out "$p/staged"
mkdir -m 700 "$p/assets" "$p/classes" "$p/dex" "$p/headers" "$p/lib"
cp -a /usr/include/vulkan "$p/headers/"
for stage in vert frag;do
  glslangValidator -V --target-env vulkan1.1 "$src/read.$stage" -o "$p/assets/read.$stage.spv"
  spirv-val --target-env vulkan1.1 "$p/assets/read.$stage.spv"
done
"$cc" -std=c++17 -O2 -fPIC -fvisibility=hidden -shared -static-libstdc++ -Wl,--no-undefined -I"$p/headers" "$p/staged/android_canary.cpp" -lvulkan -o "$p/lib/libwm02_calibration.so"
"$cc" -std=c++17 -O2 -fPIC -fvisibility=hidden -shared -static-libstdc++ -pthread -Wl,-Bsymbolic -Wl,--no-undefined -I"$p/headers" -I"$src" "$p/staged/android_observer.cpp" -o "$p/$lib"
for so in "$p/lib/libwm02_calibration.so" "$p/$lib";do
  readelf -h "$so" | grep -F 'Advanced Micro Devices X86-64' >/dev/null
done
readelf -Ws "$p/$lib" >"$p/layer-symbols"
for name in vkGetInstanceProcAddr vkGetDeviceProcAddr vkEnumerateInstanceLayerProperties vkEnumerateInstanceExtensionProperties;do
  grep -Eq "GLOBAL +DEFAULT +[0-9]+ +$name$" "$p/layer-symbols"
done
javac -source 8 -target 8 -classpath "$jar" -d "$p/classes" "$src/MainActivity.java"
"$bt/d8" --lib "$jar" --min-api 30 --output "$p/dex" "$p/classes/org/raft/qa/wm02descriptor/MainActivity.class"
"$bt/aapt2" link -I "$jar" --manifest "$src/AndroidManifest.xml" -A "$p/assets" -o "$p/base.apk"
python3 - "$p" <<'PY'
from pathlib import Path
import sys,zipfile
p=Path(sys.argv[1])
with zipfile.ZipFile(p/"base.apk","a") as z:
    z.write(p/"dex/classes.dex","classes.dex",compress_type=zipfile.ZIP_STORED)
    z.write(p/"lib/libwm02_calibration.so","lib/x86_64/libwm02_calibration.so",compress_type=zipfile.ZIP_STORED)
    assert len(z.namelist())==len(set(z.namelist()))
    assert [x for x in z.namelist() if x.startswith("lib/")]==["lib/x86_64/libwm02_calibration.so"]
PY
"$bt/zipalign" -f -p 4 "$p/base.apk" "$p/aligned.apk"
keytool -genkeypair -keystore "$p/debug.jks" -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=WM02 authored diagnostic' -noprompt >/dev/null 2>&1
"$bt/apksigner" sign --ks "$p/debug.jks" --ks-pass pass:android --key-pass pass:android --out "$p/calibration.apk" "$p/aligned.apk"
"$bt/apksigner" verify "$p/calibration.apk"
phase=kvm
qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64";test -x "$qemu"
if ldd "$qemu" | grep -Fq 'libpulse.so.0 => not found';then sudo apt-get update -qq && sudo apt-get install -y --no-install-recommends libpulse0;fi
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]];then sudo setfacl -m "u:$(id -un):rw" /dev/kvm;fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check >"$p/kvm.log" 2>&1
emulator -help-gpu >"$p/gpu-help.log" 2>&1
grep -iw lavapipe "$p/gpu-help.log" >/dev/null
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android" ANDROID_SDK_HOME="$avd_root"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME" ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n wm02descriptor -k "$image" -p "$ANDROID_AVD_HOME/wm02descriptor.avd" --force >"$p/avd.log" 2>&1
phase=boot
emulator -avd wm02descriptor -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on >"$p/emulator.log" 2>&1 &
emu_pid=$!;export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS+420))
while ((SECONDS<deadline));do
  kill -0 "$emu_pid"
  if [[ "$(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]];then break;fi
  sleep 2
done
[[ "$(timeout 8 adb shell getprop sys.boot_completed | tr -d '\r')" == 1 ]]
[[ "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" == x86_64 ]]
[[ "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" == 30 ]]
for arm in off on;do
  phase="install_$arm";mkdir -m 700 "$p/$arm"
  reset_layer
  timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true
  timeout 120 adb install "$p/calibration.apk" >"$p/$arm/install.log" 2>&1
  grep -Fx Success "$p/$arm/install.log" >/dev/null
  adb shell run-as "$pkg" id >"$p/$arm/run-as.log"
  [[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 0 ]]
  if [[ "$arm" == on ]];then
    phase=layer_config
    adb push "$p/$lib" "/data/local/tmp/$lib" >"$p/layer-push.log" 2>&1
    adb shell chmod 644 "/data/local/tmp/$lib"
    adb shell run-as "$pkg" cp "/data/local/tmp/$lib" "$lib"
    adb exec-out run-as "$pkg" cat "$lib" >"$p/layer-readback.so"
    cmp -s "$p/$lib" "$p/layer-readback.so"
    rm -f "$p/layer-readback.so"
    adb shell rm -f "/data/local/tmp/$lib"
    adb shell settings put global enable_gpu_debug_layers 1
    adb shell settings put global gpu_debug_app "$pkg"
    adb shell settings put global gpu_debug_layers "$layer"
    [[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 1 ]]
    [[ "$(adb shell settings get global gpu_debug_app | tr -d '\r')" == "$pkg" ]]
    [[ "$(adb shell settings get global gpu_debug_layers | tr -d '\r')" == "$layer" ]]
    observed=true
  else
    if adb shell run-as "$pkg" test -e "$lib";then exit 2;fi
    observed=false
  fi
  phase="launch_$arm"
  adb logcat -b all -c
  adb shell input keyevent KEYCODE_WAKEUP
  adb shell wm dismiss-keyguard
  timeout 30 adb shell am start -S -W -n "$pkg/.MainActivity" --ez observed "$observed" >"$p/$arm/launch.log" 2>&1
  grep -qi '^Status: ok' "$p/$arm/launch.log"
  phase="wait_$arm"
  # exec-out may report transport success before the guest cat has succeeded.
  # Wait for the exact atomically published terminal bytes, not just adb status.
  deadline=$((SECONDS+90))
  terminal_state=missing_or_invalid
  : >"$p/$arm/terminal"
  while ((SECONDS<deadline));do
    if timeout 5 adb shell -T run-as "$pkg" cat files/terminal >"$p/$arm/terminal.tmp" 2>"$p/$arm/terminal-private.log";then
      if cmp -s "$p/$arm/terminal.tmp" <(printf 'PASS\n');then
        mv "$p/$arm/terminal.tmp" "$p/$arm/terminal"
        terminal_state=pass
        break
      elif cmp -s "$p/$arm/terminal.tmp" <(printf 'FAIL\n');then
        mv "$p/$arm/terminal.tmp" "$p/$arm/terminal"
        terminal_state=fail
        break
      fi
    fi
    sleep 1
  done
  printf 'WM02_ANDROID_TERMINAL_POLL arm=%s state=%s\n' "$arm" "$terminal_state"
  if [[ "$terminal_state" != pass ]];then
    for stage in java-stage jni-stage failure-stage;do
      timeout 5 adb exec-out run-as "$pkg" cat "files/$stage" >"$p/$arm/$stage" 2>/dev/null || true
    done
    timeout 5 adb exec-out run-as "$pkg" cat files/capture/capture-error >"$p/$arm/capture-error" 2>/dev/null || true
    python3 - "$p/$arm" <<'PY'
import re,sys
from pathlib import Path
p=Path(sys.argv[1])
terminal=(p/"terminal").read_text(errors="replace").strip() if (p/"terminal").is_file() else ""
print("WM02_ANDROID_TERMINAL="+(terminal if terminal in ("PASS","FAIL") else "MISSING_OR_INVALID"))
for f in ("java-stage","jni-stage","failure-stage","capture-error"):
    if (p/f).is_file():
        for line in (p/f).read_text(errors="replace").splitlines()[:16]:
            if re.fullmatch(r"[a-z_]{1,64}",line):print("WM02_ANDROID_FAILURE_STAGE file="+f+" stage="+line)
PY
    exit 2
  fi
  phase="pull_$arm"
  [[ "$(adb exec-out run-as "$pkg" cat files/java-stage)" == native_pass ]]
  [[ "$(adb exec-out run-as "$pkg" cat files/jni-stage)" == run_pass ]]
  for file in receipt.json gpu-readback.bin read.vert.spv read.frag.spv;do
    timeout 10 adb exec-out run-as "$pkg" cat "files/$file" >"$p/$arm/$file"
  done
  for stage in vert frag;do cmp -s "$p/assets/read.$stage.spv" "$p/$arm/read.$stage.spv";done
  test "$(wc -c <"$p/$arm/gpu-readback.bin")" -eq 32
  if [[ "$arm" == on ]];then
    timeout 10 adb exec-out run-as "$pkg" cat files/capture/snapshot.bin >"$p/on/snapshot.bin"
    cmp -s "$p/on/gpu-readback.bin" "$p/on/snapshot.bin"
  else
    if adb shell run-as "$pkg" test -e files/capture/snapshot.bin;then exit 2;fi
  fi
  reset_layer
done
phase=verify
cmp -s "$p/off/gpu-readback.bin" "$p/on/gpu-readback.bin"
python3 - "$p" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a,b=[json.loads((p/x/"receipt.json").read_text()) for x in ("off","on")]
for q in (a,b):
    assert q["status"]=="OBSERVED_AUTHORED_VULKAN_RASTER_UBO_CALIBRATION" and q["draws"]==q["integer_pixels"]==2 and q["exact_gpu_readback_words"]==8
    assert q["android_runtime"] and q["android_api_from_native"]==30 and q["input_host_coherent"] and q["output_host_coherent"] and q["post_record_pre_submit_host_write_observed"] and q["record_time_values_rejected"]
    assert q["khronos_validation_enabled"] is False and q["validation_errors"] is None
    assert not q["actual_case2_values_verified"] and not q["game_runtime"] and not q["XAPK"]
assert a["android_device_type"]==b["android_device_type"] and 0<=a["android_device_type"]<=4
for k in ("layer_interception_verified","layer_snapshot_matches_gpu","authored_layer_enabled"):
    assert a[k] is False and b[k] is True
assert a["layer_snapshot_words"]==0 and b["layer_snapshot_words"]==8
assert (p/"off/gpu-readback.bin").read_bytes()==(p/"on/gpu-readback.bin").read_bytes()==(p/"on/snapshot.bin").read_bytes()
q=dict(status="OBSERVED_AUTHORED_WM02_ANDROID_GRAPHICS_DESCRIPTOR_INTERCEPTION",android_runtime=True,android_api=30,abi="x86_64",emulator_gpu_requested="lavapipe",android_device_type=a["android_device_type"],draws_per_arm=2,integer_pixels_per_arm=2,exact_gpu_readback_words_per_arm=8,intercepted_snapshot_words=8,layer_off_on_gpu_readback_exact=True,submission_snapshot_gpu_exact=True,post_record_host_mutation_verified=True,layer_configuration_exact=True,shader_transport_exact=True,khronos_validation_enabled=False,validation_errors=None,coherent_host_only=True,authored_graphics_interception_verified=True,actual_game_graphics_interception_verified=False,actual_case2_values_verified=False,game_runtime=False,XAPK=False)
(p/"receipt.json").write_text(json.dumps(q,sort_keys=True)+"\n")
print("WM02_ANDROID_GRAPHICS_DESCRIPTOR_INTERCEPTION "+json.dumps(q,sort_keys=True))
PY
phase=complete
