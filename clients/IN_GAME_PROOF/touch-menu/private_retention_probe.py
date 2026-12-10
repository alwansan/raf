#!/usr/bin/env python3
"""Source-free Android log retention control. No Unity/game/coordinates/input."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from continuous_runtime import ADB,TAG,PROBE,LINE,RUN,signal,barrier_exact,bounded_read

def adb(*args,timeout=20):
    p=subprocess.run(ADB+list(args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode:raise RuntimeError("adb_failed")
    return p.stdout.decode("utf-8",errors="replace")

def probe_rows(log,run):
    rows=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or m[2].strip()!=TAG:continue
        v=m[3].strip()
        if not v.startswith("RAFT_PROOF_RETENTION_PROBE"):continue
        b=PROBE.fullmatch(v)
        if not b or b[1]!=run:raise RuntimeError("malformed_probe")
        rows.append(b[2])
    return rows

def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    if not RUN.fullmatch(run):raise RuntimeError("run_identity")
    if os.environ.get("GITHUB_REPOSITORY")!="alwansan/raf" or os.environ.get("GITHUB_REF")!="refs/heads/experiment/raft-in-game-proof":
        raise RuntimeError("scope")
    root=Path(os.environ["RUNNER_TEMP"])/"retention-private"
    d=root/"stream";safe=Path(os.environ["RUNNER_TEMP"])/"retention-safe"
    assert adb("shell","getprop","ro.build.version.sdk").strip()=="30"
    assert adb("shell","getprop","ro.product.cpu.abi").strip()=="x86_64"
    assert adb("shell","id","-u").strip()=="2000"
    adb("logcat","-c")
    cmd=[sys.executable,str(Path(__file__).with_name("continuous_runtime.py")),"capture","--run-id",run,"--dir",str(d)]
    with (root/"collector.log").open("wb") as f:
        p=subprocess.Popen(cmd,stdout=f,stderr=f)
        try:
            signal(run,d,"BEGIN",0)
            adb("shell","log","-p","i","-t",TAG,"RAFT_PROOF_RETENTION_PROBE run="+run+" state=EARLY")
            signal(run,d,"POLL",1)
            early=adb("logcat","-d","-v","threadtime")
            assert probe_rows(early,run)==["EARLY"]
            assert probe_rows(bounded_read(d/"selected.log"),run)==["EARLY"]
            # Finite harmless noise, local disposable emulator only. No changing
            # ring size or clearing once the observation begins.
            batches=0;seq=1;evicted=False
            noise="X"*1800
            for i in range(12):
                adb("shell","i=0; while [ \"$i\" -lt 512 ]; do log -p i -t RaftRetentionNoise "+noise+"; i=$((i+1)); done",timeout=75)
                batches+=1;seq+=1
                signal(run,d,"POLL",seq)
                snap=adb("logcat","-d","-v","threadtime",timeout=20)
                rows=probe_rows(snap,run)
                if rows==[]:
                    evicted=True;break
                if rows!=["EARLY"]:raise RuntimeError("unexpected_snapshot")
            if not evicted:raise RuntimeError("rollover_not_observed")
            adb("shell","log","-p","i","-t",TAG,"RAFT_PROOF_RETENTION_PROBE run="+run+" state=LATE")
            seq+=1;signal(run,d,"POLL",seq)
            late=adb("logcat","-d","-v","threadtime")
            assert probe_rows(late,run)==["LATE"]
            seq+=1;signal(run,d,"END",seq)
            assert p.wait(timeout=20)==0
            full=bounded_read(d/"selected.log")
            status=json.loads((d/"capture.json").read_text())
            assert barrier_exact(full,run,seq,True)
            assert probe_rows(full,run)==["EARLY","LATE"]
            assert status["run_id"]==run and status["end_seen"] and status["status"]=="END_MARKER_SEEN"
            assert status["selected_rows"]==len(full.splitlines()) and status["selected_bytes"]==len(full.encode())
            q=dict(run_id=run,fixture_only=True,api=30,guest_abi="x86_64",shell_uid=2000,
                early_snapshot_exact=True,late_snapshot_lost_early=True,late_snapshot_late_exact=True,
                continuous_early_late_exact=True,barriers_exact=True,barrier_count=seq+1,noise_batches=batches,
                noise_messages=batches*512,capture_complete=True,selected_rows=status["selected_rows"],
                selected_bytes=status["selected_bytes"],logcat_configuration_changed=False,
                unity_game_evidence=False,original_game=False,input_injected=False,world_entry_verified=False,white_mesh_repair_verified=False)
            (safe/"retention.json").write_text(json.dumps(q,sort_keys=True)+"\n")
            print("RAFT_RETENTION_PROBE_PASS "+json.dumps(q,sort_keys=True))
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("RAFT_RETENTION_PROBE_FAILURE kind="+(str(e) if isinstance(e,RuntimeError) and str(e).isidentifier() else type(e).__name__))
        raise SystemExit(1) from None
