timeout 100s adb install tiny/Candle.apk
adb logcat -c
adb shell monkey -p org.raftqa.candle -c android.intent.category.LAUNCHER 1 >/dev/null
for i in {1..60}; do
    adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    if grep -q '^RAFT_LOCALFOAM_' "$root/candle.log"; then
        grep -E '^RAFT_LOCALFOAM_(PASS|FAIL|RGB) [a-z0-9 ]+$' "$root/candle.log" || true
        if grep -qx 'RAFT_LOCALFOAM_PASS vulkan linear' "$root/candle.log"; then exit 0; fi
        if grep -q '^RAFT_LOCALFOAM_FAIL' "$root/candle.log"; then exit 1; fi
    fi
    sleep 2
done
echo RAFT_LOCALFOAM_TIMEOUT
exit 1
