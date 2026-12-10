#!/usr/bin/env bash
# Actual API30 shell-level OBB-shaped transfer; no original assets or Unity.
set -euo pipefail
umask 077
export LC_ALL=C
test "${GITHUB_REPOSITORY:-}" = alwansan/raf
test "${GITHUB_REF:-}" = refs/heads/qa/android-emulator
test "$(uname -m)" = x86_64
cd "$GITHUB_WORKSPACE"
verify=qa/evidence/obb-post-push/verify-obb.sh
test "$(git hash-object "$verify")" = 352b52319b87e10911693e89644b642c06b0ba9b
out="$GITHUB_WORKSPACE/evidence/obb-transport-safe.json"
mkdir -p "$(dirname "$out")"
tmp=$(mktemp -d)
phase=setup
emu_pid=
installed=0
remote_created=0
boot_exact=0
positive=0
negative=0
mutated_exact=0
remote_removed=0
cleanup_ok=1
pkg=org.raft.qa.transport
version=1
size=2328136268
offset=2147483648
remote="/sdcard/Android/obb/$pkg/main.$version.$pkg.obb"
exec 3>&1
bounded() {
  local name="$1" limit="$2" rc=0
  shift 2
  phase="$name"
  printf 'QA_OBB_BEGIN phase=%s\n' "$name" >&3
  timeout -k 3s "$limit" "$@" || rc=$?
  printf 'QA_OBB_END phase=%s rc=%s\n' "$name" "$rc" >&3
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
    if [[ "$remote_created" == 1 && "$remote_removed" != 1 ]]; then
      timeout -k 3s 20s adb shell -T "rm -f '$remote' && test ! -e '$remote'" >"$tmp/remove-cleanup.log" 2>&1
      if [[ $? == 0 ]]; then remote_removed=1; else cleanup_ok=0; fi
    fi
    if [[ "$installed" == 1 ]]; then
      timeout -k 3s 30s adb uninstall "$pkg" >"$tmp/uninstall.log" 2>&1
      [[ $? == 0 ]] && grep -Fxq Success "$tmp/uninstall.log" || cleanup_ok=0
    fi
    timeout -k 3s 10s adb emu kill >/dev/null 2>&1 || true
    reap "$emu_pid" || cleanup_ok=0
  fi
  timeout -k 3s 30s rm -rf -- "$tmp" || cleanup_ok=0
  if [[ "$rc" == 0 && "$cleanup_ok" != 1 ]]; then rc=1; fi
  python3 - "$out" "$rc" "$last" "$boot_exact" "$installed" "$positive" "$negative" "$mutated_exact" "$remote_removed" "$cleanup_ok" <<'PY'
import json,sys
from pathlib import Path
out,rc,phase,*flags=sys.argv[1:]
boot,installed,positive,negative,mutated,removed,cleanup=[v=='1' for v in flags]
q=dict(status='ACTUAL_AUTHORED_OBB_PASS' if rc=='0' and phase=='complete' and all((boot,installed,positive,negative,mutated,removed,cleanup)) else 'INCOMPLETE_OR_REJECTED',exit_code=int(rc),last_phase=phase,api30_x86_64_observed=boot,fixture_installed=installed,logical_bytes=2328136268,mutation_offset=2147483648,remote_original_hash_and_size_exact=positive,old_hash_rejected_after_mutation=negative,remote_mutated_hash_and_size_exact=mutated,remote_file_removed=removed,cleanup_ok=cleanup,requested_gpu='lavapipe',fixture_only=True,original_game=False,unity_open_verified=False,actual_gpu_draw_verified=False,physical_phone=False,xapk=False)
Path(out).write_text(json.dumps(q,sort_keys=True)+'\n')
print('QA_OBB_RECEIPT '+json.dumps(q,sort_keys=True))
if rc=='0' and q['status']!='ACTUAL_AUTHORED_OBB_PASS':sys.exit(1)
PY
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
  <application android:debuggable="false" android:hasCode="false" android:label="Authored QA OBB transport"/>
</manifest>
XML
bounded link 60s "$bt/aapt2" link -o "$tmp/unsigned.apk" -I "$root/platforms/android-35/android.jar" --manifest "$tmp/AndroidManifest.xml" >"$tmp/link.log" 2>&1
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
phase=capacity
available=$(df -Pk "$tmp" | awk 'END{print $4}')
[[ "$available" =~ ^[0-9]+$ && "$available" -ge 3000000 ]]
bounded guest_capacity 15s adb shell -T df -k /sdcard >"$tmp/df.log" 2>&1
available=$(awk 'END{print $4}' "$tmp/df.log")
[[ "$available" =~ ^[0-9]+$ && "$available" -ge 2600000 ]]
bounded install 120s adb install "$tmp/fixture.apk" >"$tmp/install.log" 2>&1
installed=1
grep -Fxq Success "$tmp/install.log"
bounded package_version 20s adb shell -T dumpsys package "$pkg" >"$tmp/package.log" 2>&1
grep -Eq '^[[:space:]]*versionCode=1([[:space:]]|$)' "$tmp/package.log"
phase=host_fixture
python3 - "$tmp/payload.obb" "$size" "$offset" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]); size,offset=map(int,sys.argv[2:])
with p.open('wb') as f:
    f.truncate(size);f.seek(offset);f.write(b'RAFT QA ABOVE SIGNED INT32');f.seek(-1,2);f.write(b'Z')
assert p.stat().st_size==size
PY
bounded host_hash 120s sha256sum "$tmp/payload.obb" >"$tmp/hash.log"
read -r digest _ <"$tmp/hash.log"
[[ "$digest" =~ ^[0-9a-f]{64}$ ]]
bounded obb_dir 20s adb shell -T "mkdir -p '/sdcard/Android/obb/$pkg' && test ! -e '$remote'" >"$tmp/dir.log" 2>&1
remote_created=1
bounded push 300s adb push "$tmp/payload.obb" "$remote" >"$tmp/push.log" 2>&1
bounded verify_initial 210s bash "$verify" "$pkg" "$version" "$size" "$digest" >"$tmp/verify.log" 2>&1
grep -Fxq 'RAFT_OBB_VERIFY status=PASS remote_size_and_sha256_exact=true unity_open_verified=false game_verified=false' "$tmp/verify.log"
positive=1
bounded mutate_guest 30s adb shell -T "printf X | dd of='$remote' bs=1 seek=$offset conv=notrunc" >"$tmp/mutate.log" 2>&1
rc=0
bounded verify_old_digest 210s bash "$verify" "$pkg" "$version" "$size" "$digest" >"$tmp/reject.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]]
grep -Fxq 'RAFT_OBB_VERIFY status=REJECT phase=bytes_or_destination rc=0' "$tmp/reject.log"
negative=1
phase=host_mutation
python3 - "$tmp/payload.obb" "$size" "$offset" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]);size,offset=map(int,sys.argv[2:])
with p.open('r+b') as f:f.seek(offset);f.write(b'X')
assert p.stat().st_size==size
PY
bounded host_mutated_hash 120s sha256sum "$tmp/payload.obb" >"$tmp/mutated-hash.log"
read -r changed _ <"$tmp/mutated-hash.log"
[[ "$changed" =~ ^[0-9a-f]{64}$ && "$changed" != "$digest" ]]
bounded verify_mutated 210s bash "$verify" "$pkg" "$version" "$size" "$changed" >"$tmp/verify-mutated.log" 2>&1
grep -Fxq 'RAFT_OBB_VERIFY status=PASS remote_size_and_sha256_exact=true unity_open_verified=false game_verified=false' "$tmp/verify-mutated.log"
mutated_exact=1
bounded remove_remote 30s adb shell -T "rm -f '$remote' && test ! -e '$remote'" >"$tmp/remove.log" 2>&1
remote_removed=1
phase=complete
