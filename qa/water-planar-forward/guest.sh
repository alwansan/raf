timeout 100s adb install tiny/Candle.apk
pkg=org.raftqa.candle
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$component" == "$pkg/"* ]] || { echo RAFT_PLANARFWD_NO_ACTIVITY; exit 1; }
adb logcat -c
timeout 60s adb shell am start -W -n "$component" > "$root/launch.log"
grep -q '^Status: ok' "$root/launch.log" || { echo RAFT_PLANARFWD_LAUNCH_FAIL; exit 1; }
echo RAFT_PLANARFWD_LAUNCHED
for i in {1..90}; do
    adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    if grep -Eq '^RAFT_PLANARFWD_(PASS|FAIL) ' "$root/candle.log"; then break; fi
    if (( i % 5 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then
        echo RAFT_PLANARFWD_PROCESS_EXIT
        break
    fi
    sleep 2
done
grep -E '^RAFT_PLANARFWD_(PASS|FAIL|RGB|STAGE) [a-z0-9 ]+$' "$root/candle.log" || true
if grep -qx 'RAFT_PLANARFWD_PASS vulkan linear' "$root/candle.log"; then exit 0; fi
if grep -q '^RAFT_PLANARFWD_FAIL' "$root/candle.log"; then exit 1; fi
adb logcat -d -b crash -v raw > "$root/crash.log"
if grep -Eq 'Fatal signal|FATAL EXCEPTION' "$root/crash.log"; then echo RAFT_PLANARFWD_GUEST_CRASH; fi
if grep -qi 'exception' "$root/candle.log"; then echo RAFT_PLANARFWD_UNITY_EXCEPTION; fi
echo RAFT_PLANARFWD_NO_RESULT
exit 1
