#!/usr/bin/env bash
set -euo pipefail
sdk=${ANDROID_HOME:?}
export PATH="$sdk/build-tools/35.0.0:$sdk/platform-tools:$sdk/emulator:$sdk/cmdline-tools/latest/bin:$PATH"
image='system-images;android-30;google_apis;x86_64'
sudo chmod a+rw /dev/kvm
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
export ANDROID_SERIAL=emulator-5554
printf 'no\n' | avdmanager create avd -n padqa -k "$image" --force >/dev/null
emulator -avd padqa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > emulator.log 2>&1 &
emu=$!
trap 'kill "$emu" || true' EXIT
timeout 240 adb wait-for-device
timeout 240 bash -c 'until [[ $(adb shell getprop sys.boot_completed | tr -d "\r") == 1 ]]; do sleep 2; done'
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
test "$(grep -c 'EDGE ' pad.log)" = 4
test "$(grep -c 'CLICK ' pad.log)" = 1
grep -F 'CLICK count=1 focused=true edges=4 invalid=false' pad.log
! grep -q 'invalid=true' pad.log
