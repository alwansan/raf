"""Bounded authored Android canary observation, never original game evidence."""
import argparse, collections, json, re, unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.scene_watch_receipt import classify as watch
STAGES=("SUBSYSTEM","LOGGER_ATTEMPTED","BEFORE_SCENE","AFTER_SCENE","COMPONENT_START","FIVE_SECONDS")
MARKER=re.compile(r"RAFT_PROOF_CANARY run=([0-9]+-[0-9]+) stage=([A-Z_]+)")
MAX_BYTES=32*1024*1024
def classify(log,run,before,after):
    if not RUN.fullmatch(run):raise ValueError("canary_run")
    stable=type(before) is int and before>0 and before==after and type(after) is int
    channels={k:[] for k in ("Unity","RaftProofCanary")}
    bad=wrong=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not stable or int(m[1])!=before:continue
        tag,msg=m[2].strip(),m[3].strip()
        if tag not in channels or not msg.startswith("RAFT_PROOF_CANARY "):continue
        q=MARKER.fullmatch(msg)
        if not q or q[2] not in STAGES:bad+=1
        elif q[1]!=run:wrong+=1
        elif len(channels[tag])>=len(STAGES):bad+=1
        else:channels[tag].append(q[2])
    # AfterSceneLoad and Start order can differ; report each without
    # inferring a particular order between them.
    def exact(a):
        return len(a)==len(STAGES) and set(a)==set(STAGES) and a[:3]==list(STAGES[:3]) and a[-1]==STAGES[-1]
    w=watch(log,run,before,after)
    good=stable and not bad and not wrong
    return dict(pid_stable=stable,unity_stages=channels["Unity"],native_stages=channels["RaftProofCanary"],
                unity_lifecycle_admitted=bool(good and exact(channels["Unity"])),
                native_lifecycle_admitted=bool(good and exact(channels["RaftProofCanary"])),
                malformed=bad,wrong_run=wrong,scene_watch=w,
                fixture_only=True,original_game=False,pixel_proof=False,white_mesh_repair_verified=False)
def startup_receipt(raw,run):
    result=dict(logger_ready=False,owner_watch_marker=False,owner_canary_stage=False,
                single_session=False,invalid_rows=0)
    if not raw or len(raw)>262144:return result
    sessions=set();rows=0
    for line in raw.splitlines():
        try:q=json.loads(line)
        except (UnicodeError,ValueError):result["invalid_rows"]+=1;continue
        if not isinstance(q,dict):result["invalid_rows"]+=1;continue
        if q.get("area")=="logging" and q.get("operation")=="queue_overflow":continue
        sid,area,op,detail=(q.get(k) for k in ("session","area","operation","detail"))
        if not all(isinstance(x,str) for x in (sid,area,op,detail)):
            result["invalid_rows"]+=1;continue
        sessions.add(sid);rows+=1
        if area=="startup" and op=="logger.ready" and "; package=com.alwansan.raft.proofcanary; " in detail:result["logger_ready"]=True
        if area=="unity" and op=="Log":
            first=detail.split("\n",1)[0]
            if first in ("RAFT_PROOF_SCENE_WATCH_READY run="+run+" android=true vulkan=true",
                         "RAFT_PROOF_SCENE_WATCH_READY run="+run+" android=true vulkan=false"):result["owner_watch_marker"]=True
            if first=="RAFT_PROOF_CANARY run="+run+" stage=FIVE_SECONDS":result["owner_canary_stage"]=True
    result["single_session"]=len(sessions)==1 and rows>0
    return result
def read(path,limit):
    with path.open("rb") as f:return f.read(limit+1)
class Controls(unittest.TestCase):
    run_id="123-1"
    def logs(self,tag="Unity",run="123-1",pid=321):
        return "\n".join("12-09 12:00:00.000 %d 322 I %s : RAFT_PROOF_CANARY run=%s stage=%s"%(pid,tag,run,s) for s in STAGES)
    def test_exact(self):
        q=classify(self.logs()+"\n"+self.logs("RaftProofCanary"),self.run_id,321,321)
        self.assertTrue(q["unity_lifecycle_admitted"] and q["native_lifecycle_admitted"])
        self.assertFalse(q["original_game"] or q["pixel_proof"])
    def test_wrong(self):
        for s,b,a in [(self.logs(run="123-2"),321,321),(self.logs(pid=322),321,321),(self.logs(),321,322),(self.logs()+"\n"+self.logs(),321,321)]:
            self.assertFalse(classify(s,self.run_id,b,a)["unity_lifecycle_admitted"])
    def test_empty(self):
        self.assertFalse(classify("",self.run_id,321,321)["native_lifecycle_admitted"])
    def test_logger(self):
        def row(a,o,d):
            return json.dumps(dict(session="authored",area=a,operation=o,detail=d))
        raw=("\n".join([row("startup","logger.ready","version=x; package=com.alwansan.raft.proofcanary; gpu=private"),
             row("unity","Log","RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true\nsecret"),
             row("unity","Log","RAFT_PROOF_CANARY run=123-1 stage=FIVE_SECONDS")])+"\n").encode()
        q=startup_receipt(raw,self.run_id)
        self.assertTrue(q["logger_ready"] and q["owner_watch_marker"] and q["owner_canary_stage"] and q["single_session"])
        self.assertNotIn("secret",json.dumps(q))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--stream",type=Path);p.add_argument("--snapshot",type=Path);p.add_argument("--startup",type=Path)
    p.add_argument("--run-id");p.add_argument("--pid-before",type=int);p.add_argument("--pid-after",type=int)
    p.add_argument("--out",type=Path);a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not(a.stream and a.snapshot and a.startup and a.run_id and a.out):p.error("missing input")
    q=dict(fixture_only=True,original_game=False,run_id=a.run_id)
    for name,path in (("continuous",a.stream),("late_snapshot",a.snapshot)):
        raw=read(path,MAX_BYTES);oversize=len(raw)>MAX_BYTES
        q[name]=classify("" if oversize else raw.decode("utf8","replace"),a.run_id,a.pid_before,a.pid_after)
        q[name]["oversize"]=oversize
    q["owner_startup"]=startup_receipt(read(a.startup,262144),a.run_id)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_ANDROID_CANARY "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
