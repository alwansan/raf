#!/usr/bin/env python3
"""Bind passive pointer evidence to exact original dispatch prefix; no handler claim."""
import sys
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"click-dispatch"))
from pointer_dispatch_receipt import classify as classify_pointer,PREFIX,FATAL

def pre_gate(log,run,pid,after,build):
    if not RUN.fullmatch(run):raise ValueError("run_identity")
    stable=type(pid) is int and pid>0 and type(after) is int and pid==after
    rows=[];fatal=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not stable or int(m[1])!=pid:continue
        v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if m[2].strip()=="Unity" and v.startswith(PREFIX):rows.append(v)
    ready=rows==[PREFIX+"READY run="+run]
    exact=build.get("run_id")==run and build.get("exact_pointer_annotation") is True
    return dict(run_id=run,pid_stable=stable,ready_only=ready,marker_count=len(rows),
        exact_pointer_annotation=exact,fatal_count=fatal,admitted=bool(stable and ready and exact and not fatal),
        original_menu_handler_executed=False,white_mesh_repair_verified=False)

def audit_pointer(full,admitted,run,pid,after,final,dispatch,build,progress):
    # Require the earlier unchanged original continuous-history and progression gates.
    history=final.get("original_history_admitted") is True
    pre=pre_gate(admitted,run,pid,after,build)
    allowed=bool(history and final.get("pre_dispatch_collector_bytes_exact") is True
        and final.get("pre_dispatch_admitted_prefix_exact") is True
        and dispatch.get("run_id")==run and dispatch.get("dispatch_attempts")==1
        and dispatch.get("tap_transport_success") is True
        and dispatch.get("pre_touch_pointer_verified") is True and pre["admitted"]
        and progress.get("run_id")==run and progress.get("admitted") is True
        and progress.get("pre_dispatch_progression_admitted") is True
        and progress.get("unity_touch_began") is True and progress.get("unity_touch_ended") is True
        and progress.get("unity_touch_canceled") is False
        and progress.get("began_exact_hit") is True and progress.get("ended_exact_hit") is True)
    q=classify_pointer(full,run,pid if allowed else None,after if allowed else None)
    q.update(original_game=True,fixture_only=False,pointer_fixture_run=48705615412,
        original_history_admitted=history,pre_dispatch_pointer_admitted=pre["admitted"],
        original_dispatch_scope_admitted=allowed,dispatch_attempts=dispatch.get("dispatch_attempts"),
        original_menu_handler_executed=False,click_dispatch_verified=False,
        world_entry_verified=False,white_mesh_repair_verified=False)
    return q

class Controls(unittest.TestCase):
    def line(self,v,pid=321,tag="Unity"):
        return f"12-11 00:00:00.001 {pid} 322 I {tag} : "+PREFIX+v+"\n"
    def pre(self):
        return self.line("READY run=123-1")
    def build(self):
        return dict(run_id="123-1",exact_pointer_annotation=True)
    def test_ready(self):
        self.assertTrue(pre_gate(self.pre(),"123-1",321,321,self.build())["admitted"])
    def test_missing_duplicate_wrong(self):
        for v in ("",self.pre()*2,self.pre().replace("123-1","123-2"),self.pre()+self.line("STATE run=123-1 stage=PRE_BEGIN")):
            self.assertFalse(pre_gate(v,"123-1",321,321,self.build())["admitted"])
    def test_wrong_pid_or_tag(self):
        for v in (self.line("READY run=123-1",pid=322),self.line("READY run=123-1",tag="RaftProofTransport")):
            self.assertFalse(pre_gate(v,"123-1",321,321,self.build())["admitted"])
        self.assertFalse(pre_gate(self.pre(),"123-1",321,322,self.build())["admitted"])
    def test_build_and_fatal(self):
        self.assertFalse(pre_gate(self.pre(),"123-1",321,321,dict(run_id="123-1",exact_pointer_annotation=False))["admitted"])
        self.assertFalse(pre_gate(self.pre()+"12-11 00:00:00.001 321 322 E AndroidRuntime : FATAL EXCEPTION: main\n","123-1",321,321,self.build())["admitted"])
    def test_audit_scope(self):
        from pointer_dispatch_receipt import Controls as PointerControls
        v=PointerControls().seq()
        final=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
        d=dict(run_id="123-1",dispatch_attempts=1,tap_transport_success=True,pre_touch_pointer_verified=True)
        p=dict(run_id="123-1",admitted=True,pre_dispatch_progression_admitted=True,unity_touch_began=True,
               unity_touch_ended=True,unity_touch_canceled=False,began_exact_hit=True,ended_exact_hit=True)
        def audit(f=final,dispatch=d,progress=p,build=self.build(),pre=self.pre()):
            return audit_pointer(v,pre,"123-1",321,321,f,dispatch,build,progress)
        q=audit()
        self.assertTrue(q["admitted"] and q["original_dispatch_scope_admitted"])
        self.assertFalse(q["click_dispatch_verified"] or q["original_menu_handler_executed"])
        for key in final:self.assertFalse(audit(f=dict(final,**{key:False}))["admitted"])
        for key,value in (("dispatch_attempts",0),("tap_transport_success",False),("pre_touch_pointer_verified",False),("run_id","123-2")):
            self.assertFalse(audit(dispatch=dict(d,**{key:value}))["admitted"])
        for key in ("admitted","pre_dispatch_progression_admitted","unity_touch_began","unity_touch_ended","began_exact_hit","ended_exact_hit"):
            self.assertFalse(audit(progress=dict(p,**{key:False}))["admitted"])
        self.assertFalse(audit(progress=dict(p,unity_touch_canceled=True))["admitted"])
        self.assertFalse(audit(build=dict(self.build(),exact_pointer_annotation=False))["admitted"])
        self.assertFalse(audit(pre="")["admitted"])

if __name__=="__main__":unittest.main(verbosity=2)
