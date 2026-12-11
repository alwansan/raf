#!/usr/bin/env python3
"""Read-only same-finger pointer cache audit; not actual click invocation proof."""
import argparse
import json
import re
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN

PREFIX="RAFT_PROOF_POINTER_"
STAGES=("PRE_BEGIN","POST_BEGIN","PRE_END","POST_END")
FIELDS=("input_override","cache","present","left","eligible","dragging","press_exact","raw_exact","hit_exact","enter_exact","drag_target")
STATE=re.compile(PREFIX+r"STATE run=([0-9]+-[0-9]+) stage=("+"|".join(STAGES)+r") module=(STANDALONE|TOUCH|OTHER)"+"".join(" "+k+r"=(true|false)" for k in FIELDS))
FATAL=re.compile(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b")

def classify(log,run,before,after):
    if not RUN.fullmatch(run):raise ValueError("run_identity")
    stable=type(before) is int and before>0 and type(after) is int and before==after
    ready=complete=bad=wrong=unavailable=fatal=0
    states=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not stable or int(m[1])!=before:continue
        v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if m[2].strip()!="Unity" or not v.startswith(PREFIX):continue
        parts=v.split()
        if len(parts)<2 or parts[1]!="run="+run:wrong+=1;continue
        if v==PREFIX+"READY run="+run:
            ready+=1
            if ready!=1 or states or complete:bad+=1
        elif v==PREFIX+"UNAVAILABLE run="+run:unavailable+=1
        elif v==PREFIX+"COMPLETE run="+run:
            complete+=1
            if ready!=1 or len(states)!=4 or complete!=1:bad+=1
        else:
            x=STATE.fullmatch(v)
            if not x or ready!=1 or complete or len(states)>=4 or x[2]!=STAGES[len(states)]:
                bad+=1;continue
            q=dict(stage=x[2],module=x[3])
            q.update(zip(FIELDS,(v=="true" for v in x.groups()[3:])))
            if ((q["present"] and not q["cache"]) or
                (not q["present"] and any(q[k] for k in FIELDS[3:])) or
                (q["module"]=="OTHER" and q["cache"]) or
                (states and q["module"]!=states[0]["module"]) or
                (states and q["input_override"]!=states[0]["input_override"])):
                bad+=1;continue
            states.append(q)
    admitted=bool(stable and ready==complete==1 and len(states)==4 and not(bad or wrong or unavailable or fatal))
    cached=admitted and all(q["cache"] for q in states)
    pressed=bool(cached and states[1]["present"] and states[1]["press_exact"])
    # Cache state is not execution of Button.OnPointerClick or the receiver.
    eligible=bool(cached and all(states[2][k] for k in ("present","left","eligible","press_exact","hit_exact")) and not states[2]["dragging"])
    released=bool(cached and not states[3]["present"])
    if not admitted:status="NO_ADMITTED_POINTER_SEQUENCE"
    elif not cached:status="POINTER_CACHE_UNSUPPORTED_OR_UNAVAILABLE"
    elif not pressed:status="NO_EXACT_PRESS_AFTER_BEGIN"
    elif not eligible:status="PRE_RELEASE_CLICK_CONDITIONS_NOT_OBSERVED"
    elif not released:status="EXACT_PRESS_ELIGIBLE_CACHE_NOT_REMOVED"
    else:status="EXACT_PRESS_ELIGIBLE_BEFORE_RELEASE_CACHE_REMOVED"
    return dict(run_id=run,status=status,admitted=admitted,pid_stable=stable,
        ready_count=ready,complete_count=complete,malformed_count=bad,wrong_run_count=wrong,
        unavailable_count=unavailable,fatal_count=fatal,states=states if admitted else [],
        cache_available=bool(cached),exact_press_after_begin=pressed,
        pre_release_click_conditions_observed=eligible,cache_removed_after_release=released,
        click_dispatch_verified=False,original_menu_handler_executed=False,world_entry_verified=False,
        actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    def line(self,v,pid=321,tag="Unity"):
        return f"12-11 00:00:00.001 {pid} 322 I {tag} : "+PREFIX+v+"\n"
    def state(self,stage,**over):
        q={k:False for k in FIELDS};q["cache"]=True
        if stage in ("POST_BEGIN","PRE_END"):
            for k in ("present","left","eligible","press_exact","raw_exact","hit_exact","enter_exact"):q[k]=True
        module=over.pop("module","STANDALONE");q.update(over)
        return self.line("STATE run=123-1 stage="+stage+" module="+module+" "+" ".join(k+"="+str(q[k]).lower() for k in FIELDS))
    def seq(self,states=None):
        return self.line("READY run=123-1")+"".join(states if states is not None else [self.state(s) for s in STAGES])+self.line("COMPLETE run=123-1")
    def audit(self,v,after=321):return classify(v,"123-1",321,after)
    def test_positive(self):
        q=self.audit(self.seq());self.assertEqual(q["status"],"EXACT_PRESS_ELIGIBLE_BEFORE_RELEASE_CACHE_REMOVED")
        self.assertFalse(q["click_dispatch_verified"] or q["original_menu_handler_executed"])
    def test_no_press(self):
        v=[self.state(s,press_exact=False) for s in STAGES]
        self.assertEqual(self.audit(self.seq(v))["status"],"NO_EXACT_PRESS_AFTER_BEGIN")
    def test_ineligible(self):
        v=[self.state(s,eligible=False) for s in STAGES]
        self.assertEqual(self.audit(self.seq(v))["status"],"PRE_RELEASE_CLICK_CONDITIONS_NOT_OBSERVED")
    def test_drag(self):
        v=[self.state(s,dragging=True) if s=="PRE_END" else self.state(s) for s in STAGES]
        self.assertEqual(self.audit(self.seq(v))["status"],"PRE_RELEASE_CLICK_CONDITIONS_NOT_OBSERVED")
    def test_release_retained(self):
        v=[self.state(s,present=True) if s=="POST_END" else self.state(s) for s in STAGES]
        self.assertEqual(self.audit(self.seq(v))["status"],"EXACT_PRESS_ELIGIBLE_CACHE_NOT_REMOVED")
    def test_unsupported(self):
        v=[self.state(s,module="OTHER",**{k:False for k in FIELDS}) for s in STAGES]
        self.assertEqual(self.audit(self.seq(v))["status"],"POINTER_CACHE_UNSUPPORTED_OR_UNAVAILABLE")
    def test_order(self):
        self.assertFalse(self.audit(self.seq([self.state(s) for s in reversed(STAGES)]))["admitted"])
    def test_impossible(self):
        v=[self.state(s,cache=False) for s in STAGES]
        self.assertFalse(self.audit(self.seq(v))["admitted"])
    def test_changed_module(self):
        v=[self.state(s,module="TOUCH" if s=="PRE_END" else "STANDALONE") for s in STAGES]
        self.assertFalse(self.audit(self.seq(v))["admitted"])
    def test_wrong_run_pid(self):
        self.assertFalse(self.audit(self.seq().replace("123-1","123-2"))["admitted"])
        self.assertFalse(self.audit(self.seq(),after=322)["admitted"])
    def test_duplicate(self):
        self.assertFalse(self.audit(self.seq()+self.line("COMPLETE run=123-1"))["admitted"])
    def test_missing_and_fatal(self):
        self.assertFalse(self.audit(self.seq().replace("RAFT_PROOF_POINTER_COMPLETE run=123-1",""))["admitted"])
        self.assertFalse(self.audit(self.seq()+self.line("UNAVAILABLE run=123-1"))["admitted"])
        self.assertFalse(self.audit(self.seq()+"12-11 00:00:00.001 321 322 E AndroidRuntime : FATAL EXCEPTION: main\n")["admitted"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path);p.add_argument("--run-id");p.add_argument("--pid-before",type=int);p.add_argument("--pid-after",type=int);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not(a.log and a.run_id and a.out):p.error("log/run/out required")
    q=classify(a.log.read_text(errors="replace"),a.run_id,a.pid_before,a.pid_after)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_POINTER_DISPATCH "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
