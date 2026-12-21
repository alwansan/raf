# Only the disposable API 30 guest may receive this test.
[[ "$ANDROID_SERIAL" == emulator-5554 && "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 100s adb install tiny/Candle.apk
pkg=org.raftqa.candle
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$component" == "$pkg/"* ]] || { echo RAFT_DEPTHCOLOR_NO_ACTIVITY; exit 1; }
adb logcat -c
timeout 60s adb shell am start -W -n "$component" > "$root/launch.log"
grep -q '^Status: ok' "$root/launch.log" || { echo RAFT_DEPTHCOLOR_LAUNCH_FAIL; exit 1; }
echo RAFT_DEPTHCOLOR_LAUNCHED
result="/sdcard/Android/data/$pkg/files/depthcolor.txt"
for i in {1..120}; do
    adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    if (( i % 3 == 0 )); then
        adb shell cat "$result" 2>/dev/null | tr -d '\r' >> "$root/candle.log" || true
    fi
    if grep -Eq '^RAFT_DEPTHCOLOR_(PASS|FAIL) ' "$root/candle.log"; then break; fi
    if (( i % 5 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then
        echo RAFT_DEPTHCOLOR_PROCESS_EXIT
        break
    fi
    if (( i % 30 == 0 )); then
        adb shell dumpsys activity activities > "$root/activity.log"
        if grep 'mResumedActivity' "$root/activity.log" | grep -Fq "$pkg"; then echo RAFT_DEPTHCOLOR_RESUMED; else echo RAFT_DEPTHCOLOR_NOT_RESUMED; fi
        if grep -q 'Unity' "$root/candle.log"; then echo RAFT_DEPTHCOLOR_UNITY_LOG; fi
    fi
    sleep 2
done
grep -E '^RAFT_DEPTHCOLOR_(PASS|FAIL|RGB|STAGE) [a-z0-9 ]+$' "$root/candle.log" | awk '!seen[$0]++' || true
if grep -qx 'RAFT_DEPTHCOLOR_PASS vulkan linear' "$root/candle.log"; then exit 0; fi
if grep -q '^RAFT_DEPTHCOLOR_FAIL' "$root/candle.log"; then exit 1; fi
adb logcat -d -b crash -v raw > "$root/crash.log"
if grep -Eq 'Fatal signal|FATAL EXCEPTION' "$root/crash.log"; then echo RAFT_DEPTHCOLOR_GUEST_CRASH; fi
if grep -qi 'exception' "$root/candle.log"; then echo RAFT_DEPTHCOLOR_UNITY_EXCEPTION; fi
echo RAFT_DEPTHCOLOR_NO_RESULT
exit 1
