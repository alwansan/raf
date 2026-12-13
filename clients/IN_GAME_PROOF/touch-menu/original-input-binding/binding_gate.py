#!/usr/bin/env python3
"""Final-only resolved control evidence and bounded route observations.
No device identity or per-event linkage is inferred from router totals.
"""
import re,sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"original-input-system-traffic"))
from traffic_gate import PAT as TRAFFIC
P="RAFT_PROOF_BINDING_"
B="(true|false)"
N="([0-9]{1,5})"
DEVICE=re.compile(P+r"DEVICE run=([0-9]+-[0-9]+) ordinal=([1-8]) source=(MOUSE|TOUCHSCREEN) action=(POINT|CLICK)"
    +r" added="+B+r" enabled="+B+r" native="+B+r" early_raw="+N+r" early_handled="+N
    +r" late_row="+B+r" late_raw="+N+r" late_handled="+N
    +r" status=(OBSERVED|SOURCE_UNAVAILABLE|NO_REFERENCE|NO_ACTION|BOUND|UNAVAILABLE)"
    +r" kind=(BUTTON|VALUE|PASS_THROUGH|UNKNOWN) action_enabled="+B
    +r" bindings="+N+r" controls="+N+r" source_controls="+N+r" exact_controls="+N+r" active_exact="+B
    +r" map=(NA|UNRESTRICTED|INCLUDED|EXCLUDED) asset=(NA|UNRESTRICTED|INCLUDED|EXCLUDED)"
    +r" action_mask="+B+r" map_mask="+B+r" asset_mask="+B)
COMPLETE=re.compile(P+r"COMPLETE run=([0-9]+-[0-9]+) devices=([0-8])")
ROUTER=re.compile(P+r"ROUTER run=([0-9]+-[0-9]+) seq=([0-9]{1,2}) outcome=(SUBSCRIBED|UNSUBSCRIBED|UI_PRESERVED|GAMEPLAY_CONSUMED|SUSPENDED|ALREADY_HANDLED|DECODE_UNAVAILABLE|NON_STATE|ZERO_ID|OVERFLOW) phase=(UNKNOWN|BEGAN|ENDED|CANCELED|MOVED|STATIONARY|OTHER)")
LIFECYCLE=("SUBSCRIBED","UNSUBSCRIBED")
UNDECODED=("ALREADY_HANDLED","DECODE_UNAVAILABLE","NON_STATE","ZERO_ID","OVERFLOW")
COMMON=("ordinal","source","added","enabled","native","early_raw","early_handled","late_row","late_raw","late_handled")
def parse(log,run,pid):
    routes=[];rows=[];complete=None;final_count=0;bad=route_bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or type(pid) is not int or pid<=0 or int(m[1])!=pid or m[2].strip()!="Unity":continue
        s=m[3].strip()
        f=TRAFFIC.fullmatch(s)
        if f and f[1]==run and f[2]=="AFTER" and f[3]=="6":final_count+=1
        if not s.startswith(P):continue
        r=ROUTER.fullmatch(s)
        if s.startswith(P+"ROUTER"):
            if not r or r[1]!=run or len(routes)>=33 or int(r[2])!=len(routes)+1:
                route_bad+=1;continue
            outcome,phase=r[3],r[4]
            if (outcome in LIFECYCLE+UNDECODED)!=(phase=="UNKNOWN") or outcome=="OVERFLOW":
                route_bad+=1
            routes.append(dict(seq=int(r[2]),outcome=outcome,phase=phase))
            continue
        if final_count!=1 or complete is not None:
            bad+=1;continue
        r=DEVICE.fullmatch(s)
        if r and r[1]==run and len(rows)<16:
            v=r.groups()
            q=dict(ordinal=int(v[1]),source=v[2],action=v[3],
                added=v[4]=="true",enabled=v[5]=="true",native=v[6]=="true",
                early_raw=int(v[7]),early_handled=int(v[8]),late_row=v[9]=="true",
                late_raw=int(v[10]),late_handled=int(v[11]),status=v[12],kind=v[13],
                action_enabled=v[14]=="true",bindings=int(v[15]),controls=int(v[16]),
                source_controls=int(v[17]),exact_controls=int(v[18]),active_exact=v[19]=="true",
                map=v[20],asset=v[21],action_mask=v[22]=="true",map_mask=v[23]=="true",asset_mask=v[24]=="true")
            if (q["ordinal"],q["action"])!=(len(rows)//2+1,"POINT" if len(rows)%2==0 else "CLICK"):
                bad+=1
            if q["early_raw"]<1 or q["early_raw"]>65535 or q["early_handled"]>q["early_raw"] or q["late_raw"]>65535 or q["late_handled"]>q["late_raw"]:bad+=1
            if not q["late_row"] and (q["late_raw"] or q["late_handled"]):bad+=1
            if not 0<=q["exact_controls"]<=q["source_controls"]<=q["controls"]<=256 or q["bindings"]>256:bad+=1
            if q["status"]=="OBSERVED" and (not q["added"] or q["kind"]=="UNKNOWN"):bad+=1
            if q["active_exact"] and not q["exact_controls"]:bad+=1
            if len(rows)%2 and any(q[k]!=rows[-1][k] for k in COMMON):bad+=1
            rows.append(q);continue
        r=COMPLETE.fullmatch(s)
        if r and r[1]==run and len(rows)==2*int(r[2]):
            complete=int(r[2]);continue
        bad+=1
    return dict(rows=rows,complete=complete,final_count=final_count,bad=bad,routes=routes,route_bad=route_bad)
def audit(full,prefix,run,pid,case,traffic):
    pre=parse(prefix,run,pid);q=parse(full,run,pid)
    h=bool(case in ("touch","mouse") and traffic.get("run_id")==run and traffic.get("trial")==case
        and traffic.get("traffic_history_admitted") and traffic.get("complete_six_after_samples")
        and prefix and full.startswith(prefix))
    before=traffic.get("before") or {};after=traffic.get("after") or []
    final=after[-1] if len(after)==6 else {}
    raw=bool(h and traffic.get("raw_observation_admitted") and before and final)
    counts_exact=False
    if raw and q["complete"] is not None:
        counts_exact=all(
            sum(x["early_raw"] for x in q["rows"][::2] if x["source"]==source)==final[d]["raw"] and
            sum(x["early_handled"] for x in q["rows"][::2] if x["source"]==source)==final[d]["handled"]
            for d,source in (("mouse","MOUSE"),("touch","TOUCHSCREEN")))
    admitted=bool(raw and traffic.get("action_observation_admitted") and traffic.get("exact_candidate_at_edges")
        and counts_exact and q["final_count"]==1 and q["complete"] is not None
        and not(pre["bad"] or q["bad"] or pre["rows"] or pre["complete"] is not None or pre["final_count"]))
    # Reading controls is final-only. A nonempty final binding does not prove
    # that it was resolved identically before or during the earlier gesture.
    empty_pre=bool(raw and all(before[d]["raw"]==0 for d in ("mouse","touch")))
    target="TOUCHSCREEN" if case=="touch" else "MOUSE"
    devices=q["rows"][::2] if admitted else []
    isolated=bool(admitted and empty_pre and len(devices)==1 and devices[0]["source"]==target
        and devices[0]["early_raw"]==traffic["source_raw_delta"]["raw"])
    resolved=bool(isolated and all(x["status"]=="OBSERVED" and x["action_enabled"] for x in q["rows"]))
    point=q["rows"][0] if resolved else None
    click=q["rows"][1] if resolved else None
    routes_ok=bool(h and not(pre["route_bad"] or q["route_bad"])
        and q["routes"][:len(pre["routes"])]==pre["routes"])
    route_post=q["routes"][len(pre["routes"]):] if routes_ok else []
    lifecycle_pre=[x["outcome"] for x in pre["routes"] if x["outcome"] in LIFECYCLE] if routes_ok else []
    stable_subscriber=bool(routes_ok and lifecycle_pre==["SUBSCRIBED"]
        and all(x["outcome"] not in LIFECYCLE for x in route_post))
    route_events=[x for x in route_post if x["outcome"] not in LIFECYCLE]
    pair=bool(raw and routes_ok and stable_subscriber and empty_pre and case=="touch"
        and not any(x["outcome"] not in LIFECYCLE for x in pre["routes"])
        and traffic["source_raw_delta"]["raw"]==2 and final["mouse"]["raw"]==0
        and len(route_events)==2 and [x["phase"] for x in route_events]==["BEGAN","ENDED"])
    outcome="UNADMITTED"
    if pair:
        decisions=[x["outcome"] for x in route_events]
        outcome=("UI_PRESERVED_BOTH" if decisions==["UI_PRESERVED"]*2 else
            "GAMEPLAY_CONSUMED_BOTH" if decisions==["GAMEPLAY_CONSUMED"]*2 else
            "SUSPENDED_BOTH" if decisions==["SUSPENDED"]*2 else "MIXED")
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,
        binding_history_admitted=admitted,final_only_metadata=True,binding_at_event_time_verified=False,
        source_device_isolated=isolated,source_device_final_resolved=resolved,
        point_exact_controls=point["exact_controls"] if point else None,
        click_exact_controls=click["exact_controls"] if click else None,
        resolved_point_missing=bool(resolved and point["exact_controls"]==0),
        resolved_click_missing=bool(resolved and click["exact_controls"]==0),
        source_device_count=len(devices),raw_totals_reconciled=counts_exact,
        devices=q["rows"] if admitted else [],binding_malformed=pre["bad"]+q["bad"],
        router_history_admitted=routes_ok,router_subscribed_pre=stable_subscriber,
        router_pre_rows=len(pre["routes"]),router_rows=len(q["routes"]),
        router_malformed=pre["route_bad"]+q["route_bad"],
        router_post=route_post,router_two_phase_aggregate_admitted=pair,router_outcome=outcome,
        router_device_identity_linked=False,per_event_causality_verified=False,
        original_menu_repair_verified=False,white_mesh_repair_verified=False,physical_device_tested=False)
def self_test():
    run="123-1";pid=321
    def l(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    def r(n,outcome,phase):return l(P+f"ROUTER run={run} seq={n} outcome={outcome} phase={phase}")
    def device(action,exact=0,source="TOUCHSCREEN",raw=2):
        return l(P+f"DEVICE run={run} ordinal=1 source={source} action={action} added=true enabled=true native=true early_raw={raw} early_handled=0 late_row=true late_raw={raw} late_handled=0 status=OBSERVED kind=PASS_THROUGH action_enabled=true bindings=2 controls=3 source_controls={exact} exact_controls={exact} active_exact=false map=UNRESTRICTED asset=INCLUDED action_mask=false map_mask=false asset_mask=false")
    def traffic_sample():
        s="RAFT_PROOF_TRAFFIC_SAMPLE run=123-1 stage=AFTER seq=6 frame=10 current=true stable=true candidate=true association=OTHER_SCENE slot=EXACT_VIRTUAL_SLOT lineage=OTHER_BASE module_origin=OTHER_ASSEMBLY process_origin=OTHER_ASSEMBLY declaration=SELF point_ref=ENABLED click_ref=ENABLED tracking=true raw_valid=true"
        for d in ("mouse","touch"):
            for k in ("devices","raw","handled","rows","point","down","up","other","positive"):s+=" "+d+"_"+k+"=0"
        return l(s)
    pre=r(1,"SUBSCRIBED","UNKNOWN")
    def complete(n=1):return l(P+f"COMPLETE run={run} devices={n}")
    before={d:dict(raw=0,handled=0) for d in ("mouse","touch")}
    after=dict(mouse=dict(raw=0,handled=0),touch=dict(raw=2,handled=0))
    t=dict(run_id=run,trial="touch",traffic_history_admitted=True,complete_six_after_samples=True,raw_observation_admitted=True,
        action_observation_admitted=True,exact_candidate_at_edges=True,before=before,after=[after]*6,source_raw_delta=dict(raw=2,handled=0))
    def check(s,p=pre,traffic=t,case="touch"):return audit(s,p,run,pid,case,traffic)
    body=r(2,"UI_PRESERVED","BEGAN")+r(3,"UI_PRESERVED","ENDED")+traffic_sample()+device("POINT")+device("CLICK")+complete()
    good=pre+body
    q=check(good)
    assert q["binding_history_admitted"] and q["source_device_isolated"] and q["resolved_point_missing"] and q["resolved_click_missing"] and q["router_outcome"]=="UI_PRESERVED_BOTH"
    q=check(good.replace("UI_PRESERVED","GAMEPLAY_CONSUMED"));assert q["router_outcome"]=="GAMEPLAY_CONSUMED_BOTH"
    assert check(good.replace("UI_PRESERVED","SUSPENDED"))["router_outcome"]=="SUSPENDED_BOTH"
    assert check(good.replace("phase=ENDED","phase=MOVED"))["router_outcome"]=="UNADMITTED"
    assert not check(good.replace("seq=3 outcome","seq=4 outcome"))["router_history_admitted"]
    assert not check(good+r(4,"OVERFLOW","UNKNOWN"))["router_history_admitted"]
    assert not check(good.replace("run=123-1 ordinal","run=123-2 ordinal"))["binding_history_admitted"]
    assert not check(good.replace("action=CLICK","action=POINT"))["binding_history_admitted"]
    assert not check(good.replace("early_raw=2","early_raw=1"))["binding_history_admitted"]
    assert not check(good.replace("late_handled=0","late_handled=3"))["binding_history_admitted"]
    assert not check(good.replace("devices=1\n","devices=2\n"))["binding_history_admitted"]
    assert not check(good.replace(traffic_sample(),""))["binding_history_admitted"]
    assert not check(good+complete())["binding_history_admitted"]
    assert not check(good,traffic=dict(t,traffic_history_admitted=False))["binding_history_admitted"]
    assert not check(good.replace("321 322","322 322"))["binding_history_admitted"]
    q=check(pre+r(2,"UI_PRESERVED","BEGAN")+r(3,"UI_PRESERVED","ENDED")+traffic_sample()+device("POINT",1)+device("CLICK",2)+complete())
    assert q["source_device_final_resolved"] and q["point_exact_controls"]==1 and q["click_exact_controls"]==2 and not q["resolved_point_missing"]
    q=check(traffic_sample()+complete(0),p="",traffic=t);assert not q["binding_history_admitted"]
    mt=dict(t,trial="mouse",after=[before]*6,source_raw_delta=dict(raw=0,handled=0))
    q=check(pre+traffic_sample()+complete(0),traffic=mt,case="mouse")
    assert q["binding_history_admitted"] and not q["source_device_isolated"] and not q["source_device_final_resolved"] and q["router_outcome"]=="UNADMITTED"
    print("RAFT_ORIGINAL_BINDING_SELF_TEST cases=18")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
