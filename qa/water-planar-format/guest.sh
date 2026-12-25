# Only the disposable API 30 guest may receive this test.
[[ "$ANDROID_SERIAL" == emulator-5554 && "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
timeout 100s adb install tiny/Candle.apk
pkg=org.raftqa.candle
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$component" == "$pkg/"* ]] || { echo RAFT_LAYOUT_NO_ACTIVITY; exit 1; }
result="/sdcard/Android/data/$pkg/files/dpi.txt"
capture(){
    timeout 15s adb logcat -d -v raw Unity:I '*:S' > "$root/candle.log"
    timeout 10s adb shell cat "$result" 2>/dev/null | tr -d '\r' >> "$root/candle.log" || true
    grep -E '^RAFT_LAYOUT_(PASS|FAIL|RGB|STAGE) [a-z0-9 ]+$' "$root/candle.log" >> "$root/markers" || true
    grep -E '^RAFT_WATER_CAMERA ' "$root/candle.log" >> "$root/cameras" || true
}
: > "$root/markers"
: > "$root/cameras"
adb logcat -c
for attempt in 1 2; do
    timeout 60s adb shell am start -W -n "$component" > "$root/launch.log"
    grep -q '^Status: ok' "$root/launch.log" || { echo RAFT_LAYOUT_LAUNCH_FAIL; exit 1; }
    echo "RAFT_LAYOUT_LAUNCHED $attempt"
    for i in {1..120}; do
        capture
        if grep -Eq '^RAFT_LAYOUT_(PASS|FAIL) ' "$root/markers"; then break; fi
        if (( i % 5 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then
            echo RAFT_LAYOUT_PROCESS_EXIT
            exit 1
        fi
        if (( i % 30 == 0 )); then
            adb shell dumpsys window windows > "$root/window.log"
            if grep 'mCurrentFocus' "$root/window.log" | grep -Fq "$pkg"; then echo RAFT_LAYOUT_FOCUSED; else echo RAFT_LAYOUT_NO_FOCUS; fi
            echo "RAFT_LAYOUT_UNITY_LINES $(wc -l < "$root/candle.log")"
            if [[ "$attempt" == 1 && "$i" == 60 && ! -s "$root/markers" ]]; then break; fi
        fi
        sleep 2
    done
    capture
    awk '!seen[$0]++' "$root/markers"
    if grep -q '^RAFT_LAYOUT_FAIL' "$root/markers"; then exit 1; fi
    if grep -qx 'RAFT_LAYOUT_PASS vulkan linear' "$root/markers"; then
        awk '/^RAFT_WATER_CAMERA id=.* sample=1 path=Forward layer0=False .*depthShader=2:True maskShader=1:True .*pixelsVerified=false/ {seen[$2]=1}
             END {print "RAFT_WATER_CAMERA_PAIRS",length(seen);exit(length(seen)!=2)}' "$root/cameras"
        grep -qx 'RAFT_LAYOUT_STAGE profile 1280 576 30' "$root/markers" || exit 1
        grep -qx 'RAFT_LAYOUT_STAGE terrain 33 8' "$root/markers" || exit 1
        awk '
        BEGIN {
            split("512 512 512 512 256 128 256 512",dpi," ")
            split("256 256 256 256 128 256 512 256",size," ")
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="layout" {
            if(NF!=8 || $3!~/^[0-7]$/ || $4!=dpi[$3+1] || $5!=size[$3+1] || $6<1 || $6>9216 || $7!="0" || $8!="0") bad=1
            seen[$3]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="bias" {
            if(NF!=9 || $3!~/^[0-7]$/ || $9!="0")bad=1
            biases[$3]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="bands" {
            if(NF!=8 || $3!~/^[0-7]$/ || $4!~/^[01]$/ || $5+$6+$7+$8<1)bad=1
            for(j=5;j<=8;j++)if($j!~/^[0-9]+$/ || $j>9216)bad=1
            bands[$3,$4]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && ($2=="atlas" || $2=="reference") {
            if(NF!=6 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[0-2]$/ || $6!="0")bad=1
            checked[$2,$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="motion" {
            if(NF!=6 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[0-9]+$/ || $5<1 || $5>9216 || $6!="0")bad=1
            motion[$3,$4]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="offset" {
            if(NF!=9 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[0-2]$/ || $8!="0" || $9!="0")bad=1
            for(j=6;j<=7;j++)if($j!~/^[0-9]+$/ || $j>9216 || ($5==1 ? $j!=0 : $j<1))bad=1
            offset[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="mips" {
            if(NF!=7 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[0-2]$/ || $6!=2730 || $7!="0")bad=1
            mips[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="projected" {
            if(NF!=10 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[01]$/ || $6<1 || $6!=$7 || $10!="0")bad=1
            for(j=6;j<=9;j++)if($j!~/^[0-9]+$/ || $j>9216)bad=1
            projected[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="coordinates" {
            if(NF!=9 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[01]$/ || $9!~/^[0-9]+$/ || $9<1 || $9>9216)bad=1
            matches=0
            for(j=6;j<=8;j++){
                if($j!~/^[0-9]+$/ || $j>18432)bad=1
                if($j==0){if(route && route!=j)bad=1;route=j;matches++}
            }
            if(matches!=1 || route!=7)bad=1
            coords[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="model" {
            if(NF!=10 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[01]$/ || $6!="0" || $7!="0")bad=1
            for(j=8;j<=10;j++)if($j!~/^[0-9]+$/ || $j<1 || $j>9216)bad=1
            models[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="screen" {
            if(NF!=10 || $3!~/^[0-2]$/ || $4<128 || $5<128 || $4>1280 || $5>1280)bad=1
            for(j=4;j<=10;j++)if($j!~/^[0-9]+$/ || $j>1638400)bad=1
            if($6<=int($4*$5/40) || $6>=int($4*$5/2) || $7!="0" || $8<1 || $8>$6 || $10>=$6)bad=1
            if($3==1 ? ($9<1 || $9>$4*$5) : $9!=0)bad=1
            if(($3 in screenrow) && screenrow[$3]!=$0)bad=1
            screenrow[$3]=$0;screenw[$3]=$4;screenh[$3]=$5;screenwater[$3]=$6
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="display" {
            if(NF!=8 || $3!~/^[0-2]$/ || $4<1 || $5>2 || $6!="0" || $7<1 || $7>$4)bad=1
            for(j=4;j<=8;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if($3==1 ? $8<1 : $8!=0)bad=1
            if(($3 in displayrow) && displayrow[$3]!=$0)bad=1
            displayrow[$3]=$0;displaycount[$3]=$4
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="tide" {
            if(NF!=11 || $3!~/^[0-3]$/ || $4!~/^[0-9]+$/ || $7!="0" || $8!="0" || $9!="0")bad=1
            for(j=5;j<=11;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if(($3==2 ? $10!=0 : $10<1) || (($3==0 || $3==3) ? $11!=0 : $11<1))bad=1
            if(($3 in tideid) && tiderow[$3]!=$0)bad=1
            tideid[$3]=$4;tiderow[$3]=$0;surfaced[$3]=$5;submerged[$3]=$6;tidedelta[$3]=$10
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="intersection" {
            if(NF!=10 || $3!~/^[12]$/ || $4!~/^[0-9]+$/ || $5<=100 || $6<=100 || $7>100 || $8!="0" || $9!="0" || $10!="0")bad=1
            for(j=5;j<=10;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if(($3 in crossid) && crossrow[$3]!=$0)bad=1
            crossid[$3]=$4;crossrow[$3]=$0;upper[$3]=$5;lower[$3]=$6;seam[$3]=$7
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="occlusion" {
            if(NF!=9 || $3!~/^[0-3]$/ || $4!~/^[0-9]+$/ || $5<=100 || $7!="0" || $8!="0")bad=1
            for(j=5;j<=9;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if(($3<2 ? $6!=$5 : $6!=0) || ($3==3 && $9!=0))bad=1
            if(($3 in occid) && occrow[$3]!=$0)bad=1
            occid[$3]=$4;occrow[$3]=$0;occmask[$3]=$5
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="precision" {
            if(NF!=8 || $3!~/^[0-5]$/ || $4>3 || $6!="0" || $8!="0")bad=1
            for(j=4;j<=8;j++)if($j!~/^[0-9]+$/)bad=1
            if(($3 in peak) && (peak[$3]!=$4 || high[$3]!=$5 || rgbtotal[$3]!=$7))bad=1
            peak[$3]=$4;high[$3]=$5;rgbtotal[$3]=$7
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="queue" {
            if(NF!=10 || $3!~/^[0-5]$/ || $4!~/^[0-9]+$/ || $5<1 || $6!="0" || $7>$5 || $9+$10>=$5)bad=1
            for(j=5;j<=10;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if(($3==0 || $3==5) ? $8!=0 : $8<1)bad=1
            if(($3 in queueid) && qrow[$3]!=$0)bad=1
            queueid[$3]=$4;qrow[$3]=$0;qcount[$3]=$5;qdrift[$3]=$7
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="movedstream" {
            if(NF!=9 || $3!~/^[0-5]$/ || $4!~/^[0-9]+$/ || $5!="0" || $6<1 || $9!="0")bad=1
            for(j=6;j<=8;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if($3==4 ? ($7!=0 || $8!=0) : ($7<$8 || $8<1))bad=1
            if(($3 in moveid) && (moveid[$3]!=$4 || moveold[$3]!=$6 || movechange[$3]!=$7 || moveedges[$3]!=$8))bad=1
            moveid[$3]=$4;moveold[$3]=$6;movechange[$3]=$7;moveedges[$3]=$8
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="wavestream" {
            if(NF!=7 || $3!~/^[0-5]$/ || $4!~/^[0-9]+$/ || $5!="0" || $6<1 || ($3==4 ? $7!=0 : $7<1))bad=1
            for(j=6;j<=7;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if(($3 in waveid) && (waveid[$3]!=$4 || waveold[$3]!=$6 || waveflat[$3]!=$7))bad=1
            waveid[$3]=$4;waveold[$3]=$6;waveflat[$3]=$7
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="stream" {
            if(NF!=6 || $3!~/^[0-5]$/ || $4!~/^[0-9]+$/ || $5!="0" || $6!~/^[0-9]+$/ || $6<1 || $6>737280)bad=1
            if(($3 in stream) && (stream[$3]!=$4 || opposite[$3]!=$6))bad=1
            stream[$3]=$4;opposite[$3]=$6
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="frames" {
            if(NF!=6 || $3!~/^[0-5]$/ || $4!~/^[0-9]+$/ || $5!="0" || $6!~/^[0-9]+$/ || $6<1 || $6>737280)bad=1
            frames[$3]=$4;stale[$3]=$6
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="pan" {
            if(NF!=8 || $3!~/^[0-2]$/ || $4<1 || $6<1 || $7!="0" || $8!="0")bad=1
            for(j=4;j<=8;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if($3==2 ? $5!=0 : $5<1)bad=1
            pan[$3]=$4
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="refresh" {
            if(NF!=9 || $3!~/^[0-2]$/ || $4!=256 || $5!=128 || $6<1 || $9!="0")bad=1
            for(j=4;j<=9;j++)if($j!~/^[0-9]+$/ || $j>737280)bad=1
            if(($3==1 ? $7<1 : $7!=0) || ($3==2 ? $8<1 : $8!=0))bad=1
            refresh[$3]=$6;delta[$3]=$7+$8
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="wide" {
            if(NF!=10 || $3!=1280 || $4!=576 || $5<=1000 || $5>=737280 || $6<1 || $6>$5 || $7!="0" || $8!="0" || $9>=4*$5 || $10>=4*$5)bad=1
            for(j=3;j<=10;j++)if($j!~/^[0-9]+$/)bad=1
            wide=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="vector" {
            if(NF!=10 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[01]$/ || $8!="0" || $9!="0" || $10!="0")bad=1
            for(j=6;j<=7;j++)if($j!~/^[0-9]+$/ || $j<1 || $j>9216)bad=1
            vector[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="generated" {
            if(NF!=8 || $3!~/^[0-7]$/ || $4!~/^[0-3]$/ || $5!~/^[0-2]$/ || $8!="0")bad=1
            if($6!~/^[0-9]+$/ || $6>9216 || ($5==1 ? $6!=0 : $6<1) || $7!~/^[0-9]+$/ || $7<1 || $7>9216)bad=1
            generated[$3,$4,$5]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="recovery" {
            if(NF!=4 || $3!~/^[0-7]$/ || $4!="0")bad=1
            recovery[$3]=1
        }
        $1=="RAFT_LAYOUT_STAGE" && $2=="geometry" {
            if(NF!=6 || $3!~/^[0-7]$/ || $4<1 || $5<=$4 || $6<1 || $6>9216)bad=1
            shapes[$3]=1
        }
        END {
            if(length(refresh)!=3 || refresh[0]!=refresh[2] || delta[1]!=delta[2])bad=1
            if(length(pan)!=3 || pan[2]!=refresh[0])bad=1
            for(i=0;i<6;i++)if(!(i in frames) || (i>0 && frames[i]+0<=frames[i-1]+0) || stale[i]!=delta[1])bad=1
            for(i=0;i<6;i++)if(!(i in stream) || stream[i]+0!=frames[5]+i+1 || opposite[i]!=delta[1])bad=1
            for(i=0;i<6;i++)if(!(i in waveid) || waveid[i]+0!=stream[5]+i+1)bad=1
            if(waveflat[0]!=waveflat[5] || waveold[0]!=waveflat[0] || waveold[4]!=waveflat[3] || waveold[5]!=waveflat[5])bad=1
            for(i=0;i<6;i++)if(!(i in moveid) || moveid[i]+0!=waveid[5]+i+1)bad=1
            if(movechange[0]!=movechange[5] || moveedges[0]!=moveedges[5] || moveold[0]!=moveold[5])bad=1
            for(i=0;i<6;i++)if(!(i in queueid) || queueid[i]+0!=moveid[5]+i+1)bad=1
            if(qcount[0]!=qcount[5] || qcount[0]!=qcount[2] || qcount[1]!=qcount[3] || qdrift[0]!=qdrift[5] || qcount[4]!=refresh[0])bad=1
            for(i=0;i<6;i++){
                if(!(i in peak) || high[i]>qdrift[i] || rgbtotal[i]<qdrift[i]+high[i] || rgbtotal[i]>3*peak[i]*qdrift[i])bad=1
                if((peak[i]>1)!=(high[i]>0) || (peak[i]>0)!=(qdrift[i]>0))bad=1
            }
            if(peak[0]!=peak[5] || high[0]!=high[5] || rgbtotal[0]!=rgbtotal[5])bad=1
            for(i=0;i<4;i++)if(!(i in occid) || occid[i]+0!=queueid[5]+i+1 || occmask[i]!=occmask[0] || occmask[i]>=qcount[4])bad=1
            for(i=1;i<=2;i++)if(!(i in crossid) || crossid[i]+0!=occid[3]+i+1 || upper[i]+lower[i]+seam[i]!=occmask[0])bad=1
            if(upper[1]!=upper[2] || lower[1]!=lower[2])bad=1
            # Independent pinhole camera ray/box counts, 60 degree FOV, 1280x576.
            split("2660 4484 3616 2660",expectedTide," ")
            for(i=0;i<4;i++)if(!(i in tideid) || tideid[i]+0!=crossid[2]+i+1 || surfaced[i]!=expectedTide[i+1] || surfaced[i]+submerged[i]!=occmask[0])bad=1
            if(tidedelta[0]!=tidedelta[3] || surfaced[2]!=upper[1])bad=1
            for(i=0;i<3;i++)if(!(i in displayrow) || displaycount[i]!=qcount[i==1?0:4])bad=1
            for(i=0;i<3;i++)if(!(i in screenrow) || screenw[i]!=screenw[0] || screenh[i]!=screenh[0])bad=1
            if(screenwater[0]!=screenwater[2])bad=1
            if(!wide)bad=1
            for(i=0;i<8;i++){
                if(!(i in recovery))bad=1
                for(j=0;j<4;j++)for(k=0;k<3;k++)if(!((i,j,0) in models)||!((i,j,1) in models)||!((i,j,0) in coords)||!((i,j,1) in coords)||!((i,j,0) in projected)||!((i,j,1) in projected)||!((i,j,0) in vector)||!((i,j,1) in vector)||!((i,j,k) in mips)||!((i,j,k) in offset)||!((i,j) in motion)||!((i,j,k) in generated)||!(("atlas",i,j,k) in checked)||!(("reference",i,j,k) in checked))bad=1
            }
            for(i=0;i<8;i++)if(!(i in seen)||!(i in biases)||!(i in shapes)||!((i,0) in bands)||!((i,1) in bands))bad=1;exit bad+0}
        ' "$root/markers" || { echo RAFT_LAYOUT_INVALID_READBACK; exit 1; }
        exit 0
    fi
    adb logcat -d -b crash -v raw > "$root/crash.log"
    if grep -Eq 'Fatal signal|FATAL EXCEPTION' "$root/crash.log"; then echo RAFT_LAYOUT_GUEST_CRASH; exit 1; fi
    if grep -qi 'exception' "$root/candle.log"; then echo RAFT_LAYOUT_UNITY_EXCEPTION; exit 1; fi
    if [[ -s "$root/markers" || "$attempt" == 2 ]]; then break; fi
    if ! adb shell pidof "$pkg" >/dev/null; then echo RAFT_LAYOUT_PROCESS_EXIT; exit 1; fi
    echo RAFT_LAYOUT_RESTART_BEFORE_ENGINE
    adb shell am force-stop "$pkg"
done
echo RAFT_LAYOUT_NO_RESULT
exit 1
