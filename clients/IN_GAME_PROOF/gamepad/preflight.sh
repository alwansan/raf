#!/usr/bin/env bash
set -euo pipefail
sdk=${ANDROID_HOME:?}
export PATH="$sdk/build-tools/35.0.0:$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$PATH"
image='system-images;android-30;google_apis;x86_64'
sudo chmod a+rw /dev/kvm
# Headless QEMU still links PulseAudio at startup.
sudo apt-get -o Acquire::Retries=3 update -qq
sudo apt-get -o Acquire::Retries=3 install -y --no-install-recommends libpulse0 libxkbcommon-x11-0 libxcb-cursor0 libnss3 libgl1 libasound2t64
gcc -static -O2 -Wall -Werror pad.c -o pad
timeout 600 sdkmanager "$image" 'platforms;android-30' 'build-tools;35.0.0' emulator platform-tools >/dev/null
jar="$sdk/platforms/android-30/android.jar"
mkdir classes
javac --release 8 -classpath "$jar" -d classes Probe.java
d8 --min-api 30 --lib "$jar" --output . classes/org/raftqa/pad/*.class
cat > AndroidManifest.xml <<'EOF'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.raftqa.pad">
 <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="30"/>
 <application android:theme="@android:style/Theme.Material.Light.NoActionBar">
  <activity android:name=".Probe" android:exported="true"/>
 </application>
</manifest>
EOF
aapt package -M AndroidManifest.xml -I "$jar" -F probe.apk
zip -q probe.apk classes.dex
keytool -genkeypair -keystore test.jks -storepass android -keypass android -alias demo -keyalg RSA -dname CN=Test
apksigner sign --ks test.jks --ks-pass pass:android probe.apk
export ANDROID_AVD_HOME="$RUNNER_TEMP/pad-avd"
mkdir "$ANDROID_AVD_HOME"
test -s "$sdk/system-images/android-30/google_apis/x86_64/system.img"
adb start-server
test "$(adb devices | awk 'NF && NR>1 {n++} END{print n+0}')" = 0
emulator -version
df -h "$RUNNER_TEMP"
printf 'no\n' | avdmanager create avd -n padqa -k "$image" -p "$ANDROID_AVD_HOME/padqa.avd" --force
emulator -list-avds | grep -Fx padqa
emulator -avd padqa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > emulator.log 2>&1 &
emu=$!
cleanup() {
    rc=$?
    if (( rc != 0 )); then
        tail -60 emulator.log
        adb devices
    fi
    kill "$emu" 2>/dev/null || true
}
trap cleanup EXIT
export ANDROID_SERIAL=emulator-5554
booted=0
for i in {1..100}; do
    if [[ "$(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]]; then
        booted=1
        break
    fi
    if ! kill -0 "$emu" 2>/dev/null; then
        echo "::error::Android emulator terminated before boot"
        exit 2
    fi
    sleep 4
done
test "$booted" = 1
test "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
test "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
echo "PADQA booted api=30 abi=x86_64"
adb root
timeout 30 adb wait-for-device
adb shell id
adb shell ls -l /dev/uinput
adb push pad /data/local/tmp/raft-pad
adb shell chmod 755 /data/local/tmp/raft-pad
adb install probe.apk
adb shell wm dismiss-keyguard
adb shell am start -W -n org.raftqa.pad/.Probe
printf 'down\na\n' | timeout 20 adb shell -T /data/local/tmp/raft-pad
adb logcat -d -s PADQA:I AndroidRuntime:E -v brief | tee pad.log
test "$(grep -c 'EDGE ' pad.log)" = 6
test "$(grep -c 'CLICK ' pad.log)" = 1
grep -F 'CLICK count=1 focused=true edges=6 centerEdges=2 invalid=false' pad.log
if grep -q 'invalid=true' pad.log; then exit 1; fi

# Compare the two WindowManager dump scopes on the same focused API 30 activity.
for scope in windows displays; do
    timeout 12 adb shell dumpsys window "$scope" > "$scope.txt"
    echo "PADQA scope=$scope focus_rows=$(grep -c 'mCurrentFocus=' "$scope.txt" || true) matched=$(grep -c 'mCurrentFocus=.*org.raftqa.pad/' "$scope.txt" || true)"
done
python3 - <<'PY'
import re
from pathlib import Path
rows = [l.strip() for l in Path('displays.txt').read_text().splitlines() if 'mCurrentFocus=' in l]
assert len(rows)==1 and re.fullmatch(r'mCurrentFocus=Window\{\S+ u0 org\.raftqa\.pad/[^ }\s]+\}',rows[0]), 'display owner mismatch'
print('PADQA_DISPLAY_FOCUS_PASS')
PY
