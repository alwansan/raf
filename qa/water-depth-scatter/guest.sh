# Only the disposable API 30 guest may receive this test.
[[ "$ANDROID_SERIAL" == emulator-5554 && "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 100s adb install tiny/Candle.apk
pkg=org.raftqa.candle
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$component" == "$pkg/"* ]] || { echo RAFT_DEPTHSCATTER_NO_ACTIVITY; exit 1; }
adb logcat -c
timeout 60s adb shell am start -W -n "$component" > "$root/launch.log"
grep -q '^Status: ok' "$root/launch.log" || { echo RAFT_DEPTHSCATTER_LAUNCH_FAIL; exit 1; }
echo RAFT_DEPTHSCATTER_LAUNCHED
result="/sdcard/Android/data/$pkg/files/depthscatter.txt"
for i in {1..120}; do
    adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    if (( i % 3 == 0 )); then
        adb shell cat "$result" 2>/dev/null | tr -d '\r' >> "$root/candle.log" || true
    fi
    if grep -Eq '^RAFT_DEPTHSCATTER_(PASS|FAIL) ' "$root/candle.log"; then break; fi
    if (( i % 5 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then
        echo RAFT_DEPTHSCATTER_PROCESS_EXIT
        break
    fi
    if (( i % 30 == 0 )); then
        adb shell dumpsys activity activities > "$root/activity.log"
        if grep 'mResumedActivity' "$root/activity.log" | grep -Fq "$pkg"; then echo RAFT_DEPTHSCATTER_RESUMED; else echo RAFT_DEPTHSCATTER_NOT_RESUMED; fi
        if grep -q 'Unity' "$root/candle.log"; then echo RAFT_DEPTHSCATTER_UNITY_LOG; fi
    fi
    sleep 2
done
grep -E '^RAFT_DEPTHSCATTER_(PASS|FAIL|RGB|STAGE) [a-z0-9 ]+$' "$root/candle.log" | awk '!seen[$0]++' || true
if grep -qx 'RAFT_DEPTHSCATTER_PASS vulkan linear' "$root/candle.log"; then exit 0; fi
if grep -q '^RAFT_DEPTHSCATTER_FAIL' "$root/candle.log"; then exit 1; fi
adb logcat -d -b crash -v raw > "$root/crash.log"
if grep -Eq 'Fatal signal|FATAL EXCEPTION' "$root/crash.log"; then echo RAFT_DEPTHSCATTER_GUEST_CRASH; fi
if grep -qi 'exception' "$root/candle.log"; then echo RAFT_DEPTHSCATTER_UNITY_EXCEPTION; fi
echo RAFT_DEPTHSCATTER_NO_RESULT
exit 1
