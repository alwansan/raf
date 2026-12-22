# Only the disposable API 30 guest may receive this test.
[[ "$ANDROID_SERIAL" == emulator-5554 && "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 100s adb install tiny/Candle.apk
pkg=org.raftqa.candle
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$component" == "$pkg/"* ]] || { echo RAFT_DPI_NO_ACTIVITY; exit 1; }
result="/sdcard/Android/data/$pkg/files/dpi.txt"
capture(){
    timeout 15s adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    timeout 10s adb shell cat "$result" 2>/dev/null | tr -d '\r' >> "$root/candle.log" || true
    grep -E '^RAFT_DPI_(PASS|FAIL|RGB|STAGE) [a-z0-9 ]+$' "$root/candle.log" >> "$root/markers" || true
}
: > "$root/markers"
adb logcat -c
for attempt in 1 2; do
    timeout 60s adb shell am start -W -n "$component" > "$root/launch.log"
    grep -q '^Status: ok' "$root/launch.log" || { echo RAFT_DPI_LAUNCH_FAIL; exit 1; }
    echo "RAFT_DPI_LAUNCHED $attempt"
    for i in {1..120}; do
        capture
        if grep -Eq '^RAFT_DPI_(PASS|FAIL) ' "$root/markers"; then break; fi
        if (( i % 5 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then
            echo RAFT_DPI_PROCESS_EXIT
            exit 1
        fi
        if (( i % 30 == 0 )); then
            adb shell dumpsys window windows > "$root/window.log"
            if grep 'mCurrentFocus' "$root/window.log" | grep -Fq "$pkg"; then echo RAFT_DPI_FOCUSED; else echo RAFT_DPI_NO_FOCUS; fi
            echo "RAFT_DPI_UNITY_LINES $(wc -l < "$root/candle.log")"
            if [[ "$attempt" == 1 && "$i" == 60 && ! -s "$root/markers" ]]; then break; fi
        fi
        sleep 2
    done
    capture
    awk '!seen[$0]++' "$root/markers"
    if grep -q '^RAFT_DPI_FAIL' "$root/markers"; then exit 1; fi
    if grep -qx 'RAFT_DPI_PASS vulkan linear' "$root/markers"; then
        awk '
        BEGIN {
            split("219 220 221 440 220 221 220 219",dpi," ")
            split("64 64 32 32 64 16 16 64",size," ")
        }
        $1=="RAFT_DPI_STAGE" && $2=="dpi" {
            if(NF!=7 || $3!~/^[0-7]$/ || $4!=dpi[$3+1] || $5!=size[$3+1] || $6<1 || $6>9216 || $7!="0") bad=1
            seen[$3]=1
        }
        END {for(i=0;i<8;i++)if(!(i in seen))bad=1;exit bad+0}
        ' "$root/markers" || { echo RAFT_DPI_INVALID_READBACK; exit 1; }
        exit 0
    fi
    adb logcat -d -b crash -v raw > "$root/crash.log"
    if grep -Eq 'Fatal signal|FATAL EXCEPTION' "$root/crash.log"; then echo RAFT_DPI_GUEST_CRASH; exit 1; fi
    if grep -qi 'exception' "$root/candle.log"; then echo RAFT_DPI_UNITY_EXCEPTION; exit 1; fi
    if [[ -s "$root/markers" || "$attempt" == 2 ]]; then break; fi
    if ! adb shell pidof "$pkg" >/dev/null; then echo RAFT_DPI_PROCESS_EXIT; exit 1; fi
    echo RAFT_DPI_RESTART_BEFORE_ENGINE
    adb shell am force-stop "$pkg"
done
echo RAFT_DPI_NO_RESULT
exit 1
