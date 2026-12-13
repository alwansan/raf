#!/usr/bin/env python3
"""Compare only fixed safe receipts; coordinates and raw logs remain private."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

def contrast(t,m,pt,pm,tt,mt,op,om,coords_t,coords_m,local,case_rc):
    exact_bytes=bool(pt.get("original_installed_exact") and pm.get("original_installed_exact")
        and pt.get("helper_installed_exact") and pm.get("helper_installed_exact")
        and pt.get("clean_avd") and pm.get("clean_avd")
        and pt.get("apk_sha256")==pm.get("apk_sha256")==tt.get("apk_sha256")==mt.get("apk_sha256")==local.get("apk")
        and tt.get("obb_sha256")==mt.get("obb_sha256")==local.get("obb")
        and pt.get("helper_sha256")==pm.get("helper_sha256")==local.get("helper")
        and all(x.get("original_obb_staged") and x.get("guest_sha_exact") and x.get("shell_uid_restored") and not x.get("policy_changed") for x in (op,om))
        and all(re.fullmatch(r"[0-9a-f]{64}",local.get(k,"")) for k in ("apk","obb","helper")))
    def valid_point(q):
        return (isinstance(q,dict) and set(q)=={"xy","size"} and
            all(isinstance(q[k],list) and len(q[k])==2 and all(type(v) is int for v in q[k]) for k in ("xy","size"))
            and all(64<=v<=8192 for v in q["size"]) and all(0<=x<s for x,s in zip(q["xy"],q["size"])))
    same_dimensions=bool(valid_point(coords_t) and valid_point(coords_m) and coords_t["size"]==coords_m["size"])
    same_point=bool(same_dimensions and coords_t["xy"]==coords_m["xy"])
    same_idle=bool(t.get("pre_idle") and t.get("pre_idle")==m.get("pre_idle"))
    # Baseline at input is independent from the earlier clean pre-input state.
    same_baseline=bool(t.get("baseline") and t.get("baseline")==m.get("baseline"))
    admitted=bool(exact_bytes and same_point and same_idle and case_rc==[0,0]
        and all(x.get("source_witness_admitted") and x.get("continuous_history_admitted") and x.get("android_source_transport_admitted")
            and x.get("original_game") and not x.get("physical_device_tested") for x in (t,m)))
    phases=bool(admitted and same_baseline and t.get("expected_unity_phases") and m.get("unity_mouse_without_touch"))
    touch_negative_independent=bool(t.get("source_witness_admitted") and t.get("continuous_history_admitted")
        and t.get("android_source_transport_admitted") and t.get("expected_unity_phases")
        and t.get("receiver_entries")==0 and t.get("other_receiver_entries")==0
        and t.get("after_samples")==6 and not t.get("ui_state_changed") and not t.get("target_scene_observed"))
    touch_negative=bool(phases and touch_negative_independent)
    mouse_coobserved=bool(admitted and same_baseline and m.get("unity_mouse_same_frame_edges")
        and m.get("exact_unity_edge_pair_observed") and not m.get("unity_mouse_without_touch"))
    both_edges=bool(phases or (mouse_coobserved and t.get("expected_unity_phases")))
    mouse_positive=bool(phases and m.get("exact_receiver_after_release") and m.get("receiver_entries")==1
        and m.get("other_receiver_entries")==0 and m.get("ui_state_changed") and m.get("after_samples",0)>=1)
    return dict(same_original_apk_obb_helper=exact_bytes,same_display_dimensions=same_dimensions,same_button_point=same_point,
        same_pre_input_ui_state=same_idle,same_unity_baseline=same_baseline,separate_clean_avds=bool(pt.get("clean_avd") and pm.get("clean_avd")),
        source_comparison_admitted=admitted,both_unity_phases_admitted=phases,
        both_unity_edge_pairs_observed=both_edges,mouse_same_frame_edges_observed=mouse_coobserved,
        mouse_same_frame_after_flags_entry_and_effect=bool(mouse_coobserved and m.get("exact_receiver_after_observed_edge_flags")
            and m.get("receiver_entries")==1 and m.get("other_receiver_entries")==0 and m.get("ui_state_changed") and m.get("after_samples",0)>=1),
        touch_no_effect_independently_verified=touch_negative_independent,touch_no_effect_six_samples=touch_negative,
        mouse_exact_entry_and_ui_effect=mouse_positive,mouse_only_response_observed=bool(touch_negative and mouse_positive),
        touch_unity_phases=bool(t.get("expected_unity_phases")),mouse_unity_phases=bool(m.get("unity_mouse_without_touch")),
        touch_receiver_entries=t.get("receiver_entries"),mouse_receiver_entries=m.get("receiver_entries"),
        touch_ui_state_changed=t.get("ui_state_changed"),mouse_ui_state_changed=m.get("ui_state_changed"),
        touch_target_scene_observed=t.get("target_scene_observed"),mouse_target_scene_observed=m.get("target_scene_observed"),
        touch_after_samples=t.get("after_samples"),mouse_after_samples=m.get("after_samples"),case_exit_codes=case_rc,
        original_game=True,physical_device_tested=False,input_synthetic=True,menu_input_cause_confirmed=False,
        world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

def self_test():
    h="a"*64;o="b"*64;k="c"*64
    p=dict(original_installed_exact=True,helper_installed_exact=True,clean_avd=True,apk_sha256=h,helper_sha256=k)
    q=dict(apk_sha256=h,obb_sha256=o)
    ob=dict(original_obb_staged=True,guest_sha_exact=True,shell_uid_restored=True,policy_changed=False)
    v=dict(source_witness_admitted=True,continuous_history_admitted=True,android_source_transport_admitted=True,original_game=True,physical_device_tested=False,pre_idle=dict(selectable=12),baseline=dict(selectable=12),expected_unity_phases=True,other_receiver_entries=0,target_scene_observed=False)
    t=dict(v,receiver_entries=0,after_samples=6,ui_state_changed=False)
    m=dict(v,unity_mouse_without_touch=True,exact_receiver_after_release=True,receiver_entries=1,after_samples=3,ui_state_changed=True)
    xy=dict(xy=[500,300],size=[1000,600])
    args=[t,m,p,p,q,q,ob,ob,xy,xy,dict(apk=h,obb=o,helper=k),[0,0]]
    def check(i=None,val=None):
        a=list(args)
        if i is not None:a[i]=val
        return contrast(*a)
    assert check()["mouse_only_response_observed"]
    assert not check(9,dict(xy=[501,300],size=[1000,600]))["source_comparison_admitted"]
    assert not check(5,dict(q,obb_sha256="d"*64))["source_comparison_admitted"]
    assert not check(3,dict(p,helper_installed_exact=False))["source_comparison_admitted"]
    assert not check(7,dict(ob,guest_sha_exact=False))["source_comparison_admitted"]
    assert not check(11,[0,1])["source_comparison_admitted"]
    assert not check(0,dict(t,pre_idle=dict(selectable=13)))["source_comparison_admitted"]
    assert not check(0,dict(t,after_samples=5))["mouse_only_response_observed"]
    assert not check(1,dict(m,exact_receiver_after_release=False))["mouse_only_response_observed"]
    assert not check(1,dict(m,unity_mouse_without_touch=False))["both_unity_phases_admitted"]
    assert not check(0,dict(t,baseline=dict(selectable=13)))["both_unity_phases_admitted"]
    assert not check()["white_mesh_repair_verified"]
    same=dict(m,unity_mouse_without_touch=False,unity_mouse_same_frame_edges=True,
        exact_unity_edge_pair_observed=True,exact_receiver_after_release=False,exact_receiver_after_observed_edge_flags=True)
    z=check(1,same)
    assert z["source_comparison_admitted"] and z["both_unity_edge_pairs_observed"] and z["mouse_same_frame_edges_observed"]
    assert z["mouse_same_frame_after_flags_entry_and_effect"] and not z["both_unity_phases_admitted"] and not z["mouse_only_response_observed"]
    rejected=check(1,dict(m,source_witness_admitted=False))
    assert rejected["touch_no_effect_independently_verified"] and not rejected["source_comparison_admitted"]
    assert not check(1,dict(same,exact_unity_edge_pair_observed=False))["mouse_same_frame_edges_observed"]
    print("RAFT_ORIGINAL_SOURCE_COMPARISON_SELF_TEST cases=15")

def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    if not re.fullmatch(r"[0-9]+-[0-9]+",run) or os.environ["GITHUB_REPOSITORY"]!="alwansan/raf" or os.environ["GITHUB_REF"]!="refs/heads/experiment/raft-in-game-proof":raise RuntimeError("scope")
    base=Path("proof-native-private")
    safe=Path(os.environ["RUNNER_TEMP"])/"wm01-scope-safe"
    def read(path):
        if not path.is_file() or path.stat().st_size>256*1024:return {}
        q=json.loads(path.read_text())
        return q if isinstance(q,dict) else {}
    def pair(name):return [read(safe/c/name) for c in ("touch","mouse")]
    t,m=pair("source-runtime-safe.json")
    pt,pm=pair("source-package-safe.json")
    tt,mt=pair("package-safe.json")
    op,om=pair("obb-stage-safe.json")
    ct,cm=[read(base/"source-cases"/c/"original-touch/point-identity.json") for c in ("touch","mouse")]
    def digest(path):
        with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
    apks=list((base/"builds").rglob("*.apk"));obbs=list((base/"builds").rglob("*.obb"))
    local={}
    if len(apks)==len(obbs)==1 and (base/"source-helper/helper.apk").is_file():
        local=dict(apk=digest(apks[0]),obb=digest(obbs[0]),helper=digest(base/"source-helper/helper.apk"))
    rc=[int(x) for x in sys.argv[1:]]
    if len(rc)!=2 or any(not 0<=v<=255 for v in rc):raise RuntimeError("case_exit")
    # Every run-bound receipt must be from this exact run and assigned case.
    for pair_ in ((t,m),(pt,pm),(op,om)):
        for case,v in zip(("touch","mouse"),pair_):
            if v and (v.get("run_id")!=run or v.get("trial",case)!=case):raise RuntimeError("receipt_identity")
    q=contrast(t,m,pt,pm,tt,mt,op,om,ct,cm,local,rc)
    q.update(run_id=run)
    (safe/"source-comparison-safe.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_ORIGINAL_SOURCE_COMPARISON "+json.dumps(q,sort_keys=True),flush=True)
    # A properly measured no-effect is a valid result, but missing evidence is not.
    if not q["source_comparison_admitted"]:raise RuntimeError("source_comparison_not_admitted")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:
        try:main()
        except Exception as e:
            code=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__
            print("RAFT_ORIGINAL_SOURCE_COMPARISON_FAILURE kind="+code)
            raise SystemExit(1) from None
