#!/usr/bin/env bash
# Actual API30 app-owned storage witness; no original assets or Unity.
set -euo pipefail
umask 077
export LC_ALL=C
test "${GITHUB_REPOSITORY:-}" = alwansan/raf
test "${GITHUB_REF:-}" = refs/heads/qa/android-emulator
test "$(uname -m)" = x86_64
cd "$GITHUB_WORKSPACE"
source_dir=qa/evidence/obb-owner
out="$GITHUB_WORKSPACE/evidence/obb-owner-safe.json"
mkdir -p "$(dirname "$out")"
tmp=$(mktemp -d)
phase=setup
emu_pid=
installed=0
boot_exact=0
cleanup_ok=1
pkg=org.raft.qa.transport
remote="/sdcard/Android/obb/$pkg/qa-owner-witness.bin"
run="$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
[[ "$run" =~ ^[0-9]+-[0-9]+$ ]]
exec 3>&1
bounded() {
  local name="$1" limit="$2" rc=0
  shift 2
  phase="$name"
  printf 'QA_OBB_OWNER_BEGIN phase=%s\n' "$name" >&3
  timeout -k 3s "$limit" "$@" || rc=$?
  printf 'QA_OBB_OWNER_END phase=%s rc=%s\n' "$name" "$rc" >&3
  return "$rc"
}
reap() {
  local p="$1" n
  kill -TERM "$p" 2>/dev/null || true
  for n in {1..5}; do
    if ! kill -0 "$p" 2>/dev/null; then wait "$p" 2>/dev/null || true; return 0; fi
    sleep 1
  done
  kill -KILL "$p" 2>/dev/null || true
  for n in {1..5}; do
    if ! kill -0 "$p" 2>/dev/null; then wait "$p" 2>/dev/null || true; return 0; fi
    sleep 1
  done
  return 1
}
cleanup() {
  local rc=$? last="$phase"
  trap - EXIT INT TERM
  set +e
  if [[ -n "$emu_pid" ]]; then
    if [[ "$installed" == 1 ]]; then
      timeout -k 3s 30s adb uninstall "$pkg" >"$tmp/uninstall.log" 2>&1
      [[ $? == 0 ]] && grep -Fxq Success "$tmp/uninstall.log" || cleanup_ok=0
    fi
    timeout -k 3s 10s adb emu kill >/dev/null 2>&1 || true
    reap "$emu_pid" || cleanup_ok=0
  fi
  timeout -k 3s 30s rm -rf -- "$tmp" || cleanup_ok=0
  if [[ "$rc" == 0 && "$cleanup_ok" != 1 ]]; then rc=1; fi
  python3 - "$out" "$rc" "$last" "$boot_exact" "$installed" "$cleanup_ok" <<'PYCODE'
import json,sys
from pathlib import Path
out,rc,phase,boot,installed,cleanup=sys.argv[1:]
p=Path(out)
q=json.loads(p.read_text()) if p.is_file() else dict(app_owned_witness_exact=False,shell_read_status='NOT_MEASURED',fixture_only=True,full_length_transfer_verified=False,adb_push_verified=False,unity_open_verified=False,original_game=False)
q.update(exit_code=int(rc),last_phase=phase,api30_x86_64_observed=boot=='1',fixture_installed=installed=='1',cleanup_ok=cleanup=='1')
q['status']='ACTUAL_OWNER_ACCESS_ADMITTED' if rc=='0' and phase=='complete' and q['app_owned_witness_exact'] and q['cleanup_ok'] else 'INCOMPLETE_OR_REJECTED'
p.write_text(json.dumps(q,sort_keys=True)+'\n')
print('QA_OBB_OWNER_FINAL '+json.dumps(q,sort_keys=True))
if rc=='0' and q['status']!='ACTUAL_OWNER_ACCESS_ADMITTED':sys.exit(1)
PYCODE
  local receipt_rc=$?
  if [[ "$rc" == 0 && "$receipt_rc" != 0 ]]; then rc=1; fi
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
image='system-images;android-30;google_apis;x86_64'
bounded sdk 900s bash qa/sdkmanager_retry.sh "$tmp/sdk" "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator >"$tmp/sdk.log" 2>&1
phase=kvm
qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64"
test -x "$qemu"
if ldd "$qemu" | grep -Fq 'libpulse.so.0 => not found'; then
  bounded apt_update 90s sudo apt-get update -qq >"$tmp/apt.log" 2>&1
  bounded apt_install 90s sudo apt-get install -y --no-install-recommends libpulse0 >>"$tmp/apt.log" 2>&1
fi
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then sudo setfacl -m "u:$(id -un):rw" /dev/kvm; fi
test -r /dev/kvm && test -w /dev/kvm
bounded accel_check 20s emulator -accel-check >"$tmp/kvm.log" 2>&1
bounded gpu_help 20s emulator -help-gpu >"$tmp/gpu.log" 2>&1
grep -iwq lavapipe "$tmp/gpu.log"
phase=fixture
bt="$root/build-tools/35.0.0"
cat > "$tmp/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.raft.qa.transport" android:versionCode="1" android:versionName="1">
  <uses-sdk android:minSdkVersion="23" android:targetSdkVersion="30"/>
  <application android:debuggable="false" android:hasCode="true" android:label="Authored QA OBB owner">
    <activity android:name=".ObbOwnerActivity" android:exported="true">
      <intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
    </activity>
  </application>
</manifest>
XML
bounded link 60s "$bt/aapt2" link -o "$tmp/unsigned.apk" -I "$root/platforms/android-35/android.jar" --manifest "$tmp/AndroidManifest.xml" >"$tmp/link.log" 2>&1
mkdir "$tmp/classes" "$tmp/dex"
bounded javac 60s javac --release 8 -classpath "$root/platforms/android-35/android.jar" -d "$tmp/classes" "$source_dir/ObbOwnerActivity.java" >"$tmp/javac.log" 2>&1
bounded jar 30s jar cf "$tmp/classes.jar" -C "$tmp/classes" . >"$tmp/jar.log" 2>&1
bounded d8 60s "$bt/d8" --min-api 23 --lib "$root/platforms/android-35/android.jar" --output "$tmp/dex" "$tmp/classes.jar" >"$tmp/d8.log" 2>&1
bounded dex_insert 30s zip -q -j "$tmp/unsigned.apk" "$tmp/dex/classes.dex" >"$tmp/zip.log" 2>&1
bounded align 30s "$bt/zipalign" -f 4 "$tmp/unsigned.apk" "$tmp/aligned.apk" >"$tmp/align.log" 2>&1
bounded key 60s keytool -genkeypair -keystore "$tmp/fixture.jks" -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=Ephemeral QA OBB Fixture' >"$tmp/key.log" 2>&1
bounded sign 60s "$bt/apksigner" sign --ks "$tmp/fixture.jks" --ks-pass pass:android --out "$tmp/fixture.apk" "$tmp/aligned.apk" >"$tmp/sign.log" 2>&1
bounded signature 30s "$bt/apksigner" verify "$tmp/fixture.apk" >"$tmp/signature.log" 2>&1
phase=avd
export ANDROID_USER_HOME="$tmp/.android" ANDROID_SDK_HOME="$tmp"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME" ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | bounded avd_create 60s avdmanager create avd -n qa-obb -k "$image" -p "$ANDROID_AVD_HOME/qa-obb.avd" --force >"$tmp/avd.log" 2>&1
phase=boot
emulator -avd qa-obb -partition-size 6144 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on >"$tmp/emulator.log" 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS+420))
until [[ "$(timeout -k 2s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]]; do
  kill -0 "$emu_pid"
  (( SECONDS < deadline )) || exit 2
  sleep 2
done
bounded sdk_identity 15s adb shell getprop ro.build.version.sdk >"$tmp/sdk-id" 2>"$tmp/adb.err"
[[ "$(tr -d '\r' <"$tmp/sdk-id")" == 30 ]]
bounded cpu_identity 15s adb shell getprop ro.product.cpu.abi >"$tmp/cpu-id" 2>"$tmp/adb.err"
[[ "$(tr -d '\r' <"$tmp/cpu-id")" == x86_64 ]]
boot_exact=1
bounded install 120s adb install "$tmp/fixture.apk" >"$tmp/install.log" 2>&1
installed=1
grep -Fxq Success "$tmp/install.log"
bounded package_version 20s adb shell -T dumpsys package "$pkg" >"$tmp/package.log" 2>&1
grep -Eq '^[[:space:]]*versionCode=1([[:space:]]|$)' "$tmp/package.log"
bounded log_clear 15s adb logcat -c
bounded launcher 30s adb shell -T am start -W -n "$pkg/.ObbOwnerActivity" --es qa_run "$run" >"$tmp/start.log" 2>&1
grep -Eq '^Status: ok[[:space:]]*$' "$tmp/start.log"
sleep 5
bounded pid_before 10s adb shell -T pidof "$pkg" >"$tmp/pid-before" 2>"$tmp/adb.err"
before=$(tr -d '\r' <"$tmp/pid-before")
[[ "$before" =~ ^[1-9][0-9]*$ ]]
bounded app_log 20s bash -c 'ulimit -f 128; exec adb logcat -d -v threadtime -s QAObbOwner:I "*:S"' >"$tmp/app.log" 2>"$tmp/adb.err"
# Harmless shell read only, not a permission override or an attempted push.
rc=0
bounded shell_read 20s bash -c 'ulimit -f 16; exec adb shell -T "$1"' _ "stat -c %s '$remote' && sha256sum '$remote'" >"$tmp/read.out" 2>"$tmp/read.err" || rc=$?
bounded pid_after 10s adb shell -T pidof "$pkg" >"$tmp/pid-after" 2>"$tmp/adb.err"
after=$(tr -d '\r' <"$tmp/pid-after")
phase=classify_owner
python3 "$source_dir/owner_receipt.py" "$tmp/app.log" "$run" "$before" "$after" "$rc" "$tmp/read.out" "$tmp/read.err" "$out"
phase=complete
