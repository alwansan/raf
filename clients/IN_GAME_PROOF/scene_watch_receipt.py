"""Bounded host audit of run/PID-bound runtime scene watch. No visual claims."""
import argparse
import json
import re
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE, RUN

PREFIX="RAFT_PROOF_SCENE_WATCH_"
BOOL=r"(true|false)"
NUM=r"([0-9]{1,10})"
READY=re.compile(PREFIX+r"READY run=([0-9]+-[0-9]+) android="+BOOL+r" vulkan="+BOOL)
FIELDS=(r" target_scenes="+NUM+r" target_active="+BOOL+r" observers="+NUM+
        r" exact="+NUM+r" active="+NUM+r" renderers_enabled="+NUM+r" camera_frames="+NUM)
EVENT=re.compile(PREFIX+r"EVENT run=([0-9]+-[0-9]+) reason=(initial|loaded|unloaded|active) events="+NUM+FIELDS)
SAMPLE=re.compile(PREFIX+r"SAMPLE run=([0-9]+-[0-9]+) samples="+NUM+FIELDS)

def classify(log,run_id,pid_before,pid_after):
    if not RUN.fullmatch(run_id): raise ValueError("scene_watch_run")
    pid_ok=type(pid_before) is int and type(pid_after) is int and pid_before>0 and pid_before==pid_after
    ready=events=samples=bad=wrong=fatal=0
    android=vulkan=False
    peak_scenes=peak_observers=peak_exact=peak_active=peak_enabled=frames=0
    last=None
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not pid_ok or int(m[1])!=pid_before: continue
        msg=m[3].strip()
        if re.search(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b",msg): fatal+=1
        if m[2].strip()!="Unity" or not msg.startswith(PREFIX):continue
        fields=msg.split()
        if len(fields)<2 or fields[1]!="run="+run_id:
            wrong+=1
            continue
        r=READY.fullmatch(msg)
        if r:
            ready+=1
            android=r[2]=="true"
            vulkan=r[3]=="true"
            if ready!=1 or events or samples:bad+=1
            continue
        r=EVENT.fullmatch(msg)
        e=bool(r)
        if not r:r=SAMPLE.fullmatch(msg)
        if not r or ready!=1:
            bad+=1
            continue
        if e:
            _,reason,seq,*tail=r.groups()
            events+=1
            if int(seq)!=events or events>128 or (reason=="initial")!=(events==1):bad+=1
        else:
            _,seq,*tail=r.groups()
            samples+=1
            if int(seq)!=samples or samples>120 or not events:bad+=1
        scenes=int(tail[0]);target_active=tail[1]=="true"
        total,exact,active,enabled,frame=map(int,tail[2:])
        if not (0<=enabled<=active<=exact<=total<=100000 and scenes<=40 and
                (scenes>0 or (total==0 and not target_active)) and frames<=frame<=2147483647):
            bad+=1
            continue
        if not e and frame!=(1 if samples==1 else (samples-1)*120):
            bad+=1
        frames=frame
        peak_scenes=max(peak_scenes,scenes)
        peak_observers=max(peak_observers,total)
        peak_exact=max(peak_exact,exact)
        peak_active=max(peak_active,active)
        peak_enabled=max(peak_enabled,enabled)
        last=dict(target_scenes=scenes,target_active=target_active,observers=total,
                  exact=exact,active=active,renderers_enabled=enabled,camera_frames=frame)
    admitted=bool(pid_ok and ready==1 and events>=1 and last is not None and not (bad or wrong or fatal))
    if not admitted: status="NO_ADMITTED_SCENE_WATCH"
    elif not peak_scenes:status="TARGET_SCENE_NOT_OBSERVED"
    elif peak_scenes!=1 or peak_observers>1:status="TARGET_SCENE_OR_OBSERVER_DUPLICATED"
    elif not peak_exact:status="TARGET_OBSERVER_NOT_OBSERVED"
    elif not peak_active:status="TARGET_OBSERVER_NEVER_ACTIVE"
    elif not peak_enabled:status="TARGET_RENDERER_NEVER_ENABLED"
    else:status="TARGET_RENDERER_ENABLED_OBSERVED"
    return dict(status=status,admitted=admitted,pid_stable=pid_ok,ready_count=ready,
                event_count=events,sample_count=samples,malformed_count=bad,wrong_run_count=wrong,
                fatal_count=fatal,android_observed=admitted and android,
                vulkan_observed=admitted and android and vulkan,
                target_scene_seen=admitted and peak_scenes>0,
                peak_target_scenes=peak_scenes if admitted else None,
                peak_observers=peak_observers if admitted else None,
                peak_exact=peak_exact if admitted else None,
                peak_active=peak_active if admitted else None,
                peak_enabled=peak_enabled if admitted else None,
                game_camera_callback_frames=frames if admitted else None,
                latest=last if admitted else None,
                world_entry_verified=False,actual_gpu_draw_verified=False,
                pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    run_id="123-1"
    def line(self,msg,pid=321,tag="Unity"):
        return f"12-09 12:00:00.001 {pid} 322 I {tag} : {msg}"
    def ready(self,api="true"):
        return self.line(f"{PREFIX}READY run={self.run_id} android=true vulkan={api}")
    def event(self,n=1,reason="initial",scenes=0,active_scene="false",obs=0,exact=0,active=0,enabled=0,frames=0):
        return self.line(f"{PREFIX}EVENT run={self.run_id} reason={reason} events={n} target_scenes={scenes} target_active={active_scene} observers={obs} exact={exact} active={active} renderers_enabled={enabled} camera_frames={frames}")
    def sample(self,n=1,frames=1,scenes=0,obs=0,exact=0,active=0,enabled=0):
        return self.line(f"{PREFIX}SAMPLE run={self.run_id} samples={n} target_scenes={scenes} target_active=false observers={obs} exact={exact} active={active} renderers_enabled={enabled} camera_frames={frames}")
    def result(self,*lines,before=321,after=321):
        return classify("\n".join(lines),self.run_id,before,after)
    def test_startup_not_target(self):
        q=self.result(self.ready(),self.event(),self.sample(),self.sample(2,120))
        self.assertEqual(q["status"],"TARGET_SCENE_NOT_OBSERVED")
        self.assertTrue(q["vulkan_observed"])
        self.assertEqual(q["game_camera_callback_frames"],120)
    def test_loaded_missing_inactive_disabled_enabled(self):
        for obs,exact,active,enabled,status in [(0,0,0,0,"TARGET_OBSERVER_NOT_OBSERVED"),(1,1,0,0,"TARGET_OBSERVER_NEVER_ACTIVE"),(1,1,1,0,"TARGET_RENDERER_NEVER_ENABLED"),(1,1,1,1,"TARGET_RENDERER_ENABLED_OBSERVED"),(2,2,1,1,"TARGET_SCENE_OR_OBSERVER_DUPLICATED")]:
            with self.subTest(status=status):
                q=self.result(self.ready(),self.event(),self.event(2,"loaded",1,"true",obs,exact,active,enabled))
                self.assertEqual(q["status"],status)
                self.assertFalse(q["white_mesh_repair_verified"] or q["pixel_proof"] or q["actual_gpu_draw_verified"])
    def test_no_api_promotion(self):
        self.assertFalse(self.result(self.ready("false"),self.event())["vulkan_observed"])
    def test_unload_keeps_peak(self):
        q=self.result(self.ready(),self.event(),self.event(2,"loaded",1,"true",1,1,1,1),self.event(3,"unloaded"))
        self.assertTrue(q["target_scene_seen"])
        self.assertEqual(q["latest"]["target_scenes"],0)
    def test_wrong_pid(self):
        self.assertFalse(self.result(self.ready(),self.event(),after=322)["admitted"])
    def test_wrong_run(self):
        self.assertFalse(self.result(self.ready(),self.event().replace("run=123-1","run=123-2"))["admitted"])
    def test_wrong_tag(self):
        self.assertFalse(self.result(self.ready(),self.event().replace("I Unity","I Other"))["admitted"])
    def test_prefix_missing(self):
        self.assertFalse(self.result(self.event(),self.sample())["admitted"])
    def test_duplicate_ready(self):
        self.assertFalse(self.result(self.ready(),self.ready(),self.event())["admitted"])
    def test_bad_sequences(self):
        for row in [self.event(2),self.event(1,"loaded"),self.sample(2,120),self.sample(1,2)]:
            self.assertFalse(self.result(self.ready(),row)["admitted"])
    def test_impossible_counts(self):
        for row in [self.event(obs=1),self.event(scenes=1,obs=1,exact=2),self.event(scenes=1,active_scene="true",obs=1,exact=1,enabled=1)]:
            self.assertFalse(self.result(self.ready(),row)["admitted"])
    def test_frame_regression(self):
        self.assertFalse(self.result(self.ready(),self.event(),self.sample(),self.sample(2,120),self.event(2,"active",frames=10))["admitted"])
    def test_fatal(self):
        self.assertFalse(self.result(self.ready(),self.event(),self.line("FATAL EXCEPTION: main",tag="AndroidRuntime"))["admitted"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path)
    p.add_argument("--run-id")
    p.add_argument("--pid-before",type=int)
    p.add_argument("--pid-after",type=int)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__])
        return
    if not (a.log and a.run_id and a.out):
        p.error("--log --run-id --out required")
    q=classify(a.log.read_text(errors="replace"),a.run_id,a.pid_before,a.pid_after)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_SCENE_WATCH "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
