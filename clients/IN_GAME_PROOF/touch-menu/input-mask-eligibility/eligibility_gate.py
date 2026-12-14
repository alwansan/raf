#!/usr/bin/env python3
"""Join final exact-device path/mask/user observations to admitted binding rows."""
import re,sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"original-input-binding"))
from binding_gate import COMPLETE as BINDING_COMPLETE
P="RAFT_PROOF_ELIGIBILITY_"
FLAGS="admitted group_only map_includes asset_includes action_mask_absent map_mask_absent suppressed".split()
COUNTS="bindings candidate_bindings candidate_controls grouped empty_group matching_bindings matching_controls resolved_exact resolved_total overrides empty_paths users users_scheme users_paired users_group users_paired_group users_missing".split()
STATUS="OBSERVED|NOT_EXACT_SOURCE|NO_ASSET_MASK|BOUND|COMPOSITE_UNSUPPORTED|UNAVAILABLE"
PAT=re.compile(P+r"DEVICE run=([0-9]+-[0-9]+) ordinal=([1-8]) source=(MOUSE|TOUCHSCREEN) action=(POINT|CLICK) status=("+STATUS+r")"
    +"".join(" "+k+r"=(true|false)" for k in FLAGS)
    +"".join(" "+k+r"=([0-9]{1,3})" for k in COUNTS))
COMPLETE=re.compile(P+r"COMPLETE run=([0-9]+-[0-9]+) devices=([0-8])")
def suppressed(q):
    return (all(q[k] for k in ("group_only","map_includes","asset_includes","action_mask_absent","map_mask_absent"))
        and q["candidate_controls"]>0 and q["candidate_bindings"]>0 and q["grouped"]==q["candidate_bindings"]
        and not any(q[k] for k in ("empty_group","matching_bindings","matching_controls","resolved_exact")))
def valid(q):
    if q["admitted"]!=(q["status"]=="OBSERVED"):return False
    if not q["admitted"]:return not q["suppressed"]
    return (0<q["bindings"]<=64 and q["candidate_bindings"]<=q["bindings"]
        and q["grouped"]+q["empty_group"]==q["candidate_bindings"]
        and q["matching_bindings"]<=q["candidate_bindings"]
        and q["matching_controls"]<=q["candidate_controls"]<=64
        and bool(q["candidate_bindings"])==bool(q["candidate_controls"])
        and bool(q["matching_bindings"])==bool(q["matching_controls"])
        and q["resolved_exact"]<=q["resolved_total"]<=256
        and max(q["overrides"],q["empty_paths"])<=q["bindings"]
        and q["users_paired_group"]<=min(q["users_group"],q["users_paired"])
        and max(q["users_scheme"],q["users_paired"])<=q["users"]<=64
        and max(q["users_group"],q["users_missing"])<=q["users_scheme"]
        and (q["group_only"] or not(q["users_group"] or q["users_paired_group"]))
        and q["suppressed"]==suppressed(q))
def parse(log,run,pid):
    rows=[];complete=None;bc=None;bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or type(pid) is not int or pid<=0 or int(m[1])!=pid or m[2].strip()!="Unity":continue
        s=m[3].strip()
        b=BINDING_COMPLETE.fullmatch(s)
        if b:
            if b[1]!=run or bc is not None:bad+=1
            else:bc=int(b[2])
        if not s.startswith(P):continue
        if bc is None or complete is not None:bad+=1;continue
        r=PAT.fullmatch(s)
        if r and r[1]==run and len(rows)<16:
            v=r.groups();q=dict(ordinal=int(v[1]),source=v[2],action=v[3],status=v[4])
            q.update({k:x=="true" for k,x in zip(FLAGS,v[5:12])})
            q.update({k:int(x) for k,x in zip(COUNTS,v[12:])})
            if (q["ordinal"],q["action"])!=(len(rows)//2+1,"POINT" if len(rows)%2==0 else "CLICK") or q["ordinal"]>bc or not valid(q):bad+=1
            rows.append(q);continue
        r=COMPLETE.fullmatch(s)
        if r and r[1]==run and int(r[2])==bc and len(rows)==2*bc:
            complete=bc;continue
        bad+=1
    return dict(rows=rows,complete=complete,binding_complete=bc,bad=bad)
def audit(full,prefix,run,pid,case,binding):
    pre=parse(prefix,run,pid);q=parse(full,run,pid)
    history=bool(case in ("touch","mouse") and binding.get("run_id")==run and binding.get("trial")==case
        and binding.get("binding_history_admitted") and prefix and full.startswith(prefix)
        and not(pre["bad"] or q["bad"] or pre["rows"]) and pre["complete"] is None and pre["binding_complete"] is None
        and q["complete"] is not None and len(binding.get("devices",[]))==2*q["complete"])
    if history:
        for r,b in zip(q["rows"],binding["devices"]):
            if any(r[k]!=b[k] for k in ("ordinal","source","action")):history=False;break
            if r["admitted"] and not(b["status"]=="OBSERVED" and b["action_enabled"] and b["asset_mask"]
                and r["bindings"]==b["bindings"] and r["resolved_exact"]==b["exact_controls"] and r["resolved_total"]==b["controls"]
                and r["asset_includes"]==(b["asset"] in ("INCLUDED","UNRESTRICTED"))
                and r["map_includes"]==(b["map"] in ("INCLUDED","UNRESTRICTED"))
                and r["action_mask_absent"]==not_bool(b["action_mask"]) and r["map_mask_absent"]==not_bool(b["map_mask"])):
                history=False;break
    rows=q["rows"] if history else []
    isolated=bool(history and binding.get("source_device_isolated") and binding.get("source_device_final_resolved")
        and len(rows)==2 and all(r["source"]==("TOUCHSCREEN" if case=="touch" else "MOUSE") for r in rows))
    paired=bool(isolated and all(r["admitted"] for r in rows))
    both=bool(paired and all(r["suppressed"] for r in rows))
    user=bool(paired and all(r["users"]==r["users_scheme"]==r["users_paired_group"]==1 for r in rows))
    outcome="UNADMITTED"
    if paired:
        outcome=("BOTH_GROUPED_CANDIDATES_EXCLUDED_BY_PUBLIC_MASK_MATCH" if both else
            "PARTIAL_GROUPED_EXCLUSION" if any(r["suppressed"] for r in rows) else
            "EXPECTED_PATH_CANDIDATE_ABSENT" if any(r["candidate_controls"]==0 for r in rows) else
            "OTHER_OR_UNRESOLVED")
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,eligibility_history_admitted=history,
        source_device_isolated=isolated,paired_eligibility_admitted=paired,read_only_helper=True,final_only_metadata=True,
        both_grouped_candidates_excluded_by_public_mask_match=both,
        each_action_has_one_exact_associated_paired_matching_scheme_user=user,
        same_user_across_actions_verified=False,outcome=outcome,device_rows=rows,malformed=pre["bad"]+q["bad"],
        internal_resolver_causality_verified=False,event_time_mask_causality_verified=False,live_mask_writer_verified=False,
        live_mask_changed=False,live_input_repair_verified=False,original_menu_repair_verified=False,
        white_mesh_repair_verified=False,physical_device_tested=False)
def not_bool(v):return not v
def self_test():
    run="123-1";pid=321
    def l(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    pre=l("RAFT_PROOF_BINDING_ROUTER run=123-1 seq=1 outcome=SUBSCRIBED phase=UNKNOWN")
    bc=l("RAFT_PROOF_BINDING_COMPLETE run=123-1 devices=1")
    flags=dict.fromkeys(FLAGS,"true")
    counts=dict(bindings=2,candidate_bindings=1,candidate_controls=1,grouped=1,empty_group=0,matching_bindings=0,
        matching_controls=0,resolved_exact=0,resolved_total=0,overrides=0,empty_paths=0,users=1,users_scheme=1,
        users_paired=1,users_group=1,users_paired_group=1,users_missing=0)
    def row(action,**changes):
        v=dict(flags,**counts);v.update(changes)
        return l(P+"DEVICE run=123-1 ordinal=1 source=TOUCHSCREEN action="+action+" status="+v.pop("status","OBSERVED")+
            "".join(" "+k+"="+str(v[k]) for k in FLAGS+COUNTS))
    point=row("POINT");click=row("CLICK");end=l(P+"COMPLETE run=123-1 devices=1")
    def bind(action):return dict(ordinal=1,source="TOUCHSCREEN",action=action,status="OBSERVED",action_enabled=True,
        asset_mask=True,action_mask=False,map_mask=False,asset="INCLUDED",map="INCLUDED",bindings=2,exact_controls=0,controls=0)
    b=dict(run_id=run,trial="touch",binding_history_admitted=True,source_device_isolated=True,source_device_final_resolved=True,devices=[bind("POINT"),bind("CLICK")])
    good=pre+bc+point+click+end
    def a(s=good,binding=b,p=pre,case="touch"):return audit(s,p,run,pid,case,binding)
    q=a();assert q["both_grouped_candidates_excluded_by_public_mask_match"] and q["each_action_has_one_exact_associated_paired_matching_scheme_user"]
    assert not q["same_user_across_actions_verified"] and not q["internal_resolver_causality_verified"]
    assert a(pre+bc+point+row("CLICK",suppressed="false",candidate_bindings=0,candidate_controls=0,grouped=0)+end)["outcome"]=="PARTIAL_GROUPED_EXCLUSION"
    assert a(good.replace(" users=1 users_scheme=1 users_paired=1 users_group=1 users_paired_group=1"," users=0 users_scheme=0 users_paired=0 users_group=0 users_paired_group=0"))["both_grouped_candidates_excluded_by_public_mask_match"]
    assert not a(good.replace("grouped=1","grouped=2"))["eligibility_history_admitted"]
    assert not a(good.replace("matching_bindings=0","matching_bindings=1"))["eligibility_history_admitted"]
    assert not a(good.replace("suppressed=true","suppressed=false"))["eligibility_history_admitted"]
    assert not a(good.replace("users_paired_group=1","users_paired_group=2"))["eligibility_history_admitted"]
    assert not a(good.replace("ordinal=1","ordinal=2"))["eligibility_history_admitted"]
    assert not a(pre+bc+click+point+end)["eligibility_history_admitted"]
    assert not a(pre+point+bc+click+end)["eligibility_history_admitted"]
    assert not a(good+end)["eligibility_history_admitted"]
    assert not a(good.replace("run=123-1 ordinal","run=123-2 ordinal"))["eligibility_history_admitted"]
    assert not a(good.replace("321 322","322 322"))["eligibility_history_admitted"]
    assert not a(good,binding=dict(b,binding_history_admitted=False))["eligibility_history_admitted"]
    assert not a(good,binding=dict(b,devices=[dict(bind("POINT"),controls=1),bind("CLICK")]))["eligibility_history_admitted"]
    assert not a(good,binding=dict(b,devices=[dict(bind("POINT"),map_mask=True),bind("CLICK")]))["eligibility_history_admitted"]
    assert not a(good,p=pre+bc)["eligibility_history_admitted"]
    q=a(pre+bc+row("POINT",status="COMPOSITE_UNSUPPORTED",admitted="false",suppressed="false")+click+end)
    assert q["eligibility_history_admitted"] and not q["paired_eligibility_admitted"]
    q=a(pre+bc.replace("devices=1","devices=0")+end.replace("devices=1","devices=0"),binding=dict(b,trial="mouse",devices=[],source_device_isolated=False,source_device_final_resolved=False),case="mouse")
    assert q["eligibility_history_admitted"] and not q["paired_eligibility_admitted"]
    print("RAFT_ORIGINAL_ELIGIBILITY_SELF_TEST cases=20")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
