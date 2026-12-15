#!/usr/bin/env python3
"""Original scoped repair result: bounded, same run/PID, before admitted gesture.
Separate actual receiver effect, target scene and draw claims. No raw export."""
import re,sys
from clients.IN_GAME_PROOF.guest_receipt import LINE
P="RAFT_PROOF_UI_TOUCH_REPAIR_"
STATUSES=("UNAVAILABLE","NOT_IDLE_EXACT_MODULE","PAIR_SHAPE","ASSET_SHAPE","GROUP_SHAPE",
    "MAP_BOUND","NON_UI_MAP_ACTION","SHARED_UI_SLOT","MODULE_BOUND","SHARED_UI_MAP",
    "OWNER_BOUND","OWNER_SHAPE","EXISTING_OR_UNKNOWN_TOUCH_PATH","NO_PAIRED_TOUCH",
    "ACTION_BOUND","ROLLBACK_UNVERIFIED","ROLLED_BACK","APPLIED")
PAT=re.compile(P+r"RESULT run=([0-9]+-[0-9]+) status=("+"|".join(STATUSES)+
    r") applied=(true|false) rollback=(true|false) ui_actions=([0-9]{1,2}) enabled_actions=([0-9]{1,2}) paired_touch=([0-9]{1,2})")
def parse(log,run,pid):
    rows=[];bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or type(pid) is not int or int(m[1])!=pid or m[2].strip()!="Unity":continue
        s=m[3].strip()
        if not s.startswith(P):continue
        a=PAT.fullmatch(s)
        if not a or a[1]!=run or rows:
            bad+=1;continue
        r=dict(status=a[2],applied=a[3]=="true",rollback_verified=a[4]=="true",ui_actions=int(a[5]),enabled_actions=int(a[6]),paired_touch=int(a[7]))
        if r["applied"]!=(r["status"]=="APPLIED") or r["rollback_verified"]!=(r["status"]=="ROLLED_BACK") or not 0<=r["enabled_actions"]<=r["ui_actions"]<=16 or r["paired_touch"]>64:
            bad+=1;continue
        if r["applied"] and not (r["enabled_actions"]>=2 and r["paired_touch"]>=1):
            bad+=1;continue
        rows.append(r)
    return rows,bad
def audit(full,prefix,run,pid,case,history,source,traffic,scene):
    rows,bad=parse(full,run,pid);pre,pbad=parse(prefix,run,pid)
    observed=bool(history.get("original_history_admitted") and len(rows)==1 and not bad)
    pre_ok=bool(observed and prefix and full.startswith(prefix) and pre==rows and not pbad and
        history.get("pre_dispatch_collector_bytes_exact") and history.get("pre_dispatch_admitted_prefix_exact"))
    applied=bool(pre_ok and rows[0]["applied"])
    source_ok=bool(source.get("trial")==case and source.get("source_witness_admitted") and
        source.get("android_source_transport_admitted") and source.get("exact_unity_edge_pair_observed"))
    actions=bool(traffic.get("traffic_history_admitted") and traffic.get("action_observation_admitted") and
        traffic.get("source_point_observed") and traffic.get("source_press_release_observed"))
    menu=bool(case=="touch" and applied and source_ok and source.get("expected_unity_phases") and
        source.get("receiver_entries")==1 and source.get("exact_receiver_entries")==1 and
        source.get("other_receiver_entries")==0 and source.get("exact_receiver_after_release") and
        source.get("ui_state_changed") and source.get("after_samples",0)>=1)
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,physical_device_tested=False,
        result_observed=observed,result=rows[0] if observed else None,malformed=bad+pbad,
        applied_before_dispatch=applied,source_history_admitted=source_ok,source_actions_observed=actions,
        original_menu_touch_response_verified=menu,menu_touch_and_actions_verified=bool(menu and actions),
        target_scene_observed=bool(source_ok and scene.get("admitted") and scene.get("target_scene_seen")),
        world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)
def self_test():
    run="123-1";pid=321
    def line(v):return "12-11 00:00:00.001 321 322 I Unity : "+v+"\n"
    p=line(P+"RESULT run=123-1 status=APPLIED applied=true rollback=false ui_actions=2 enabled_actions=2 paired_touch=1")
    f=p+line("RAFT_PROOF_SOURCE_READY run=123-1")
    h=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
    s=dict(trial="touch",source_witness_admitted=True,android_source_transport_admitted=True,exact_unity_edge_pair_observed=True,
        expected_unity_phases=True,receiver_entries=1,exact_receiver_entries=1,other_receiver_entries=0,exact_receiver_after_release=True,ui_state_changed=True,after_samples=6)
    t=dict(traffic_history_admitted=True,action_observation_admitted=True,source_point_observed=True,source_press_release_observed=True)
    w=dict(admitted=True,target_scene_seen=False)
    def check(full=f,pre=p,history=h,source=s,traffic=t,scene=w):return audit(full,pre,run,pid,"touch",history,source,traffic,scene)
    q=check();assert q["applied_before_dispatch"] and q["menu_touch_and_actions_verified"] and not q["world_entry_verified"]
    assert not check(pre="")["applied_before_dispatch"]
    assert not check(full=p+f)["result_observed"]
    assert not check(full=f.replace("123-1","123-2"))["result_observed"]
    assert not check(full=f.replace("applied=true","applied=false"))["result_observed"]
    assert not check(history=dict(h,original_history_admitted=False))["result_observed"]
    assert not check(source=dict(s,receiver_entries=0))["original_menu_touch_response_verified"]
    assert not check(source=dict(s,exact_receiver_after_release=False))["original_menu_touch_response_verified"]
    assert not check(source=dict(s,ui_state_changed=False))["original_menu_touch_response_verified"]
    assert check(traffic=dict(t,action_observation_admitted=False))["original_menu_touch_response_verified"] and not check(traffic=dict(t,action_observation_admitted=False))["menu_touch_and_actions_verified"]
    r=p.replace("status=APPLIED applied=true","status=NO_PAIRED_TOUCH applied=false").replace("paired_touch=1","paired_touch=0")
    assert check(full=r,pre=r)["result_observed"] and not check(full=r,pre=r)["applied_before_dispatch"]
    assert check(scene=dict(w,target_scene_seen=True))["target_scene_observed"] and not check(scene=dict(w,target_scene_seen=True))["white_mesh_repair_verified"]
    print("RAFT_ORIGINAL_UI_REPAIR_SELF_TEST cases=12")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
