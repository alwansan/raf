#!/usr/bin/env python3
"""Strict aggregate audit of passive menu progression, not handler or GPU proof."""
import argparse
import json
import re
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
P="RAFT_PROOF_MENU_PROGRESS_"
BOOL=r"(true|false)"
NUM=r"([0-9]{1,4})"
READY=re.compile(P+r"READY run=([0-9]+-[0-9]+)")
UNAVAILABLE=re.compile(P+r"UNAVAILABLE run=([0-9]+-[0-9]+)")
INPUT=re.compile(P+r"INPUT run=([0-9]+-[0-9]+) phase=(BEGAN|ENDED|CANCELED|OTHER) exact_hit="+BOOL+r" began="+NUM+r" ended="+NUM+r" canceled="+NUM+r" other="+NUM)
FIELDS=("menu_loaded","menu_active","route_alive","route_active","route_interactable","argument_alive","argument_active","receiver_active")
COUNTS=("selectable","buttons","input_fields","added","removed")
STATE=re.compile(P+r"STATE run=([0-9]+-[0-9]+) kind=(IDLE|BASE|AFTER) seq="+NUM+
                 "".join(" "+k+"="+BOOL for k in FIELDS)+"".join(" "+k+"="+NUM for k in COUNTS))
FATAL=re.compile(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b")

def state_valid(v):
    return ((not v["menu_active"] or v["menu_loaded"]) and
            (not v["route_active"] or v["route_alive"]) and
            (not v["route_interactable"] or v["route_active"]) and
            (not v["argument_active"] or v["argument_alive"]) and
            v["buttons"]+v["input_fields"]<=v["selectable"]<=2048 and
            v["added"]<=2048 and v["removed"]<=2048)

def classify(log,run,pid_before,pid_after):
    if not RUN.fullmatch(run):raise ValueError("run_identity")
    pid_ok=type(pid_before) is int and pid_before>0 and type(pid_after) is int and pid_before==pid_after
    ready=idle=bad=wrong=fatal=unavailable=0
    base=None;after=[];inputs=[];last_idle=None
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not pid_ok or int(m[1])!=pid_before:continue
        tag=m[2].strip();v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if tag!="Unity" or not v.startswith(P):continue
        if len(v.split())<2 or v.split()[1]!="run="+run:wrong+=1;continue
        if READY.fullmatch(v):
            ready+=1
            if ready!=1 or idle or base or inputs or after:bad+=1
            continue
        if UNAVAILABLE.fullmatch(v):unavailable+=1;continue
        if ready!=1:bad+=1;continue
        r=INPUT.fullmatch(v)
        if r:
            _,phase,hit,b,e,c,o=r.groups()
            counts=tuple(map(int,(b,e,c,o)))
            # Unexpected multitouch or unmatched finger is deliberately rejected.
            if phase=="BEGAN" and base is not None and not inputs and counts==(1,0,0,0):
                inputs.append((phase,hit=="true"))
            elif phase in ("ENDED","CANCELED") and len(inputs)==1 and inputs[0][0]=="BEGAN" and counts==((1,1,0,0) if phase=="ENDED" else (1,0,1,0)):
                inputs.append((phase,hit=="true"))
            else:bad+=1
            continue
        r=STATE.fullmatch(v)
        if not r:bad+=1;continue
        _,kind,seq,*values=r.groups()
        seq=int(seq)
        q=dict(zip(FIELDS,(x=="true" for x in values[:len(FIELDS)])))
        q.update(zip(COUNTS,map(int,values[len(FIELDS):])))
        if not state_valid(q):bad+=1;continue
        if kind=="IDLE" and seq==0 and not base and not inputs and not after and not q["added"] and not q["removed"]:
            idle+=1
            if idle>211:bad+=1
            last_idle=q
        elif kind=="BASE" and seq==0 and base is None and not inputs and not after and not q["added"] and not q["removed"]:
            base=q
        elif kind=="AFTER" and base is not None and len(inputs)==2 and seq==len(after)+1 and seq<=6 and q["removed"]<=base["selectable"] and q["added"]<=q["selectable"] and base["selectable"]-q["removed"]+q["added"]==q["selectable"]:
            after.append(q)
        else:bad+=1
    admitted=bool(pid_ok and ready==1 and not(bad or wrong or fatal or unavailable) and (idle or base))
    began=admitted and len(inputs)>=1
    ended=admitted and len(inputs)==2 and inputs[1][0]=="ENDED"
    canceled=admitted and len(inputs)==2 and inputs[1][0]=="CANCELED"
    hit_began=bool(began and inputs[0][1])
    hit_ended=bool(ended and inputs[1][1])
    changed=bool(admitted and base and any(q!=base for q in after))
    argument_activated=bool(admitted and base and not base["argument_active"] and any(q["argument_active"] for q in after))
    selectable_changed=bool(admitted and any(q["added"] or q["removed"] for q in after))
    scene_changed=bool(admitted and base and any(q["menu_loaded"]!=base["menu_loaded"] or q["menu_active"]!=base["menu_active"] for q in after))
    if not admitted:status="NO_ADMITTED_MENU_PROGRESSION"
    elif not began:status="NO_UNITY_TOUCH_BEGIN_OBSERVED"
    elif canceled:status="UNITY_TOUCH_CANCELED"
    elif not ended:status="NO_UNITY_TOUCH_END_OBSERVED"
    elif not(hit_began and hit_ended):status="UNITY_TOUCH_PHASES_WITHOUT_BOTH_EXACT_HITS"
    elif not after:status="NO_POST_TOUCH_UI_STATE"
    elif changed:status="EXACT_TOUCH_PHASES_AND_UI_STATE_CHANGE"
    else:status="EXACT_TOUCH_PHASES_NO_OBSERVED_UI_STATE_CHANGE"
    return dict(run_id=run,status=status,admitted=admitted,pid_stable=pid_ok,ready_count=ready,idle_samples=idle,
                malformed_count=bad,wrong_run_count=wrong,fatal_count=fatal,unavailable_count=unavailable,
                unity_touch_began=bool(began),unity_touch_ended=bool(ended),unity_touch_canceled=bool(canceled),
                began_exact_hit=hit_began,ended_exact_hit=hit_ended,after_samples=len(after) if admitted else 0,
                baseline=base if admitted else None,last_idle=last_idle if admitted else None,
                after=after if admitted else [],ui_state_changed=changed,argument_activated=argument_activated,
                selectable_set_changed=selectable_changed,menu_scene_state_changed=scene_changed,
                original_menu_handler_executed=False,world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    run_id="123-1"
    def line(self,v,pid=321,tag="Unity"):
        return f"12-10 22:00:00.001 {pid} 322 I {tag} : "+P+v+"\n"
    def ready(self):return self.line("READY run=123-1")
    def state(self,kind="BASE",seq=0,argument=False,n=1,add=0,remove=0):
        return self.line(f"STATE run=123-1 kind={kind} seq={seq} menu_loaded=true menu_active=true route_alive=true route_active=true route_interactable=true argument_alive=true argument_active={'true' if argument else 'false'} receiver_active=true selectable={n} buttons={n} input_fields=0 added={add} removed={remove}")
    def phase(self,phase,hit=True):
        b,e,c,o={"BEGAN":(1,0,0,0),"ENDED":(1,1,0,0),"CANCELED":(1,0,1,0),"OTHER":(1,1,0,1)}[phase]
        return self.line(f"INPUT run=123-1 phase={phase} exact_hit={'true' if hit else 'false'} began={b} ended={e} canceled={c} other={o}")
    def complete(self):
        return self.ready()+self.state("IDLE")+self.state()+self.phase("BEGAN")+self.phase("ENDED")
    def audit(self,log,pid=321,after=321):return classify(log,self.run_id,pid,after)
    def test_activation(self):
        q=self.audit(self.complete()+self.state("AFTER",1,True,3,2))
        self.assertEqual(q["status"],"EXACT_TOUCH_PHASES_AND_UI_STATE_CHANGE")
        self.assertTrue(q["argument_activated"] and q["selectable_set_changed"])
        self.assertFalse(q["original_menu_handler_executed"] or q["white_mesh_repair_verified"])
    def test_unchanged(self):
        q=self.audit(self.complete()+self.state("AFTER",1))
        self.assertEqual(q["status"],"EXACT_TOUCH_PHASES_NO_OBSERVED_UI_STATE_CHANGE")
    def test_no_touch(self):
        self.assertEqual(self.audit(self.ready()+self.state("IDLE"))["status"],"NO_UNITY_TOUCH_BEGIN_OBSERVED")
    def test_no_end(self):
        self.assertEqual(self.audit(self.ready()+self.state()+self.phase("BEGAN"))["status"],"NO_UNITY_TOUCH_END_OBSERVED")
    def test_canceled(self):
        q=self.audit(self.ready()+self.state()+self.phase("BEGAN")+self.phase("CANCELED",False))
        self.assertEqual(q["status"],"UNITY_TOUCH_CANCELED")
    def test_hit(self):
        q=self.audit(self.ready()+self.state()+self.phase("BEGAN",False)+self.phase("ENDED")+self.state("AFTER",1))
        self.assertEqual(q["status"],"UNITY_TOUCH_PHASES_WITHOUT_BOTH_EXACT_HITS")
    def test_sequence(self):
        for v in (self.complete()+self.state("AFTER",2),self.complete()+self.phase("BEGAN"),self.ready()+self.phase("ENDED"),self.complete()+self.state("AFTER",1)+self.state("AFTER",1)):
            self.assertFalse(self.audit(v)["admitted"])
    def test_counts(self):
        self.assertFalse(self.audit(self.complete()+self.state("AFTER",1,True,3,1))["admitted"])
        self.assertFalse(self.audit(self.complete()+self.state("AFTER",1,True,2049,2048))["admitted"])
    def test_unavailable_wrong_run_pid(self):
        v=self.complete()+self.state("AFTER",1)
        self.assertFalse(self.audit(v+self.line("UNAVAILABLE run=123-1"))["admitted"])
        self.assertFalse(self.audit(v+self.line("READY run=123-2"))["admitted"])
        self.assertFalse(self.audit(v,after=999)["admitted"])
    def test_missing_ready_and_malformed(self):
        self.assertFalse(self.audit(self.state("IDLE"))["admitted"])
        self.assertFalse(self.audit(self.complete()+self.line("STATE run=123-1 invalid"))["admitted"])
    def test_duplicate_ready(self):
        self.assertFalse(self.audit(self.ready()+self.complete())["admitted"])
    def test_fatal(self):
        self.assertFalse(self.audit(self.complete()+"12-10 22:00:00.001 321 322 E AndroidRuntime : FATAL EXCEPTION: main\n")["admitted"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path)
    p.add_argument("--run-id")
    p.add_argument("--pid-before",type=int)
    p.add_argument("--pid-after",type=int)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not (a.log and a.out and a.run_id):p.error("log/out/run required")
    q=classify(a.log.read_text(errors="replace"),a.run_id,a.pid_before,a.pid_after)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_MENU_PROGRESSION "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
