#!/usr/bin/env python3
"""Bounded original input traffic receipt. Observation is not event causality."""
import re,sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"original-source-contrast"))
from source_gate import STATE,EDGE
P="RAFT_PROOF_TRAFFIC_"
FLAGS=("current","stable","candidate")
KINDS=("IDLE","BASE","TOUCH_DOWN","TOUCH_UP","MOUSE_DOWN","MOUSE_UP","AFTER")
FIELDS=("devices","raw","handled","rows","point","down","up","other","positive")
STATUS="EXACT_VIRTUAL_SLOT|INVALID_TYPE|METHOD_UNAVAILABLE|SLOT_NOT_EXACT|AMBIGUOUS|UNAVAILABLE"
LINEAGE="UNKNOWN|EXACT_STANDALONE|DERIVED_STANDALONE|EXACT_TOUCH|DERIVED_TOUCH|DERIVED_POINTER|OTHER_BASE"
PAT=re.compile(P+r"SAMPLE run=([0-9]+-[0-9]+) stage=("+"|".join(KINDS)+r") seq=([0-9]{1,4}) frame=([0-9]{1,9})"
    +"".join(" "+k+r"=(true|false)" for k in FLAGS)+r" association=(NONE|MENU_SCENE|OTHER_SCENE)"
    +r" slot=("+STATUS+r") lineage=("+LINEAGE+r") module_origin=(UNKNOWN|UGUI|PLAYER_SCRIPT|OTHER_ASSEMBLY)"
    +r" process_origin=(UNKNOWN|UGUI|PLAYER_SCRIPT|OTHER_ASSEMBLY) declaration=(UNKNOWN|SELF|INHERITED)"
    +r" point_ref=(NA|NO_REFERENCE|NO_ACTION|ENABLED|DISABLED) click_ref=(NA|NO_REFERENCE|NO_ACTION|ENABLED|DISABLED)"
    +r" tracking=(true|false) raw_valid=(true|false)"
    +"".join(" "+d+"_"+k+r"=([0-9]{1,6})" for d in ("mouse","touch") for k in FIELDS))
def parse(log,run,pid,allow_tail=False):
    rows=[];bad=0;pending=None;expected=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or type(pid) is not int or int(m[1])!=pid or m[2].strip()!="Unity":continue
        s=m[3].strip()
        a=STATE.fullmatch(s);e=EDGE.fullmatch(s)
        if a or e:
            if pending is not None:bad+=1
            expected+=1
            pending=(a[2],int(a[3]),None) if a else (e[1]+"_"+e[2],0,int(e[5]))
            if (a and a[1]!=run) or (e and e[6]!=run):bad+=1
            continue
        if not s.startswith(P):continue
        a=PAT.fullmatch(s)
        if not a or a[1]!=run or len(rows)>=240 or pending is None:
            bad+=1;pending=None;continue
        v=a.groups()
        q=dict(stage=v[1],seq=int(v[2]),frame=int(v[3]))
        q.update({k:x=="true" for k,x in zip(FLAGS,v[4:7])})
        q.update(zip(("association","slot","lineage","module_origin","process_origin","declaration","point_ref","click_ref"),v[7:15]))
        q.update(tracking=v[15]=="true",raw_valid=v[16]=="true")
        vals=list(map(int,v[17:]))
        for i,d in enumerate(("mouse","touch")):
            r=dict(zip(FIELDS,vals[i*len(FIELDS):(i+1)*len(FIELDS)]));q[d]=r
            if r["rows"]>8 or r["positive"]>r["rows"] or r["handled"]>r["raw"] or any(x>8*65535 for x in r.values()):bad+=1
            if not q["tracking"] and any(r[k] for k in ("rows","point","down","up","other","positive")):bad+=1
        if pending[:2]!=(q["stage"],q["seq"]) or (pending[2] is not None and pending[2]!=q["frame"]):bad+=1
        if rows and q["frame"]<rows[-1]["frame"]:bad+=1
        if q["stable"] and not q["current"]:bad+=1
        if not q["candidate"] and (q["point_ref"]!="NA" or q["click_ref"]!="NA" or q["tracking"]):bad+=1
        if q["tracking"] and not(q["current"] and q["stable"] and q["candidate"] and q["point_ref"]==q["click_ref"]=="ENABLED"):bad+=1
        if q["candidate"] and q["current"] and q["slot"]=="EXACT_VIRTUAL_SLOT" and (q["lineage"],q["module_origin"],q["process_origin"],q["declaration"])!=("OTHER_BASE","OTHER_ASSEMBLY","OTHER_ASSEMBLY","SELF"):bad+=1
        rows.append(q);pending=None
    if pending is not None and not allow_tail:bad+=1
    return dict(rows=rows,malformed=bad,expected=expected,trailing_unpaired=pending is not None)
def audit(full,prefix,run,pid,case,history,dispatch,source):
    pre=parse(prefix,run,pid,True);q=parse(full,run,pid)
    b=pre["rows"][-1] if pre["rows"] else None
    rows=q["rows"];post=rows[len(pre["rows"]):]
    s=case.upper()
    exact=bool(case in ("touch","mouse") and source.get("trial")==case and source.get("source_witness_admitted")
        and source.get("exact_unity_edge_pair_observed") and source.get("android_source_transport_admitted")
        and dispatch.get("dispatch_attempts")==1 and dispatch.get("tap_transport_success")
        and all(history.get(k) for k in ("original_history_admitted","pre_dispatch_collector_bytes_exact","pre_dispatch_admitted_prefix_exact"))
        and prefix and full.startswith(prefix) and not(pre["malformed"] or q["malformed"])
        and b and all(x["stage"]=="IDLE" for x in pre["rows"]) and rows[:len(pre["rows"])]==pre["rows"]
        and post and [x["stage"] for x in post if x["stage"].startswith(s+"_")]==[s+"_DOWN",s+"_UP"]
        and len([x for x in post if x["stage"]=="BASE"])==1)
    # A post-prefix idle sample can race with the dispatch. Do not use the
    # BASE row as baseline: it is taken after the input event was received.
    edges=[x for x in post if x["stage"] in KINDS[2:6]]
    after=[x for x in post if x["stage"]=="AFTER"]
    complete=bool(exact and [x["seq"] for x in after]==list(range(1,7)))
    f=after[-1] if after else None
    pair=[b]+post if exact else []
    identity=bool(exact and edges and all(x["current"] and x["stable"] for x in [b]+edges))
    candidate=bool(identity and all(x["candidate"] and x["slot"]=="EXACT_VIRTUAL_SLOT" for x in [b]+edges))
    not_candidate=bool(identity and all(not x["candidate"] for x in [b]+edges))
    raw_ok=bool(complete and all(x["raw_valid"] for x in pair)
        and all(y[d]["raw"]>=x[d]["raw"] and y[d]["handled"]>=x[d]["handled"]
                for x,y in zip(pair,pair[1:]) for d in ("mouse","touch")))
    tracking=bool(complete and candidate and all(x["tracking"] for x in pair)
        and all(y[d][k]>=x[d][k] for x,y in zip(pair,pair[1:]) for d in ("mouse","touch")
                for k in ("point","down","up","other","positive")))
    delta={k:f[case][k]-b[case][k] for k in ("raw","handled")} if raw_ok else None
    actions={k:f[case][k]-b[case][k] for k in ("point","down","up","other","positive")} if tracking else None
    # Zero observed at these subscriptions is NOT proof that no event existed.
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,
        traffic_history_admitted=exact,complete_six_after_samples=complete,
        identity_at_edges_stable=identity,exact_candidate_at_edges=candidate,
        different_type_at_edges=not_candidate,raw_observation_admitted=raw_ok,
        action_observation_admitted=tracking,source_raw_delta=delta,source_action_delta=actions,
        source_raw_observed=bool(delta and delta["raw"]>0),
        source_point_observed=bool(actions and actions["point"]>0),
        source_press_release_observed=bool(actions and actions["down"]>0 and actions["up"]>0),
        missing_traffic_not_proof_of_absence=True,per_event_causality_verified=False,
        physical_device_tested=False,white_mesh_repair_verified=False,
        prefix_samples=len(pre["rows"]),samples=len(rows),malformed_count=pre["malformed"]+q["malformed"],
        before=b if exact else None,edges=edges if exact else [],after=after if exact else [])
def self_test():
    run="123-1";pid=321
    def l(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    def row(stage,seq,frame,counts=False,kind="touch"):
        s=P+f"SAMPLE run={run} stage={stage} seq={seq} frame={frame} current=true stable=true candidate=true association=MENU_SCENE slot=EXACT_VIRTUAL_SLOT lineage=OTHER_BASE module_origin=OTHER_ASSEMBLY process_origin=OTHER_ASSEMBLY declaration=SELF point_ref=ENABLED click_ref=ENABLED tracking=true raw_valid=true"
        for d in ("mouse","touch"):
            v=(1,2,0,1,1,1,1,0,1) if counts and d==kind else (1,0,0,0,0,0,0,0,0)
            s+="".join(" "+d+"_"+k+"="+str(x) for k,x in zip(FIELDS,v))
        return l(s)
    def state(kind,seq=0):
        return l("RAFT_PROOF_SOURCE_STATE run="+run+" kind="+kind+" seq="+str(seq)+" menu_loaded=true menu_active=true route_alive=true route_active=true route_interactable=true argument_alive=true argument_active=false receiver_active=true selectable=12 buttons=8 input_fields=1 added=0 removed=0")
    def edge(mode,phase,frame):
        return l(f"RAFT_PROOF_SOURCE_EDGE mode={mode} phase={phase} hit=true touches={int(mode=='TOUCH')} frame={frame} run={run}")
    pre=state("IDLE")+row("IDLE",0,1)
    h=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
    d=dict(dispatch_attempts=1,tap_transport_success=True)
    def check(s,case="touch",prefix=pre,history=h,dispatch=d):
        return audit(s,prefix,run,pid,case,history,dispatch,dict(trial=case,source_witness_admitted=True,exact_unity_edge_pair_observed=True,android_source_transport_admitted=True))
    for case in ("touch","mouse"):
        mode=case.upper()
        good=pre+state("BASE")+row("BASE",0,2)+edge(mode,"DOWN",2)+row(mode+"_DOWN",0,2)+edge(mode,"UP",3)+row(mode+"_UP",0,3)
        good+="".join(state("AFTER",i)+row("AFTER",i,3+i,True,case) for i in range(1,7))
        q=check(good,case)
        assert q["traffic_history_admitted"] and q["exact_candidate_at_edges"] and q["source_raw_observed"] and q["source_press_release_observed"]
        assert not check(good.replace("stable=true","stable=false"),case)["action_observation_admitted"]
        assert not check(good.replace("raw_valid=true","raw_valid=false"),case)["raw_observation_admitted"]
        assert not check(good.replace("frame=3 current","frame=2 current"),case)["traffic_history_admitted"]
        assert not check(good.replace("seq=6 frame=9","seq=5 frame=9"),case)["traffic_history_admitted"]
        assert not check(good,case,history=dict(h,original_history_admitted=False))["traffic_history_admitted"]
        assert not check(good,case,dispatch=dict(d,dispatch_attempts=2))["traffic_history_admitted"]
        assert not check(good.replace("321 322","322 322"),case)["traffic_history_admitted"]
        assert not check(good+row("AFTER",6,9),case)["traffic_history_admitted"]
    print("RAFT_ORIGINAL_TRAFFIC_SELF_TEST cases=18")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
