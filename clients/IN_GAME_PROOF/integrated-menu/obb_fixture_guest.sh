#!/usr/bin/env bash
# Small authored Android app and opaque generated expansion payloads only.
# No original APK, assets, Unity project, network service, or release output.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
d="$RUNNER_TEMP/obb-fixture-private"
mkdir -m 700 "$d"
export ANDROID_SERIAL=emulator-5554
export ANDROID_AVD_HOME="$d/avd"
mkdir "$ANDROID_AVD_HOME"
sdk="$ANDROID_HOME"
export PATH="$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$sdk/build-tools/35.0.0:$PATH"
pkg=com.alwansan.raft.androidtest
run="$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
pid=
phase=setup
exec 3>&1
bounded(){
    local name="$1" limit="$2" rc=0
    shift 2
    phase="$name"
    printf 'RAFT_OBB_FIXTURE_BEGIN phase=%s\n' "$name" >&3
    timeout --kill-after=5s "$limit" "$@" || rc=$?
    printf 'RAFT_OBB_FIXTURE_END phase=%s exit=%s\n' "$name" "$rc" >&3
    return "$rc"
}
finish(){
    local rc=$?
    if [ -n "$pid" ]; then
        timeout --kill-after=5s 15s adb emu kill >/dev/null 2>&1 || true
        kill "$pid" 2>/dev/null || true
        for i in $(seq 1 5); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
        if kill -0 "$pid" 2>/dev/null; then kill -KILL "$pid" 2>/dev/null || true; fi
    fi
    printf 'RAFT_OBB_FIXTURE_EXIT phase=%s exit=%s\n' "$phase" "$rc"
}
trap finish EXIT
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
image='system-images;android-30;google_apis;x86_64'
bounded sdk 600s sdkmanager "$image" platform-tools emulator 'build-tools;35.0.0' 'platforms;android-35' > "$d/sdk.log" 2>&1
bounded gpu 30s emulator -help-gpu > "$d/gpu.log" 2>&1
grep -iw lavapipe "$d/gpu.log" >/dev/null
phase=build
cat > "$d/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.alwansan.raft.androidtest" android:versionCode="77" android:versionName="0.0.77">
  <uses-sdk android:minSdkVersion="23" android:targetSdkVersion="35"/>
  <application android:label="CI OBB fixture" android:allowBackup="false" android:debuggable="false">
    <activity android:name=".ObbFixtureActivity" android:exported="true"/>
  </application>
</manifest>
XML
mkdir "$d/classes" "$d/dex"
jarpath="$sdk/platforms/android-35/android.jar"
bounded javac 90s javac -source 8 -target 8 -cp "$jarpath" -d "$d/classes" clients/IN_GAME_PROOF/integrated-menu/ObbFixtureActivity.java > "$d/javac.log" 2>&1
jar cf "$d/classes.jar" -C "$d/classes" .
bounded dex 90s d8 --lib "$jarpath" --min-api 23 --output "$d/dex" "$d/classes.jar" > "$d/d8.log" 2>&1
bounded aapt 60s aapt package -f -M "$d/AndroidManifest.xml" -I "$jarpath" -F "$d/base.apk" > "$d/aapt.log" 2>&1
zip -jq "$d/base.apk" "$d/dex/classes.dex"
bounded align 60s zipalign -f 4 "$d/base.apk" "$d/aligned.apk"
bounded key 60s keytool -genkeypair -keystore "$d/test.jks" -storepass android -keypass android -alias test -keyalg RSA -keysize 2048 -validity 10 -dname 'CN=Disposable CI fixture' > "$d/key.log" 2>&1
bounded sign 60s apksigner sign --ks "$d/test.jks" --ks-pass pass:android --key-pass pass:android --out "$d/fixture.apk" "$d/aligned.apk"
bounded signature 60s apksigner verify "$d/fixture.apk"
aapt dump badging "$d/fixture.apk" > "$d/badging.log"
grep -F "package: name='$pkg' versionCode='77'" "$d/badging.log" >/dev/null
grep -Fx "targetSdkVersion:'35'" "$d/badging.log" >/dev/null
printf 'RAFT_OBB_FIXTURE_PACKAGE authored=true signed=true target_sdk=35 permissions_granted=false original_game=false\n'
printf 'no\n' | bounded avd 60s avdmanager create avd -n raft-obb -k "$image" -p "$ANDROID_AVD_HOME/raft-obb.avd" --force > "$d/avd.log" 2>&1
phase=boot
emulator -avd raft-obb -partition-size 12288 -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > "$d/emulator.log" 2>&1 &
pid=$!
booted=0
for i in $(seq 1 100); do
    if [ "$(timeout --kill-after=3s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1;break;fi
    kill -0 "$pid" 2>/dev/null || exit 2
    sleep 5
done
test "$booted" = 1
test "$(bounded api 15s adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(bounded abi 15s adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
abis="$(bounded abis 15s adb shell getprop ro.product.cpu.abilist | tr -d '\r')"
case "$abis" in *arm64-v8a*) ;; *) exit 2;; esac
bounded install 120s adb install "$d/fixture.apk" > "$d/install.log" 2>&1
phase=negative_control
rc=0
timeout --kill-after=5s 20s adb shell mkdir -p "/sdcard/Android/obb/$pkg" > "$d/shell-mkdir.log" 2>&1 || rc=$?
test "$rc" = 1
grep -F 'Permission denied' "$d/shell-mkdir.log" >/dev/null
printf 'RAFT_OBB_FIXTURE_NEGATIVE ordinary_shell_mkdir_denied=true exit=1 api=30\n'
for arm in SMALL LARGE; do
    phase="generate_$arm"
    size=65536
    if [ "$arm" = LARGE ]; then size=2328107340; fi
    digest="$(python3 - "$d/fixture.obb" "$size" <<'PY'
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]); n=int(sys.argv[2])
with p.open('wb') as f:
    f.truncate(n); f.write(b'RAFT_AUTHORED_OBB_FIXTURE_HEAD')
    tail=b'RAFT_AUTHORED_OBB_FIXTURE_TAIL'; f.seek(n-len(tail)); f.write(tail)
assert p.stat().st_size==n
with p.open('rb') as f: print(hashlib.file_digest(f,'sha256').hexdigest())
PY
)"
    [[ "$digest" =~ ^[0-9a-f]{64}$ ]]
    bounded force_stop 20s adb shell am force-stop "$pkg"
    phase="stage_$arm"
    timeout --kill-after=20s 900s bash clients/IN_GAME_PROOF/integrated-menu/private_obb_stage.sh "$d/fixture.obb" "$pkg" 77 "$digest"
    bounded clear 20s adb logcat -c
    bounded launch 45s adb shell am start -W -n "$pkg/.ObbFixtureActivity" --es run "$run" --es arm "$arm" --es sha "$digest" --el bytes "$size" > "$d/start.log" 2>&1
    phase="app_read_$arm"
    accepted=0
    for i in $(seq 1 80); do
        before="$(timeout --kill-after=3s 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
        if ! timeout --kill-after=5s 20s adb logcat -d -v threadtime > "$d/app.log" 2>&1; then exit 2; fi
        after="$(timeout --kill-after=3s 8s adb shell pidof "$pkg" 2>/dev/null | tr -d '\r' || true)"
        result="$(python3 - "$d/app.log" "$run" "$arm" "$size" "$before" "$after" <<'PY'
import re,sys
from pathlib import Path
p,run,arm,size,before,after=sys.argv[1:]
if not re.fullmatch(r'[1-9][0-9]*',before) or before!=after:
    print('PENDING');sys.exit()
lines=Path(p).read_text(errors='replace').splitlines()
rows=[]
for line in lines:
    m=re.fullmatch(r'\d\d-\d\d\s+\d\d:\d\d:\d\d\.\d+\s+(\d+)\s+\d+\s+[VDIWEFAS]\s+RaftObbFixture\s*:\s*(.*)',line)
    if m and m[1]==before: rows.append(m[2].strip())
expected=f'RAFT_OBB_FIXTURE_PASS run={run} arm={arm} bytes={size} exact_sha=true app_uid=true getObbDir=true'
if rows==[expected]:print('PASS')
elif rows:print('FAIL')
else:print('PENDING')
PY
)"
        case "$result" in PASS) accepted=1;break;; FAIL) echo "RAFT_OBB_FIXTURE_READ_REJECTED arm=$arm";exit 2;; PENDING) sleep 3;; *) exit 2;; esac
    done
    test "$accepted" = 1
    printf 'RAFT_OBB_FIXTURE_APP_RECEIPT run=%s arm=%s bytes=%s stable_pid=true exact_sha=true app_uid=true getObbDir=true\n' "$run" "$arm" "$size"
    rm "$d/fixture.obb"
done
phase=complete
printf 'RAFT_OBB_FIXTURE_COMPLETE api=30 requested_gpu=lavapipe small_and_large=true original_bytes=false game_runtime=false white_mesh_repair_verified=false\n'
