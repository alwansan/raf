#!/usr/bin/env python3
"""Admit exact original method entry only after bounded original evidence checks."""
import sys
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"receiver-entry"))
from receiver_entry_receipt import classify as classify_entry,PREFIX,FATAL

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
    exact=build.get("run_id")==run and all(build.get(k) is True for k in
        ("exact_receiver_annotation","exact_receiver_plan","exact_receiver_weave","exact_receiver_applied"))
    return dict(run_id=run,pid_stable=stable,ready_only=ready,marker_count=len(rows),
        exact_receiver_build=exact,fatal_count=fatal,admitted=bool(stable and ready and exact and not fatal),
        original_menu_handler_executed=False,white_mesh_repair_verified=False)

def audit_entry(full,admitted,run,pid,after,final,dispatch,build,progress,pointer):
    history=final.get("original_history_admitted") is True
    pre=pre_gate(admitted,run,pid,after,build)
    allowed=bool(history and final.get("pre_dispatch_collector_bytes_exact") is True
        and final.get("pre_dispatch_admitted_prefix_exact") is True
        and dispatch.get("run_id")==run and dispatch.get("dispatch_attempts")==1
        and dispatch.get("tap_transport_success") is True
        and dispatch.get("pre_touch_receiver_verified") is True and pre["admitted"]
        and progress.get("run_id")==run and progress.get("admitted") is True
        and progress.get("pre_dispatch_progression_admitted") is True
        and progress.get("unity_touch_began") is True and progress.get("unity_touch_ended") is True
        and progress.get("unity_touch_canceled") is False
        and progress.get("began_exact_hit") is True and progress.get("ended_exact_hit") is True
        and pointer.get("run_id")==run and pointer.get("original_dispatch_scope_admitted") is True)
    q=classify_entry(full,run,pid if allowed else None,after if allowed else None)
    entered=bool(allowed and q["admitted"] and q["exact_after_end"]==q["target_entries"]==1)
    q.update(original_game=True,fixture_only=False,receiver_fixture_run=48710946885,
        original_history_admitted=history,pre_dispatch_receiver_admitted=pre["admitted"],
        original_dispatch_scope_admitted=allowed,dispatch_attempts=dispatch.get("dispatch_attempts"),
        exact_original_receiver_entry_observed=entered,original_menu_handler_executed=entered,
        caller_identity_verified=False,click_dispatch_verified=False,
        menu_state_changed=bool(progress.get("ui_state_changed")) if allowed else None,
        world_entry_verified=False,white_mesh_repair_verified=False)
    return q

class Controls(unittest.TestCase):
    def line(self,v,pid=321,tag="Unity"):
        return f"12-11 00:00:00.001 {pid} 322 I {tag} : "+PREFIX+v+"\n"
    def pre(self):return self.line("READY run=123-1")
    def build(self):
        return dict(run_id="123-1",exact_receiver_annotation=True,exact_receiver_plan=True,
            exact_receiver_weave=True,exact_receiver_applied=True)
    def test_ready(self):
        self.assertTrue(pre_gate(self.pre(),"123-1",321,321,self.build())["admitted"])
    def test_invalid_pre(self):
        for v in ("",self.pre()*2,self.pre().replace("123-1","123-2"),self.pre()+self.line("BEGIN run=123-1"),self.line("READY run=123-1",pid=322),self.line("READY run=123-1",tag="RaftProofTransport")):
            self.assertFalse(pre_gate(v,"123-1",321,321,self.build())["admitted"])
        for k in self.build():
            self.assertFalse(pre_gate(self.pre(),"123-1",321,321,dict(self.build(),**{k:False}))["admitted"])
        self.assertFalse(pre_gate(self.pre(),"123-1",321,322,self.build())["admitted"])
    def args(self):
        pre=self.pre()
        full=pre+self.line("BEGIN run=123-1")+self.line("END run=123-1")
        final=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
        dispatch=dict(run_id="123-1",dispatch_attempts=1,tap_transport_success=True,pre_touch_receiver_verified=True)
        progress=dict(run_id="123-1",admitted=True,pre_dispatch_progression_admitted=True,
            unity_touch_began=True,unity_touch_ended=True,unity_touch_canceled=False,began_exact_hit=True,ended_exact_hit=True,ui_state_changed=False)
        pointer=dict(run_id="123-1",original_dispatch_scope_admitted=True)
        return dict(full=full+self.line("ENTRY run=123-1 count=1 exact_argument=true phase=2"),admitted=pre,run="123-1",pid=321,after=321,final=final,dispatch=dispatch,build=self.build(),progress=progress,pointer=pointer)
    def test_exact(self):
        q=audit_entry(**self.args())
        self.assertTrue(q["exact_original_receiver_entry_observed"] and q["original_menu_handler_executed"])
        self.assertFalse(q["menu_state_changed"] or q["caller_identity_verified"] or q["click_dispatch_verified"] or q["white_mesh_repair_verified"])
    def test_absent_and_wrong(self):
        a=self.args();a["full"]=a["full"].replace(self.line("ENTRY run=123-1 count=1 exact_argument=true phase=2"),"")
        q=audit_entry(**a);self.assertTrue(q["admitted"]);self.assertFalse(q["original_menu_handler_executed"])
        a=self.args();a["full"]=a["full"].replace("exact_argument=true","exact_argument=false")
        self.assertFalse(audit_entry(**a)["original_menu_handler_executed"])
    def test_scope(self):
        for group,keys in (("final",("original_history_admitted","pre_dispatch_collector_bytes_exact","pre_dispatch_admitted_prefix_exact")),("dispatch",("tap_transport_success","pre_touch_receiver_verified")),("progress",("admitted","pre_dispatch_progression_admitted","unity_touch_began","unity_touch_ended","began_exact_hit","ended_exact_hit")),("pointer",("original_dispatch_scope_admitted",))):
            for k in keys:
                a=self.args();a[group][k]=False;self.assertFalse(audit_entry(**a)["admitted"])
        a=self.args();a["dispatch"]["dispatch_attempts"]=0;self.assertFalse(audit_entry(**a)["admitted"])
        a=self.args();a["progress"]["unity_touch_canceled"]=True;self.assertFalse(audit_entry(**a)["admitted"])
        a=self.args();a["admitted"]="";self.assertFalse(audit_entry(**a)["admitted"])
    def test_repeat(self):
        a=self.args();a["full"]+=self.line("ENTRY run=123-1 count=2 exact_argument=true phase=2")
        self.assertFalse(audit_entry(**a)["original_menu_handler_executed"])

if __name__=="__main__":unittest.main(verbosity=2)
