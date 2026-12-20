timeout 100s adb install tiny/Candle.apk
adb logcat -c
adb shell monkey -p org.raftqa.candle -c android.intent.category.LAUNCHER 1 >/dev/null
for i in {1..60}; do
    adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    if grep -q '^RAFT_PATTERN_' "$root/candle.log"; then
        grep -E '^RAFT_PATTERN_(PASS|FAIL|RGB) [a-zA-Z0-9_ .-]+$' "$root/candle.log" || true
        if grep -qx 'RAFT_PATTERN_PASS vulkan linear' "$root/candle.log"; then exit 0; fi
        if grep -q '^RAFT_PATTERN_FAIL' "$root/candle.log"; then exit 1; fi
    fi
    sleep 2
done
echo RAFT_PATTERN_TIMEOUT
exit 1
