#!/usr/bin/env python3
"""Final original runtime audit using the bounded, independently tested collector.

Raw proof lines, coordinates and private process identity never leave the job.
The late snapshot is only a cross-check, not the source of cumulative evidence.
"""
import argparse
import os
import sys
import json
import re
import unittest
from pathlib import Path
from continuous_runtime import bounded_read,scoped_history,prefix_exact,audit
from clients.IN_GAME_PROOF.guest_receipt import RUN,classify as target
from clients.IN_GAME_PROOF.scene_watch_receipt import classify as scene
from clients.IN_GAME_PROOF.menu_route_receipt import guest_receipt
from private_original_touch_continuous import progress_gate,progress_classify
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"receiver-original"))
from source_gate import audit as audit_source
from traffic_gate import audit as audit_traffic
from binding_gate import audit as audit_binding
from eligibility_gate import audit as audit_eligibility
from path_resolution_gate import audit as audit_path_resolution
from ui_repair_gate import audit as audit_ui_repair
from pointer_original_gate import audit_pointer
from receiver_original_gate import audit_entry
from input_lineage_original_gate import audit_lineage

def ordered_subset(needle,haystack):
    # Each late row must occur in the retained order, including duplicates.
    it=iter(haystack)
    return all(any(item==wanted for item in it) for wanted in needle)

def final_gate(q,log,early,admitted,late,run,pid,pid_sampled,late_ok,dispatch):
    attempted=dispatch.get("dispatch_attempts")
    success=dispatch.get("tap_transport_success")
    touched=type(attempted) is int and attempted==1
    same=type(pid) is int and pid>0 and pid_sampled is True and q.get("same_pid") is True
    prefix=bool(touched and admitted and same and prefix_exact(early,admitted,pid)
                and prefix_exact(admitted,log,pid) and dispatch.get("pre_touch_history_verified") is True)
    late_rows=scoped_history(late,pid) if same else []
    late_exact=bool(same and late_ok is True and ordered_subset(late_rows,scoped_history(log,pid)))
    # Even an uncertain input must preserve its pre-dispatch history.
    dispatch_shape=(type(attempted) is int and attempted in (0,1) and type(success) is bool
                    and (not success or touched) and dispatch.get("run_id")==run
                    and dispatch.get("original_game") is True and dispatch.get("fixture_only") is False)
    # Check the precise bytes of the accepted collector prefix, not reconstructed
    # data. Prefix-exact alone is PID-scoped and intentionally ignores barriers.
    bytes_exact=bool(touched and admitted and log.startswith(admitted))
    gate=bool(q.get("continuous_transport_admitted") is True and same and late_exact and
              dispatch_shape and (not touched or (prefix and bytes_exact)))
    out=dict(q,all_sampled_pids_stable=same,late_snapshot_succeeded=late_ok is True,
             late_scoped_rows=len(late_rows),late_rows_in_stream=late_exact,
             pre_dispatch_admitted_prefix_exact=prefix,
             pre_dispatch_collector_bytes_exact=bytes_exact,
             dispatch_attempts=attempted,original_history_admitted=gate,
             original_rollover_cause_confirmed=False,original_game=True,
             world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)
    return out

def audit_progression(full,admitted,run,pid,pid_after,final,dispatch,build):
    # The complete original history and exact pre-dispatch prefix remain mandatory.
    # A later UI transition is temporal evidence, never a direct handler proof.
    history=final.get("original_history_admitted") is True
    pre=progress_classify(admitted,run,pid,pid_after) if history else {}
    pre_ok=bool(history and final.get("pre_dispatch_collector_bytes_exact") is True and
        final.get("pre_dispatch_admitted_prefix_exact") is True and
        dispatch.get("pre_touch_progression_verified") is True and
        dispatch.get("dispatch_attempts")==1 and progress_gate(pre,build,run))
    q=progress_classify(full,run,pid if pre_ok else None,pid_after if pre_ok else None)
    q.update(original_game=True,fixture_only=False,progression_fixture_run=48669217101,
        original_history_admitted=history,pre_dispatch_progression_admitted=pre_ok,
        tap_transport_success=dispatch.get("tap_transport_success") is True,
        dispatch_attempts=dispatch.get("dispatch_attempts"),
        observed_after_exact_pre_dispatch_prefix=bool(pre_ok and q["admitted"] and q["unity_touch_began"]),
        original_menu_handler_executed=False,world_entry_verified=False,white_mesh_repair_verified=False)
    return q

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--private",type=Path)
    p.add_argument("--safe",type=Path)
    p.add_argument("--run-id")
    p.add_argument("--end-seq",type=int)
    p.add_argument("--pid-before",type=int)
    p.add_argument("--pid-after",type=int)
    p.add_argument("--all-pids-stable",choices=("0","1"))
    p.add_argument("--late-ok",choices=("0","1"))
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not a.private or not a.safe or not a.run_id or not RUN.fullmatch(a.run_id) or a.end_seq is None or a.all_pids_stable is None or a.late_ok is None:
        p.error("private/safe/run/sequence/status required")
    d=a.private;safe=a.safe;run=a.run_id
    case=os.environ["RAFT_SOURCE_CASE"]
    if case not in ("touch","mouse") or d.name!=case or safe.name!=case:raise RuntimeError("case_scope")
    def read_private(n):
        path=d/n
        return bounded_read(path) if path.is_file() else ""
    def read_safe(n):return json.loads((safe/n).read_text())
    full=read_private("continuous/selected.log")
    early=read_private("original-touch/before-touch.log")
    admitted=read_private("original-touch/admitted-prefix.log")
    late=read_private("late-runtime-private.log")
    status=json.loads((d/"continuous/capture.json").read_text())
    build=read_safe("menu-build-safe.json")
    dispatch=read_safe("touch-dispatch-safe.json")
    touched=dispatch.get("dispatch_attempts")==1
    q=audit(run,full,early,late,status,a.end_seq,a.pid_before,a.pid_after,build,touched)
    final=final_gate(q,full,early,admitted,late,run,a.pid_before,
                     a.all_pids_stable=="1",a.late_ok=="1",dispatch)
    def publish(name,marker,row):
        row=dict(row,trial=case)
        (safe/name).write_text(json.dumps(row,sort_keys=True)+"\n")
        print(marker+" "+json.dumps(row,sort_keys=True),flush=True)
    publish("continuous-runtime-safe.json","RAFT_INDEPENDENT_CONTINUOUS_RUNTIME",final)
    # Never upgrade claims with missing history: existing strict classifiers
    # receive no admitted PID unless the new retention gate has passed.
    admitted_pid=a.pid_before if final["original_history_admitted"] else None
    admitted_after=a.pid_after if final["original_history_admitted"] else None
    r=target(full,run,admitted_pid,admitted_after)
    w=scene(full,run,admitted_pid,admitted_after)
    m=guest_receipt(full,run,admitted_pid,admitted_after,build)
    r.update(android_guest=True,android_api=30,requested_emulator_gpu="lavapipe",arm64_translated_guest=True,
             launcher_command_succeeded=True,original_game_started=r["unity_process_log_observed"],
             target_observer_ready=r["target_ready_count"]>0,target_camera_submission=r["target_submission_count"]>0,
             target_stable_callbacks=r["target_stable_callbacks_admitted"],target_binding_rejected=r["target_rejection_count"]>0,
             vulkan_callback_claim_admitted=r["target_stable_callbacks_admitted"],continuous_history_admitted=final["original_history_admitted"])
    publish("runtime-safe.json","RAFT_INDEPENDENT_RUNTIME_STARTUP",r)
    publish("scene-watch-safe.json","RAFT_INDEPENDENT_SCENE_WATCH",w)
    publish("menu-runtime-safe.json","RAFT_INDEPENDENT_MENU_GUEST",m)
    # Snapshot is never used to infer cumulative target absence.
    if final["original_history_admitted"] and touched and dispatch["tap_transport_success"]:
        before=scene(admitted,run,admitted_pid,admitted_after)
        prefix_no_target=bool(before["admitted"] and before["vulkan_observed"] and not before["target_scene_seen"])
    else:prefix_no_target=False
    progression=dict(run_id=run,dispatch_attempts=dispatch["dispatch_attempts"],
        tap_transport_success=dispatch["tap_transport_success"],same_process_observed=bool(w["admitted"] and w["pid_stable"] and r["package_pid_stable_across_snapshot"]),
        continuous_history_admitted=final["original_history_admitted"],pre_target_scene_seen=dispatch.get("pre_target_scene_seen"),
        pre_dispatch_target_absence_verified=prefix_no_target,post_target_scene_seen=w["target_scene_seen"],
        post_target_scene_active=bool(w.get("latest") and w["latest"]["target_active"]),
        post_target_observer_exact=w["peak_exact"]==1,post_target_renderer_enabled=w["peak_enabled"]==1,
        post_target_stable_callbacks=r["target_stable_callbacks_admitted"],post_vulkan_observed=w["vulkan_observed"],
        target_scene_first_observed_after_admitted_pre_dispatch_prefix=bool(prefix_no_target and w["target_scene_seen"]),
        original_menu_handler_executed=False,world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)
    publish("touch-progression-safe.json","RAFT_INDEPENDENT_TOUCH_PROGRESSION",progression)
    pg=audit_progression(full,admitted,run,admitted_pid,admitted_after,final,dispatch,read_safe("progression-build-safe.json"))
    publish("menu-progression-safe.json","RAFT_INDEPENDENT_MENU_PROGRESSION",pg)
    ptr=audit_pointer(full,admitted,run,admitted_pid,admitted_after,final,dispatch,read_safe("pointer-build-safe.json"),pg)
    publish("pointer-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_POINTER",ptr)
    entry=audit_entry(full,admitted,run,admitted_pid,admitted_after,final,dispatch,read_safe("receiver-build-safe.json"),pg,ptr)
    publish("receiver-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_RECEIVER",entry)
    lineage=audit_lineage(full,admitted,run,admitted_pid,admitted_after,final,dispatch,ptr)
    publish("input-lineage-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_INPUT_LINEAGE",lineage)
    source=read_safe("source-transport-safe.json")
    result=audit_source(full,admitted,run,admitted_pid,case,final,dispatch,source,w)
    publish("source-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_SOURCE_RUNTIME",result)
    traffic=audit_traffic(full,admitted,run,admitted_pid,case,final,dispatch,result)
    publish("traffic-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_TRAFFIC_RUNTIME",traffic)
    ui_repair=audit_ui_repair(full,admitted,run,admitted_pid,case,final,result,traffic,w)
    publish("ui-repair-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_UI_REPAIR_RUNTIME",ui_repair)
    binding=audit_binding(full,admitted,run,admitted_pid,case,traffic)
    publish("binding-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_BINDING_RUNTIME",binding)
    eligibility=audit_eligibility(full,admitted,run,admitted_pid,case,binding)
    publish("eligibility-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_ELIGIBILITY_RUNTIME",eligibility)
    path_resolution=audit_path_resolution(full,admitted,run,admitted_pid,case,binding,eligibility)
    publish("path-resolution-runtime-safe.json","RAFT_INDEPENDENT_ORIGINAL_PATH_RESOLUTION_RUNTIME",path_resolution)

class Controls(unittest.TestCase):
    run_id="123-1"
    def args(self):
        from continuous_runtime import PREFIX,TAG
        line=lambda m:f"12-10 19:00:00.001 321 322 I Unity : {m}\n"
        begin=f"12-10 19:00:00.001 42 43 I {TAG} : {PREFIX} run=123-1 phase=BEGIN seq=0\n"
        early=line("RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true")
        late=line("RAFT_PROOF_SCENE_WATCH_EVENT run=123-1 reason=loaded events=2 target_scenes=1 target_active=true observers=1 exact=1 active=1 renderers_enabled=1 camera_frames=0")
        admitted=begin+early;log=admitted+late
        return dict(q=dict(continuous_transport_admitted=True,same_pid=True),log=log,early=early,admitted=admitted,
            late=late,run=self.run_id,pid=321,pid_sampled=True,late_ok=True,
            dispatch=dict(run_id=self.run_id,dispatch_attempts=1,tap_transport_success=True,pre_touch_history_verified=True,original_game=True,fixture_only=False))
    def test_admit(self):
        q=final_gate(**self.args());self.assertTrue(q["original_history_admitted"])
        self.assertFalse(q["world_entry_verified"] or q["actual_gpu_draw_verified"] or q["white_mesh_repair_verified"])
    def test_pid_late_status(self):
        for key,value in (("pid",None),("pid",999),("pid_sampled",False),("late_ok",False)):
            a=self.args();a[key]=value;self.assertFalse(final_gate(**a)["original_history_admitted"])
    def test_bad_prefix(self):
        for key,value in (("early","wrong"),("admitted",""),("admitted","wrong")):
            a=self.args();a[key]=value;self.assertFalse(final_gate(**a)["original_history_admitted"])
        a=self.args();a["log"]="different transport row\n"+a["log"];self.assertFalse(final_gate(**a)["original_history_admitted"])
    def test_late_overlap(self):
        a=self.args();a["late"]+=a["late"];self.assertFalse(final_gate(**a)["original_history_admitted"])
        a=self.args();a["late"]=a["late"].replace("events=2","events=3");self.assertFalse(final_gate(**a)["original_history_admitted"])
        a=self.args();a["late"]="";self.assertTrue(final_gate(**a)["original_history_admitted"])
    def test_dispatch(self):
        for key,value in (("dispatch_attempts",2),("dispatch_attempts",True),("run_id","123-2"),("original_game",False),("fixture_only",True),("pre_touch_history_verified",False)):
            a=self.args();a["dispatch"][key]=value;self.assertFalse(final_gate(**a)["original_history_admitted"])
    def test_uncertain(self):
        a=self.args();a["dispatch"]["tap_transport_success"]=False;self.assertTrue(final_gate(**a)["original_history_admitted"])
        a["admitted"]="";self.assertFalse(final_gate(**a)["original_history_admitted"])
    def test_transport(self):
        a=self.args();a["q"]["continuous_transport_admitted"]=False;self.assertFalse(final_gate(**a)["original_history_admitted"])
    def test_subsequence(self):
        self.assertTrue(ordered_subset(["a","c"],["a","b","c"]))
        self.assertFalse(ordered_subset(["b","a"],["a","b"]))
        self.assertFalse(ordered_subset(["a","a"],["a"]))
        self.assertTrue(ordered_subset([],[]))
    def test_progression_post_prefix(self):
        l=lambda msg:f"12-10 19:00:00.001 321 322 I Unity : RAFT_PROOF_MENU_PROGRESS_{msg}\n"
        state=lambda kind,seq:l(f"STATE run=123-1 kind={kind} seq={seq} menu_loaded=true menu_active=true route_alive=true route_active=true route_interactable=true argument_alive=true argument_active=false receiver_active=true selectable=1 buttons=1 input_fields=0 added=0 removed=0")
        pre=l("READY run=123-1")+state("IDLE",0)
        full=pre+state("BASE",0)+l("INPUT run=123-1 phase=BEGAN exact_hit=true began=1 ended=0 canceled=0 other=0")+l("INPUT run=123-1 phase=ENDED exact_hit=true began=1 ended=1 canceled=0 other=0")+state("AFTER",1)
        final=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
        dispatch=dict(pre_touch_progression_verified=True,dispatch_attempts=1,tap_transport_success=True)
        build=dict(run_id=self.run_id,exact_progression_annotation=True)
        audit=lambda f,d,b,p=pre:audit_progression(full,p,self.run_id,321,321,f,d,b)
        q=audit(final,dispatch,build)
        self.assertTrue(q["admitted"] and q["observed_after_exact_pre_dispatch_prefix"])
        self.assertFalse(q["original_menu_handler_executed"] or q["white_mesh_repair_verified"])
        for key in final:self.assertFalse(audit(dict(final,**{key:False}),dispatch,build)["admitted"])
        self.assertFalse(audit(final,dict(dispatch,pre_touch_progression_verified=False),build)["admitted"])
        self.assertFalse(audit(final,dict(dispatch,dispatch_attempts=0),build)["admitted"])
        self.assertFalse(audit(final,dispatch,dict(build,exact_progression_annotation=False))["admitted"])
        self.assertFalse(audit(final,dispatch,build,full)["admitted"])
    def test_no_touch(self):
        a=self.args();a["dispatch"].update(dispatch_attempts=0,tap_transport_success=False,pre_touch_history_verified=False);a["admitted"]=""
        self.assertTrue(final_gate(**a)["original_history_admitted"])
        a["dispatch"]["tap_transport_success"]=True;self.assertFalse(final_gate(**a)["original_history_admitted"])

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("RAFT_CONTINUOUS_FINAL_FAILURE kind="+type(e).__name__)
        raise SystemExit(1) from None
