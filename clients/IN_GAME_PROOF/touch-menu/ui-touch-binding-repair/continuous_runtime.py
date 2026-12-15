#!/usr/bin/env python3
"""Private bounded append-only logcat evidence, from before launch to end.

No marker fabrication in the original player. Transport markers are host-issued
shell log messages with their own tag. A continuous stream is not proof of no
Android log loss: strict sequence/PID/prefix/barrier gates still apply.
"""
import argparse
import json
import os
import re
import subprocess
import time
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN,classify as target
from clients.IN_GAME_PROOF.scene_watch_receipt import classify as scene
from clients.IN_GAME_PROOF.menu_route_receipt import guest_receipt

TAG="RaftProofTransport"
PREFIX="RAFT_PROOF_CONTINUOUS_"
BARRIER=re.compile(PREFIX+r" run=([0-9]+-[0-9]+) phase=(BEGIN|POLL|END) seq=([0-9]{1,4})")
PROBE=re.compile(r"RAFT_PROOF_RETENTION_PROBE run=([0-9]+-[0-9]+) state=(EARLY|LATE)")
ADB=["adb","-s","emulator-5554"]
MAX_ROWS=20000
MAX_BYTES=8*1024*1024
MAX_LINE=16384
FATAL=re.compile(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b")
PROOF=("RAFT_PROOF_SCENE_WATCH_","RAFT_PROOF_MENU_ROUTE_","RAFT_PROOF_TARGET_","RAFT_PRIVATE_TOUCH_SAMPLE","RAFT_PROOF_MENU_PROGRESS_","RAFT_PROOF_POINTER_","RAFT_PROOF_RECEIVER_","RAFT_PROOF_INPUT_LINEAGE_","RAFT_PROOF_SOURCE_","RAFT_PROOF_TRAFFIC_","RAFT_PROOF_BINDING_","RAFT_PROOF_ELIGIBILITY_","RAFT_PROOF_PATH_RESOLUTION_","RAFT_PROOF_UI_TOUCH_REPAIR_")

def selected(line):
    m=LINE.fullmatch(line.rstrip("\r\n"))
    if not m:return False
    tag=m[2].strip();msg=m[3].strip()
    return bool(FATAL.search(msg) or (tag=="Unity" and msg.startswith(PROOF)) or
        (tag==TAG and msg.startswith((PREFIX,"RAFT_PROOF_RETENTION_PROBE"))))

def bounded_read(path):
    with path.open("rb") as f: data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise RuntimeError("capture_bound")
    # Ignore only an incomplete last append, never merge or deduplicate records.
    if data and not data.endswith(b"\n"):data=data[:data.rfind(b"\n")+1]
    return data.decode("utf-8",errors="replace")

def barriers(log,run):
    out=[];bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or m[2].strip()!=TAG or not m[3].strip().startswith(PREFIX):continue
        b=BARRIER.fullmatch(m[3].strip())
        if not b or b[1]!=run:bad+=1;continue
        out.append((b[2],int(b[3])))
    return out,bad

def expected_barriers(n,ended):
    # n is latest sequence; BEGIN is always 0.
    if type(n) is not int or not 0<=n<=1000 or (ended and n<1):return None
    return [("BEGIN",0)]+[("POLL",i) for i in range(1,n+(0 if ended else 1))]+([("END",n)] if ended else [])

def barrier_exact(log,run,n,ended=False):
    rows,bad=barriers(log,run)
    return not bad and rows==expected_barriers(n,ended)

def scoped_history(log,pid):
    rows=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or int(m[1])!=pid:continue
        msg=m[3].strip()
        if (m[2].strip()=="Unity" and msg.startswith(PROOF)) or FATAL.search(msg):
            rows.append(line.rstrip("\r\n"))
    return rows

def prefix_exact(early,continuous,pid):
    before=scoped_history(early,pid);all_rows=scoped_history(continuous,pid)
    return bool(before) and all_rows[:len(before)]==before

def read_status(path):
    return json.loads(path.read_text()) if path.is_file() else {}

def write_json(path,q):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(q,sort_keys=True)+"\n")
    tmp.replace(path)

def capture(run,d):
    if not RUN.fullmatch(run):raise RuntimeError("run_identity")
    if os.environ.get("GITHUB_REPOSITORY")!="alwansan/raf" or os.environ.get("GITHUB_REF")!="refs/heads/experiment/raft-in-game-proof":
        raise RuntimeError("scope")
    d.mkdir(mode=0o700)
    log=d/"selected.log";status=d/"capture.json"
    rows=total=0;reason="STREAM_ENDED_WITHOUT_END";end_seen=False
    proc=None
    try:
        with log.open("xb",buffering=0) as out,(d/"adb.stderr").open("xb") as err:
            proc=subprocess.Popen(ADB+["logcat","-v","threadtime"],stdout=subprocess.PIPE,stderr=err)
            while True:
                raw=proc.stdout.readline(MAX_LINE+1)
                if not raw:break
                if len(raw)>MAX_LINE or not raw.endswith(b"\n"):
                    reason="OVERSIZED_OR_PARTIAL_LINE";break
                line=raw.decode("utf-8",errors="replace")
                if not selected(line):continue
                rows+=1;total+=len(raw)
                if rows>MAX_ROWS or total>MAX_BYTES:
                    reason="RETENTION_BOUND_EXCEEDED";break
                out.write(raw)
                m=LINE.fullmatch(line.rstrip("\r\n"))
                if m and m[2].strip()==TAG:
                    b=BARRIER.fullmatch(m[3].strip())
                    if b and b[1]==run and b[2]=="END":
                        end_seen=True;reason="END_MARKER_SEEN";break
    except Exception:
        reason="CAPTURE_EXCEPTION"
    finally:
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
            if proc.stdout:proc.stdout.close()
        write_json(status,dict(run_id=run,status=reason,end_seen=end_seen,selected_rows=rows,selected_bytes=total))
    if not end_seen:raise RuntimeError("capture_not_complete")

def signal(run,d,phase,n):
    if not RUN.fullmatch(run) or phase not in ("BEGIN","POLL","END") or not 0<=n<=1000:
        raise RuntimeError("barrier_identity")
    if phase=="BEGIN" and n!=0:raise RuntimeError("begin_sequence")
    end=time.monotonic()+15
    while not (d/"selected.log").is_file() and time.monotonic()<end:
        time.sleep(.05)
    if not (d/"selected.log").is_file() or (d/"capture.json").exists():raise RuntimeError("stream_not_live")
    text=PREFIX+" run="+run+" phase="+phase+" seq="+str(n)
    r=subprocess.run(ADB+["shell","log","-p","i","-t",TAG,text],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
    if r.returncode:raise RuntimeError("barrier_transport")
    end=time.monotonic()+15
    while time.monotonic()<end:
        log=bounded_read(d/"selected.log")
        if barrier_exact(log,run,n,phase=="END"):
            if phase!="END" and (d/"capture.json").exists():raise RuntimeError("stream_ended_early")
            return
        if (d/"capture.json").exists():raise RuntimeError("barrier_not_observed")
        time.sleep(.05)
    raise RuntimeError("barrier_timeout")

def audit(run,log,early,late,status,n,pid_before,pid_after,build,touched):
    pid_ok=type(pid_before) is int and pid_before>0 and pid_before==pid_after
    end_ok=status.get("run_id")==run and status.get("status")=="END_MARKER_SEEN" and status.get("end_seen") is True
    counts_ok=(status.get("selected_rows")==len(log.splitlines()) and
        status.get("selected_bytes")==len(log.encode("utf-8")) and
        0<len(log.splitlines())<=MAX_ROWS and 0<len(log.encode("utf-8"))<=MAX_BYTES)
    barriers_ok=barrier_exact(log,run,n,True)
    early_exact=pid_ok and prefix_exact(early,log,pid_before)
    stream_watch=scene(log,run,pid_before,pid_after)
    late_watch=scene(late,run,pid_before,pid_after)
    stream_menu=guest_receipt(log,run,pid_before,pid_after,build)
    late_menu=guest_receipt(late,run,pid_before,pid_after,build)
    accepted=bool(pid_ok and end_ok and counts_ok and barriers_ok and
        (not touched or (early_exact and stream_watch["admitted"] and stream_menu["menu_route_ready_admitted"])))
    q=dict(run_id=run,continuous_transport_admitted=accepted,barriers_exact=barriers_ok,barrier_count=n+1,
        capture_complete=end_ok,retention_counts_exact=counts_ok,selected_rows=status.get("selected_rows"),
        selected_bytes=status.get("selected_bytes"),same_pid=pid_ok,pre_touch_prefix_exact=early_exact,
        tap_transport_success=touched,stream_scene_ready_count=stream_watch["ready_count"],
        late_scene_ready_count=late_watch["ready_count"],stream_menu_ready_count=stream_menu["ready_count"],
        late_menu_ready_count=late_menu["ready_count"],
        early_scene_marker_retained_only_in_stream=bool(stream_watch["ready_count"]==1 and late_watch["ready_count"]==0),
        early_menu_marker_retained_only_in_stream=bool(stream_menu["ready_count"]==1 and late_menu["ready_count"]==0),
        stream_scene_watch_admitted=stream_watch["admitted"],late_scene_watch_admitted=late_watch["admitted"],
        stream_menu_admitted=stream_menu["menu_route_ready_admitted"],late_menu_admitted=late_menu["menu_route_ready_admitted"],
        world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)
    return q

class Controls(unittest.TestCase):
    run_id="123-1"
    def line(self,msg,tag="Unity",pid=321):
        return f"12-10 19:00:00.001 {pid} 322 I {tag} : {msg}"
    def barrier(self,phase,n):
        return self.line(PREFIX+" run="+self.run_id+" phase="+phase+" seq="+str(n),TAG,42)
    def early(self):
        return "\n".join([self.line("RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true"),
            self.line("RAFT_PROOF_SCENE_WATCH_EVENT run=123-1 reason=initial events=1 target_scenes=0 target_active=false observers=0 exact=0 active=0 renderers_enabled=0 camera_frames=0"),
            self.line("RAFT_PROOF_MENU_ROUTE_READY run=123-1 original_button=true persistent_receiver=true label_exact=true top_hit_exact=true event_system_ready=true interactable=true input_injected=false")])+"\n"
    def late(self):
        return self.line("RAFT_PROOF_SCENE_WATCH_EVENT run=123-1 reason=loaded events=2 target_scenes=1 target_active=true observers=1 exact=1 active=1 renderers_enabled=1 camera_frames=0")+"\n"
    def args(self):
        early=self.early();late=self.late()
        log=self.barrier("BEGIN",0)+"\n"+early+self.barrier("POLL",1)+"\n"+late+self.barrier("END",2)+"\n"
        build=dict(run_id=self.run_id,status="UNIQUE_SERIALIZED_ROUTE_ANNOTATED",unique_build_route_admitted=True,
            build_marker_count=1,matching_buttons=1,admitted_receivers=1,annotations=1,audit_unavailable_count=0,
            wrong_run_count=0,malformed_count=0)
        return dict(run=self.run_id,log=log,early=early,late=late,n=2,pid_before=321,pid_after=321,build=build,touched=True,
            status=dict(run_id=self.run_id,status="END_MARKER_SEEN",end_seen=True,selected_rows=len(log.splitlines()),selected_bytes=len(log.encode())))
    def test_rollover(self):
        q=audit(**self.args())
        self.assertTrue(q["continuous_transport_admitted"] and q["early_scene_marker_retained_only_in_stream"] and q["early_menu_marker_retained_only_in_stream"])
        self.assertTrue(q["stream_scene_watch_admitted"]);self.assertFalse(q["late_scene_watch_admitted"])
        self.assertFalse(q["world_entry_verified"] or q["white_mesh_repair_verified"])
    def test_missing_prefix(self):
        a=self.args();a["early"]+=self.line("RAFT_PROOF_TARGET_OBSERVER_READY run=123-1")+"\n"
        self.assertFalse(audit(**a)["continuous_transport_admitted"])
        a=self.args();a["early"]=self.late();self.assertFalse(audit(**a)["continuous_transport_admitted"])
    def test_barriers(self):
        a=self.args()
        self.assertTrue(barrier_exact(a["log"],self.run_id,2,True))
        for log in (a["log"].replace("seq=1","seq=2"),a["log"].replace(self.barrier("POLL",1)+"\n",""),a["log"]+self.barrier("END",2)+"\n",a["log"].replace("phase=BEGIN","phase=POLL")):
            self.assertFalse(barrier_exact(log,self.run_id,2,True))
    def test_pid(self):
        a=self.args();a["pid_after"]=999;self.assertFalse(audit(**a)["continuous_transport_admitted"])
    def test_capture_status(self):
        for k,v in (("end_seen",False),("selected_rows",999),("selected_bytes",1),("run_id","123-2"),("status","CAPTURE_EXCEPTION")):
            a=self.args();a["status"][k]=v;self.assertFalse(audit(**a)["continuous_transport_admitted"])
    def test_fatal(self):
        a=self.args();x=self.line("FATAL EXCEPTION: main","AndroidRuntime")+"\n"
        a["log"]=a["log"].replace(self.barrier("END",2),x+self.barrier("END",2))
        a["status"]["selected_rows"]=len(a["log"].splitlines());a["status"]["selected_bytes"]=len(a["log"].encode())
        self.assertFalse(audit(**a)["continuous_transport_admitted"])
    def test_select(self):
        self.assertTrue(all(selected(x) for x in self.early().splitlines()))
        self.assertTrue(selected(self.line("Fatal signal 11","libc")))
        self.assertTrue(selected(self.barrier("BEGIN",0)))
        self.assertFalse(selected(self.line("noise")))
        self.assertFalse(selected(self.line("RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true","Other")))
    def test_progression_retention(self):
        a=self.args()
        p=self.line("RAFT_PROOF_MENU_PROGRESS_READY run=123-1")
        s=self.line("RAFT_PROOF_MENU_PROGRESS_STATE run=123-1 kind=IDLE seq=0")
        self.assertTrue(selected(p) and selected(s))
        self.assertFalse(selected(self.line("RAFT_PROOF_MENU_PROGRESS_READY run=123-1","Other")))
        self.assertEqual(scoped_history(p+"\n"+s+"\n",321),[p,s])
        self.assertTrue(prefix_exact(p+"\n",p+"\n"+s+"\n",321))
        self.assertFalse(prefix_exact(p+"\n",s+"\n",321))
        self.assertFalse(prefix_exact(p+"\n"+s+"\n",s+"\n"+p+"\n",321))
    def test_pointer_retention(self):
        p=self.line("RAFT_PROOF_POINTER_READY run=123-1")
        s=self.line("RAFT_PROOF_POINTER_COMPLETE run=123-1")
        self.assertTrue(selected(p))
        self.assertTrue(selected(s))
        self.assertFalse(selected(self.line("RAFT_PROOF_POINTER_READY run=123-1",TAG,42)))
        self.assertTrue(prefix_exact(p+"\n",p+"\n"+s+"\n",321))
        self.assertFalse(prefix_exact(p+"\n"+s+"\n",s+"\n"+p+"\n",321))
    def test_input_lineage_retention(self):
        for v in ("RAFT_PROOF_INPUT_LINEAGE_STATE run=123-1 stage=PRE_BEGIN",
                  "RAFT_PROOF_INPUT_LINEAGE_UNAVAILABLE run=123-1 stage=PRE_BEGIN"):
            self.assertTrue(selected(self.line(v)))
            self.assertFalse(selected(self.line(v,TAG,42)))
    def test_source_retention(self):
        p=self.line("RAFT_PROOF_SOURCE_READY run=123-1")
        s=self.line("RAFT_PROOF_SOURCE_EDGE mode=MOUSE phase=DOWN hit=true touches=0 frame=10 run=123-1")
        self.assertTrue(selected(p) and selected(s))
        self.assertFalse(selected(self.line("RAFT_PROOF_SOURCE_READY run=123-1",TAG,42)))
        self.assertTrue(prefix_exact(p+"\n",p+"\n"+s+"\n",321))
        self.assertFalse(prefix_exact(p+"\n"+s+"\n",s+"\n"+p+"\n",321))
    def test_path_resolution_retention(self):
        a=self.line("RAFT_PROOF_PATH_RESOLUTION_COMPLETE run=123-1 devices=0")
        b=self.line("RAFT_PROOF_ELIGIBILITY_COMPLETE run=123-1 devices=0")
        self.assertTrue(selected(a))
        self.assertTrue(selected(b))
        self.assertFalse(selected(self.line("RAFT_PROOF_PATH_RESOLUTION_COMPLETE run=123-1 devices=0",TAG,42)))
        self.assertTrue(prefix_exact(b+"\n",b+"\n"+a+"\n",321))
        self.assertFalse(prefix_exact(b+"\n",a+"\n",321))
    def test_eligibility_retention(self):
        a=self.line("RAFT_PROOF_ELIGIBILITY_COMPLETE run=123-1 devices=0")
        b=self.line("RAFT_PROOF_BINDING_COMPLETE run=123-1 devices=0")
        self.assertTrue(selected(a))
        self.assertTrue(selected(b))
        self.assertFalse(selected(self.line("RAFT_PROOF_ELIGIBILITY_COMPLETE run=123-1 devices=0",TAG,42)))
        self.assertTrue(prefix_exact(b+"\n",b+"\n"+a+"\n",321))
        self.assertFalse(prefix_exact(b+"\n",a+"\n",321))
    def test_ui_repair_retention(self):
        row=self.line("RAFT_PROOF_UI_TOUCH_REPAIR_RESULT run=123-1 status=APPLIED applied=true rollback=false ui_actions=2 enabled_actions=2 paired_touch=1")
        self.assertTrue(selected(row))
        self.assertTrue(prefix_exact(row+"\n",row+"\n",321))
        self.assertFalse(selected(self.line("RAFT_PROOF_UI_TOUCH_REPAIR_RESULT run=123-1",TAG,42)))
    def test_binding_retention(self):
        a=self.line("RAFT_PROOF_BINDING_ROUTER run=123-1 seq=1 outcome=SUBSCRIBED phase=UNKNOWN")
        b=self.line("RAFT_PROOF_BINDING_COMPLETE run=123-1 devices=0")
        self.assertTrue(selected(a))
        self.assertTrue(selected(b))
        self.assertFalse(selected(self.line("RAFT_PROOF_BINDING_COMPLETE run=123-1 devices=0",TAG,42)))
        self.assertTrue(prefix_exact(a+"\n",a+"\n"+b+"\n",321))
        self.assertFalse(prefix_exact(a+"\n",b+"\n",321))
    def test_traffic_retention(self):
        a=self.line("RAFT_PROOF_TRAFFIC_SAMPLE run=123-1 stage=IDLE seq=0")
        b=self.line("RAFT_PROOF_TRAFFIC_SAMPLE run=123-1 stage=BASE seq=0")
        self.assertTrue(selected(a))
        self.assertFalse(selected(self.line("RAFT_PROOF_TRAFFIC_SAMPLE run=123-1",TAG,42)))
        self.assertTrue(prefix_exact(a+"\n",a+"\n"+b+"\n",321))
        self.assertFalse(prefix_exact(a+"\n",b+"\n",321))
    def test_receiver_retention(self):
        p=self.line("RAFT_PROOF_RECEIVER_READY run=123-1")
        s=self.line("RAFT_PROOF_RECEIVER_ENTRY run=123-1 count=1 exact_argument=true phase=2")
        self.assertTrue(selected(p) and selected(s))
        self.assertFalse(selected(self.line("RAFT_PROOF_RECEIVER_READY run=123-1",TAG,42)))
        self.assertTrue(prefix_exact(p+"\n",p+"\n"+s+"\n",321))
        self.assertFalse(prefix_exact(p+"\n"+s+"\n",s+"\n"+p+"\n",321))
    def test_prefix_no_dedup(self):
        a=self.args();self.assertFalse(prefix_exact(a["early"],a["early"].splitlines()[0]+"\n"+a["log"],321))
    def test_partial_append(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"log";p.write_bytes(b"whole\npartial")
            self.assertEqual(bounded_read(p),"whole\n")
    def test_no_touch(self):
        a=self.args();a["early"]="";a["touched"]=False;self.assertTrue(audit(**a)["continuous_transport_admitted"])
    def test_wrong_run(self):
        a=self.args();a["log"]=a["log"].replace(self.barrier("POLL",1),self.barrier("POLL",1).replace("123-1","123-2"))
        self.assertFalse(barrier_exact(a["log"],self.run_id,2,True))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("capture","signal","self-test"))
    p.add_argument("--run-id")
    p.add_argument("--dir",type=Path)
    p.add_argument("--phase",choices=("BEGIN","POLL","END"))
    p.add_argument("--seq",type=int)
    a=p.parse_args()
    if a.mode=="self-test":unittest.main(argv=[__file__],verbosity=2);return
    if not a.run_id or not a.dir:p.error("run and private dir required")
    if a.mode=="capture":capture(a.run_id,a.dir)
    else:signal(a.run_id,a.dir,a.phase,a.seq)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("RAFT_CONTINUOUS_FAILURE kind="+(str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__))
        raise SystemExit(1) from None
