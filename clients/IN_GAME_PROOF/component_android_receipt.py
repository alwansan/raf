"""Strict bounded source-free Android Component binding receipt."""
import argparse,json,re,unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.canary_receipt import read,MAX_BYTES

EXPECTED=(
    ("VALID","EXACT"),("WRONG_RECEIVER","LISTENER"),("WRONG_ARGUMENT","ARGUMENT"),
    ("WRONG_TYPE","TYPE"),("WRONG_STORED_TYPE","STORED_TYPE"),("MISSING","LISTENER"),
    ("OFF","STATE"),("DUPLICATE","LISTENER"),("NULL","ARGUMENT"),("MODE","MODE"))
GATES=set("EXACT UNAVAILABLE BUTTON SCENE RECEIVER LISTENER STATE TYPE PERSISTENT_LAYOUT MODE ARGUMENT STORED_TYPE METHOD UNITY_RESOLUTION".split())
ROW=re.compile(r"RAFT_PROOF_COMPONENT_ANDROID run=([0-9]+-[0-9]+) case=([A-Z_]+) gate=([A-Z_]+)")
DONE=re.compile(r"RAFT_PROOF_COMPONENT_ANDROID run=([0-9]+-[0-9]+) complete=true cases=10 zero_calls=(true|false) gles=(true|false)")
TAGS=("Unity","RaftProofComponent")

def classify(log,run,before,after):
    if not RUN.fullmatch(run):raise ValueError("component_run")
    stable=type(before) is int and before>0 and type(after) is int and before==after
    channels={t:dict(rows=[],complete=0,zero_calls=False,gles=False,malformed=0,wrong_run=0) for t in TAGS}
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not stable or int(m[1])!=before:continue
        tag,msg=m[2].strip(),m[3].strip()
        if tag not in channels or not msg.startswith("RAFT_PROOF_COMPONENT_ANDROID "):continue
        c=channels[tag];r=ROW.fullmatch(msg);d=DONE.fullmatch(msg)
        if r:
            if r[1]!=run:c["wrong_run"]+=1
            elif c["complete"] or len(c["rows"])>=len(EXPECTED) or r[2] not in {x[0] for x in EXPECTED} or r[3] not in GATES:c["malformed"]+=1
            else:c["rows"].append([r[2],r[3]])
        elif d:
            if d[1]!=run:c["wrong_run"]+=1
            else:
                c["complete"]+=1
                c["zero_calls"]=d[2]=="true";c["gles"]=d[3]=="true"
        else:c["malformed"]+=1
    for c in channels.values():
        c["admitted"]=bool(stable and c["rows"]==[list(x) for x in EXPECTED] and c["complete"]==1
                           and c["zero_calls"] and c["gles"] and not c["malformed"] and not c["wrong_run"])
    return dict(pid_stable=stable,channels=channels,admitted=all(c["admitted"] for c in channels.values()),
                fixture_only=True,original_game=False,event_invoked=False,pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    def logs(self,run="1-1",pid=123,zero="true",gles="true"):
        return "\n".join("12-10 00:00:00.001 %d 124 I %s : RAFT_PROOF_COMPONENT_ANDROID run=%s %s"%(pid,tag,run,msg)
            for tag in TAGS for msg in ["case="+case+" gate="+gate for case,gate in EXPECTED]+["complete=true cases=10 zero_calls="+zero+" gles="+gles])
    def test_exact(self):self.assertTrue(classify(self.logs(),"1-1",123,123)["admitted"])
    def test_missing(self):self.assertFalse(classify("\n".join(self.logs().splitlines()[1:]),"1-1",123,123)["admitted"])
    def test_wrong_gate(self):self.assertFalse(classify(self.logs().replace("gate=EXACT","gate=UNAVAILABLE"),"1-1",123,123)["admitted"])
    def test_duplicate(self):self.assertFalse(classify(self.logs()+"\n"+self.logs(),"1-1",123,123)["admitted"])
    def test_wrong_run(self):self.assertFalse(classify(self.logs(run="1-2"),"1-1",123,123)["admitted"])
    def test_wrong_pid(self):self.assertFalse(classify(self.logs(pid=124),"1-1",123,123)["admitted"])
    def test_unstable(self):self.assertFalse(classify(self.logs(),"1-1",123,124)["admitted"])
    def test_wrong_api_or_calls(self):
        for log in (self.logs(zero="false"),self.logs(gles="false")):
            self.assertFalse(classify(log,"1-1",123,123)["admitted"])
    def test_malformed(self):
        log=self.logs().replace("case=VALID","case=PRIVATE_IDENTIFIER")
        q=classify(log,"1-1",123,123)
        self.assertFalse(q["admitted"]);self.assertNotIn("PRIVATE_IDENTIFIER",json.dumps(q))
    def test_after_complete(self):self.assertFalse(classify(self.logs()+"\n"+self.logs().splitlines()[0],"1-1",123,123)["admitted"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--stream",type=Path);p.add_argument("--snapshot",type=Path);p.add_argument("--run-id")
    p.add_argument("--pid-before",type=int);p.add_argument("--pid-after",type=int);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not(a.stream and a.snapshot and a.run_id and a.out):p.error("missing input")
    q=dict(run_id=a.run_id,fixture_only=True,original_game=False)
    for name,path in (("continuous",a.stream),("late_snapshot",a.snapshot)):
        raw=read(path,MAX_BYTES);over=len(raw)>MAX_BYTES
        q[name]=classify("" if over else raw.decode("utf8","replace"),a.run_id,a.pid_before,a.pid_after)
        q[name]["oversize"]=over
    q["admitted"]=all(q[k]["admitted"] and not q[k]["oversize"] for k in ("continuous","late_snapshot"))
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_COMPONENT_ANDROID "+json.dumps(q,sort_keys=True))
    if not q["admitted"]:raise SystemExit(1)
if __name__=="__main__":main()
