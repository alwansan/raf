#!/usr/bin/env python3
"""Join final read-only path resolution to the same admitted original device/action rows."""
import re,sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"input-mask-eligibility"))
from eligibility_gate import COMPLETE as ELIGIBILITY_COMPLETE
P="RAFT_PROOF_PATH_RESOLUTION_"
FLAGS="admitted find_matches_same find_live_same".split()
COUNTS="bindings empty overrides find_bindings match_bindings find_all match_all find_role match_role find_legacy match_legacy find_top match_top live_all live_role".split()
STATUS="OBSERVED|NOT_EXACT_SOURCE|BOUND|COMPOSITE_UNSUPPORTED|UNAVAILABLE"
PAT=re.compile(P+r"DEVICE run=([0-9]+-[0-9]+) ordinal=([1-8]) source=(MOUSE|TOUCHSCREEN) action=(POINT|CLICK) status=("+STATUS+r")"
    +"".join(" "+k+r"=(true|false)" for k in FLAGS)
    +"".join(" "+k+r"=([0-9]{1,4})" for k in COUNTS))
COMPLETE=re.compile(P+r"COMPLETE run=([0-9]+-[0-9]+) devices=([0-8])")
def valid(q):
    if q["admitted"]!=(q["status"]=="OBSERVED"):return False
    if not q["admitted"]:return not(q["find_matches_same"] or q["find_live_same"])
    return (0<q["bindings"]<=64 and max(q["empty"],q["overrides"])<=q["bindings"]
        and max(q["find_bindings"],q["match_bindings"])<=q["bindings"]-q["empty"]
        and bool(q["find_bindings"])==bool(q["find_all"]) and bool(q["match_bindings"])==bool(q["match_all"])
        and q["find_role"]<=q["find_all"]<=513 and q["match_role"]<=q["match_all"]<=513 and q["live_role"]<=q["live_all"]<=513
        and max(q["find_legacy"],q["find_top"])<=q["find_role"]<=q["find_legacy"]+q["find_top"]
        and max(q["match_legacy"],q["match_top"])<=q["match_role"]<=q["match_legacy"]+q["match_top"]
        and q["find_role"]<=64 and q["match_role"]<=64 and q["live_role"]<=64
        and (not q["find_matches_same"] or all(q["find_"+k]==q["match_"+k] for k in ("all","role","legacy","top")))
        and (not q["find_live_same"] or all(q["find_"+k]==q["live_"+k] for k in ("all","role"))))
def parse(log,run,pid):
    rows=[];complete=None;ec=None;bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or type(pid) is not int or pid<=0 or int(m[1])!=pid or m[2].strip()!="Unity":continue
        s=m[3].strip()
        b=ELIGIBILITY_COMPLETE.fullmatch(s)
        if b:
            if b[1]!=run or ec is not None:bad+=1
            else:ec=int(b[2])
        if not s.startswith(P):continue
        if ec is None or complete is not None:bad+=1;continue
        r=PAT.fullmatch(s)
        if r and r[1]==run and len(rows)<16:
            v=r.groups();q=dict(ordinal=int(v[1]),source=v[2],action=v[3],status=v[4])
            q.update({k:x=="true" for k,x in zip(FLAGS,v[5:8])})
            q.update({k:int(x) for k,x in zip(COUNTS,v[8:])})
            if (q["ordinal"],q["action"])!=(len(rows)//2+1,"POINT" if len(rows)%2==0 else "CLICK") or q["ordinal"]>ec or not valid(q):bad+=1
            rows.append(q);continue
        r=COMPLETE.fullmatch(s)
        if r and r[1]==run and int(r[2])==ec and len(rows)==2*ec:
            complete=ec;continue
        bad+=1
    return dict(rows=rows,complete=complete,eligibility_complete=ec,bad=bad)
def audit(full,prefix,run,pid,case,binding,eligibility):
    pre=parse(prefix,run,pid);q=parse(full,run,pid)
    history=bool(case in ("touch","mouse") and all(x.get("run_id")==run and x.get("trial")==case for x in (binding,eligibility))
        and binding.get("binding_history_admitted") and eligibility.get("eligibility_history_admitted")
        and prefix and full.startswith(prefix) and not(pre["bad"] or q["bad"] or pre["rows"])
        and pre["complete"] is None and pre["eligibility_complete"] is None and q["complete"] is not None
        and len(binding.get("devices",[]))==len(eligibility.get("device_rows",[]))==2*q["complete"])
    if history:
        for r,b,e in zip(q["rows"],binding["devices"],eligibility["device_rows"]):
            if any(r[k]!=b[k] or r[k]!=e[k] for k in ("ordinal","source","action")):history=False;break
            if r["admitted"] and not(b["status"]=="OBSERVED" and b["action_enabled"] and r["bindings"]==b["bindings"]
                and r["live_all"]==b["source_controls"] and b["exact_controls"]<=r["live_role"]<=b["source_controls"]):
                history=False;break
            if r["admitted"] and e["admitted"] and not(r["bindings"]==e["bindings"] and r["empty"]==e["empty_paths"]
                and r["overrides"]==e["overrides"] and r["live_role"]>=e["resolved_exact"]):
                history=False;break
    rows=q["rows"] if history else []
    isolated=bool(history and binding.get("source_device_isolated") and binding.get("source_device_final_resolved")
        and len(rows)==2 and all(r["source"]==("TOUCHSCREEN" if case=="touch" else "MOUSE") for r in rows))
    paired=bool(isolated and all(r["admitted"] for r in rows))
    outcome="UNADMITTED"
    if paired:
        if all(r["find_role"]>0 and r["live_role"]==0 for r in rows):outcome="BOTH_EXPECTED_ROLES_FOUND_BUT_NOT_LIVE"
        elif all(r["find_role"]==0 for r in rows):outcome="BOTH_EXPECTED_ROLES_NOT_FOUND"
        elif all(r["find_role"]>0 and r["live_role"]>0 for r in rows):outcome="BOTH_EXPECTED_ROLES_FOUND_AND_LIVE"
        else:outcome="MIXED_OR_PARTIAL"
    misses=[r["action"] for r in rows if r["admitted"] and r["find_role"]>0 and r["match_role"]==0]
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,path_resolution_history_admitted=history,
        source_device_isolated=isolated,paired_path_resolution_admitted=paired,read_only_helper=True,final_only_metadata=True,
        outcome=outcome,device_rows=rows,malformed=pre["bad"]+q["bad"],public_match_role_false_negative_actions=misses,
        mask_causality_confirmed=False,event_time_resolution_verified=False,live_input_repair_verified=False,
        original_menu_repair_verified=False,white_mesh_repair_verified=False,physical_device_tested=False)
def self_test():
    run="123-1";pid=321
    def l(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    pre=l("RAFT_PROOF_BINDING_ROUTER run=123-1 seq=1 outcome=SUBSCRIBED phase=UNKNOWN")
    ec=l("RAFT_PROOF_ELIGIBILITY_COMPLETE run=123-1 devices=1")
    flags=dict(admitted="true",find_matches_same="false",find_live_same="false")
    counts=dict(bindings=2,empty=0,overrides=0,find_bindings=1,match_bindings=1,find_all=10,match_all=1,
        find_role=10,match_role=0,find_legacy=10,match_legacy=0,find_top=0,match_top=0,live_all=0,live_role=0)
    def row(action,**changes):
        v=dict(flags,**counts);v.update(changes)
        return l(P+"DEVICE run=123-1 ordinal=1 source=TOUCHSCREEN action="+action+" status="+v.pop("status","OBSERVED")+
            "".join(" "+k+"="+str(v[k]) for k in FLAGS+COUNTS))
    point=row("POINT");click=row("CLICK");end=l(P+"COMPLETE run=123-1 devices=1")
    def bind(action):return dict(ordinal=1,source="TOUCHSCREEN",action=action,status="OBSERVED",action_enabled=True,
        bindings=2,source_controls=0,exact_controls=0)
    def elig(action):return dict(ordinal=1,source="TOUCHSCREEN",action=action,admitted=True,bindings=2,empty_paths=0,overrides=0,resolved_exact=0)
    b=dict(run_id=run,trial="touch",binding_history_admitted=True,source_device_isolated=True,source_device_final_resolved=True,devices=[bind("POINT"),bind("CLICK")])
    e=dict(run_id=run,trial="touch",eligibility_history_admitted=True,device_rows=[elig("POINT"),elig("CLICK")])
    good=pre+ec+point+click+end
    def a(s=good,binding=b,eligibility=e,p=pre,case="touch"):return audit(s,p,run,pid,case,binding,eligibility)
    q=a();assert q["paired_path_resolution_admitted"] and q["outcome"]=="BOTH_EXPECTED_ROLES_FOUND_BUT_NOT_LIVE" and q["public_match_role_false_negative_actions"]==["POINT","CLICK"] and not q["mask_causality_confirmed"]
    empty=dict(find_bindings=0,match_bindings=0,find_all=0,match_all=0,find_role=0,find_legacy=0,find_matches_same="true",find_live_same="true")
    assert a(pre+ec+row("POINT",**empty)+row("CLICK",**empty)+end)["outcome"]=="BOTH_EXPECTED_ROLES_NOT_FOUND"
    assert a(pre+ec+point+row("CLICK",**empty)+end)["outcome"]=="MIXED_OR_PARTIAL"
    live=dict(find_bindings=1,match_bindings=1,find_all=1,match_all=1,find_role=1,match_role=1,find_legacy=1,match_legacy=1,live_all=1,live_role=1,find_matches_same="true",find_live_same="true")
    assert a(pre+ec+row("POINT",**live)+row("CLICK",**live)+end,binding=dict(b,devices=[dict(bind("POINT"),source_controls=1,exact_controls=1),dict(bind("CLICK"),source_controls=1,exact_controls=1)]))["outcome"]=="BOTH_EXPECTED_ROLES_FOUND_AND_LIVE"
    for s in (good.replace("find_role=10","find_role=11"),good.replace("find_matches_same=false","find_matches_same=true"),
        good.replace("find_live_same=false","find_live_same=true"),good.replace("ordinal=1","ordinal=2"),pre+ec+click+point+end,
        pre+point+ec+click+end,good+end,good.replace("run=123-1 ordinal","run=123-2 ordinal"),good.replace("321 322","322 322"),
        good.replace("find_bindings=1","find_bindings=0")):
        assert not a(s)["path_resolution_history_admitted"]
    assert not a(binding=dict(b,binding_history_admitted=False))["path_resolution_history_admitted"]
    assert not a(eligibility=dict(e,eligibility_history_admitted=False))["path_resolution_history_admitted"]
    assert not a(binding=dict(b,devices=[dict(bind("POINT"),source_controls=1),bind("CLICK")]))["path_resolution_history_admitted"]
    assert not a(eligibility=dict(e,device_rows=[dict(elig("POINT"),overrides=1),elig("CLICK")]))["path_resolution_history_admitted"]
    assert not a(p=pre+ec)["path_resolution_history_admitted"]
    q=a(pre+ec+row("POINT",status="COMPOSITE_UNSUPPORTED",admitted="false")+click+end)
    assert q["path_resolution_history_admitted"] and not q["paired_path_resolution_admitted"]
    q=a(pre+ec.replace("devices=1","devices=0")+end.replace("devices=1","devices=0"),binding=dict(b,trial="mouse",devices=[],source_device_isolated=False,source_device_final_resolved=False),eligibility=dict(e,trial="mouse",device_rows=[]),case="mouse")
    assert q["path_resolution_history_admitted"] and not q["paired_path_resolution_admitted"]
    print("RAFT_ORIGINAL_PATH_RESOLUTION_SELF_TEST cases=21")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
