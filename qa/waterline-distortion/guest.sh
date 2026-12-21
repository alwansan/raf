# Only the disposable API 30 guest may receive this test.
[[ "$ANDROID_SERIAL" == emulator-5554 && "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 100s adb install tiny/Candle.apk
pkg=org.raftqa.candle
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$component" == "$pkg/"* ]] || { echo RAFT_DISTORT_NO_ACTIVITY; exit 1; }
result="/sdcard/Android/data/$pkg/files/distort.txt"
capture(){
    timeout 15s adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    timeout 10s adb shell cat "$result" 2>/dev/null | tr -d '\r' >> "$root/candle.log" || true
    grep -E '^RAFT_DISTORT_(PASS|FAIL|RGB|STAGE) [a-z0-9 ]+$' "$root/candle.log" >> "$root/markers" || true
}
: > "$root/markers"
adb logcat -c
for attempt in 1 2; do
    timeout 60s adb shell am start -W -n "$component" > "$root/launch.log"
    grep -q '^Status: ok' "$root/launch.log" || { echo RAFT_DISTORT_LAUNCH_FAIL; exit 1; }
    echo "RAFT_DISTORT_LAUNCHED $attempt"
    for i in {1..120}; do
        capture
        if grep -Eq '^RAFT_DISTORT_(PASS|FAIL) ' "$root/markers"; then break; fi
        if (( i % 5 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then
            echo RAFT_DISTORT_PROCESS_EXIT
            exit 1
        fi
        if (( i % 30 == 0 )); then
            adb shell dumpsys window windows > "$root/window.log"
            if grep 'mCurrentFocus' "$root/window.log" | grep -Fq "$pkg"; then echo RAFT_DISTORT_FOCUSED; else echo RAFT_DISTORT_NO_FOCUS; fi
            echo "RAFT_DISTORT_UNITY_LINES $(wc -l < "$root/candle.log")"
            if [[ "$attempt" == 1 && "$i" == 60 && ! -s "$root/markers" ]]; then break; fi
        fi
        sleep 2
    done
    capture
    awk '!seen[$0]++' "$root/markers"
    if grep -q '^RAFT_DISTORT_FAIL' "$root/markers"; then exit 1; fi
    if grep -qx 'RAFT_DISTORT_PASS vulkan linear' "$root/markers"; then
        awk '
        BEGIN {expected[0]=3520;expected[1]=3584;expected[2]=0;expected[3]=0;expected[4]=3520}
        $1=="RAFT_DISTORT_RGB" {
            if(NF!=6 || $2!~/^[0-4]$/ || $3!=expected[$2] || $4!="0" || $5!="0" || $6!="0") bad=1
            seen[$2]=1
        }
        END {for(i=0;i<5;i++)if(!(i in seen))bad=1;exit bad+0}
        ' "$root/markers" || { echo RAFT_DISTORT_INVALID_READBACK; exit 1; }
        exit 0
    fi
    adb logcat -d -b crash -v raw > "$root/crash.log"
    if grep -Eq 'Fatal signal|FATAL EXCEPTION' "$root/crash.log"; then echo RAFT_DISTORT_GUEST_CRASH; exit 1; fi
    if grep -qi 'exception' "$root/candle.log"; then echo RAFT_DISTORT_UNITY_EXCEPTION; exit 1; fi
    if [[ -s "$root/markers" || "$attempt" == 2 ]]; then break; fi
    if ! adb shell pidof "$pkg" >/dev/null; then echo RAFT_DISTORT_PROCESS_EXIT; exit 1; fi
    echo RAFT_DISTORT_RESTART_BEFORE_ENGINE
    adb shell am force-stop "$pkg"
done
echo RAFT_DISTORT_NO_RESULT
exit 1
