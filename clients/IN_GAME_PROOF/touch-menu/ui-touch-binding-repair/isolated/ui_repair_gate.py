#!/usr/bin/env python3
"""Bounded original isolated swap result and exact gesture-edge validity.
No raw private log export; original receiver proof remains independent."""
import re,sys
from clients.IN_GAME_PROOF.guest_receipt import LINE
P="RAFT_PROOF_UI_TOUCH_REPAIR_"
STATUSES=("UNAVAILABLE","NOT_IDLE_EXACT_MODULE","NOT_IDLE","PAIR_SHAPE","LARGE_MAP_SHAPE",
    "GROUP_SHAPE","SHARED_SLOT","MODULE_BOUND","SHARED_MODULE","OWNER_BOUND","OWNER_SHAPE",
    "EXISTING_OR_UNKNOWN_TOUCH_PATH","NO_PAIRED_TOUCH","ACTION_BOUND","CLONE_MISMATCH",
    "ORIGINAL_CHANGED","SWAP_REJECTED","CLONE_SCOPE","NO_LIVE_TOUCH","ROLLBACK_UNVERIFIED","APPLIED","ARMED")
PAT=re.compile(P+r"RESULT run=([0-9]+-[0-9]+) status=("+"|".join(STATUSES)+
    r") applied=(true|false) rollback=(true|false) ui_actions=([0-9]{1,3}) enabled_actions=([0-9]{1,3}) paired_touch=([0-9]{1,2})")
EDGE=re.compile(P+r"EDGE run=([0-9]+-[0-9]+) mode=(TOUCH|MOUSE) phase=(DOWN|UP) frame=([0-9]{1,9}) valid=(true|false)")
def parse(log,run,pid):
    rows=[];edges=[];bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or type(pid) is not int or pid<=0 or int(m[1])!=pid or m[2].strip()!="Unity":continue
        s=m[3].strip()
        if not s.startswith(P):continue
        a=PAT.fullmatch(s)
        e=EDGE.fullmatch(s)
        if e:
            if e[1]!=run or len(rows)!=1 or len(edges)>=4:
                bad+=1;continue
            row=dict(mode=e[2],phase=e[3],frame=int(e[4]),valid=e[5]=="true")
            if any((x["mode"],x["phase"])==(row["mode"],row["phase"]) for x in edges) or (edges and row["frame"]<edges[-1]["frame"]):
                bad+=1;continue
            edges.append(row);continue
        if not a or a[1]!=run or rows:
            bad+=1;continue
        r=dict(status=a[2],applied=a[3]=="true",rollback_verified=a[4]=="true",ui_actions=int(a[5]),enabled_actions=int(a[6]),paired_touch=int(a[7]))
        if r["applied"]!=(r["status"] in ("APPLIED","ARMED")) or (r["applied"] and r["rollback_verified"]) or not 0<=r["ui_actions"]<=257 or not 0<=r["enabled_actions"]<=256 or r["paired_touch"]>64:
            bad+=1;continue
        if r["applied"] and not (17<=r["ui_actions"]<=256 and r["enabled_actions"]>=2 and (r["paired_touch"]==0)==(r["status"]=="ARMED")):
            bad+=1;continue
        if r["status"]=="ROLLBACK_UNVERIFIED" and r["rollback_verified"]:
            bad+=1;continue
        rows.append(r)
    return rows,edges,bad

def audit(full,prefix,run,pid,case,history,source,traffic,scene):
    rows,edges,bad=parse(full,run,pid);pre,pre_edges,pbad=parse(prefix,run,pid)
    observed=bool(history.get("original_history_admitted") and len(rows)==1 and not bad)
    pre_ok=bool(observed and prefix and full.startswith(prefix) and pre==rows and not pre_edges and not pbad and
        history.get("pre_dispatch_collector_bytes_exact") and history.get("pre_dispatch_admitted_prefix_exact"))
    applied=bool(pre_ok and rows[0]["applied"])
    source_ok=bool(source.get("trial")==case and source.get("source_witness_admitted") and
        source.get("android_source_transport_admitted") and source.get("exact_unity_edge_pair_observed"))
    witness=source.get("edges",[])
    aligned=bool(source_ok and len(witness)==len(edges) and len(edges)>=2 and
        all(all(x[k]==y.get(k) for k in ("mode","phase","frame")) for x,y in zip(edges,witness)))
    exact=[x for x in edges if x["mode"]==case.upper()]
    valid_edges=bool(applied and aligned and len(exact)==2 and [x["phase"] for x in exact]==["DOWN","UP"] and all(x["valid"] for x in exact))
    actions=bool(traffic.get("traffic_history_admitted") and traffic.get("action_observation_admitted") and
        traffic.get("source_point_observed") and traffic.get("source_press_release_observed"))
    menu=bool(case=="touch" and valid_edges and source.get("expected_unity_phases") and
        source.get("receiver_entries")==1 and source.get("exact_receiver_entries")==1 and
        source.get("other_receiver_entries")==0 and source.get("exact_receiver_after_release") and
        source.get("ui_state_changed") and source.get("after_samples",0)>=1)
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,physical_device_tested=False,
        isolated_private_ui_asset=True,result_observed=observed,result=rows[0] if observed else None,malformed=bad+pbad,
        applied_before_dispatch=applied,edge_witness_aligned=aligned,repair_valid_at_both_source_edges=valid_edges,
        bounded_edges=edges if observed else [],source_history_admitted=source_ok,source_actions_observed=actions,
        original_menu_touch_response_verified=menu,menu_touch_and_actions_verified=bool(menu and actions),
        target_scene_observed=bool(source_ok and scene.get("admitted") and scene.get("target_scene_seen")),
        world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

def self_test():
    run="123-1";pid=321
    def line(v):return "12-11 00:00:00.001 321 322 I Unity : "+v+"\n"
    p=line(P+"RESULT run=123-1 status=APPLIED applied=true rollback=false ui_actions=22 enabled_actions=24 paired_touch=1")
    e=line(P+"EDGE run=123-1 mode=TOUCH phase=DOWN frame=20 valid=true")+line(P+"EDGE run=123-1 mode=TOUCH phase=UP frame=21 valid=true")
    f=p+e
    h=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
    s=dict(trial="touch",source_witness_admitted=True,android_source_transport_admitted=True,exact_unity_edge_pair_observed=True,
        expected_unity_phases=True,receiver_entries=1,exact_receiver_entries=1,other_receiver_entries=0,exact_receiver_after_release=True,ui_state_changed=True,after_samples=6,
        edges=[dict(mode="TOUCH",phase="DOWN",frame=20),dict(mode="TOUCH",phase="UP",frame=21)])
    t=dict(traffic_history_admitted=True,action_observation_admitted=True,source_point_observed=True,source_press_release_observed=True)
    w=dict(admitted=True,target_scene_seen=False)
    def check(full=f,pre=p,history=h,source=s,traffic=t,scene=w):return audit(full,pre,run,pid,"touch",history,source,traffic,scene)
    q=check();assert q["applied_before_dispatch"] and q["repair_valid_at_both_source_edges"] and q["menu_touch_and_actions_verified"] and not q["world_entry_verified"]
    assert not check(pre="")["applied_before_dispatch"]
    assert not check(pre=f)["applied_before_dispatch"]
    assert not check(full=p+f)["result_observed"]
    assert not check(full=f.replace("123-1","123-2"))["result_observed"]
    assert not check(full=f.replace("applied=true","applied=false"))["result_observed"]
    assert not check(full=f.replace("ui_actions=22","ui_actions=16"),pre=p.replace("ui_actions=22","ui_actions=16"))["result_observed"]
    assert not check(history=dict(h,original_history_admitted=False))["result_observed"]
    assert not check(full=p)["repair_valid_at_both_source_edges"]
    assert not check(full=f.replace("frame=21","frame=22"))["repair_valid_at_both_source_edges"]
    assert not check(full=f.replace("valid=true","valid=false"))["original_menu_touch_response_verified"]
    assert not check(full=f+e)["result_observed"]
    assert not check(source=dict(s,receiver_entries=0))["original_menu_touch_response_verified"]
    assert not check(source=dict(s,exact_receiver_after_release=False))["original_menu_touch_response_verified"]
    assert not check(source=dict(s,ui_state_changed=False))["original_menu_touch_response_verified"]
    assert check(traffic=dict(t,action_observation_admitted=False))["original_menu_touch_response_verified"] and not check(traffic=dict(t,action_observation_admitted=False))["menu_touch_and_actions_verified"]
    r=p.replace("status=APPLIED applied=true","status=SWAP_REJECTED applied=false").replace("rollback=false","rollback=true")
    z=check(full=r+e.replace("valid=true","valid=false"),pre=r);assert z["result_observed"] and not z["applied_before_dispatch"]
    assert check(scene=dict(w,target_scene_seen=True))["target_scene_observed"] and not check(scene=dict(w,target_scene_seen=True))["white_mesh_repair_verified"]
    armed=p.replace("APPLIED","ARMED").replace("paired_touch=1","paired_touch=0")
    assert check(full=armed+e,pre=armed)["menu_touch_and_actions_verified"]
    assert not check(full=armed+e.replace("valid=true","valid=false",1),pre=armed)["original_menu_touch_response_verified"]
    assert not check(full=armed.replace("ARMED","APPLIED")+e)["result_observed"]
    assert not check(full=p.replace("APPLIED","ARMED")+e)["result_observed"]
    print("RAFT_ORIGINAL_ISOLATED_UI_REPAIR_SELF_TEST cases=22")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
