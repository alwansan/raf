#!/usr/bin/env python3
"""Admit lineage only within the verified original single-touch dispatch history."""
import sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"input-module-lineage"))
from pointer_lineage_receipt import classify,PREFIX,STAGES,FIELDS

def scoped(log,pid):
    if type(pid) is not int or pid<=0:return []
    out=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if m and int(m[1])==pid and m[2].strip()=="Unity":
            v=m[3].strip()
            if v.startswith((PREFIX,"RAFT_PROOF_POINTER_STATE ","RAFT_PROOF_POINTER_COMPLETE ")):out.append(v)
    return out

def paired(rows,run):
    if len(rows)!=9:return False
    for i,stage in enumerate(STAGES):
        if not rows[2*i].startswith("RAFT_PROOF_POINTER_STATE run="+run+" stage="+stage+" "):return False
        if not rows[2*i+1].startswith(PREFIX+"STATE run="+run+" stage="+stage+" "):return False
    return rows[-1]=="RAFT_PROOF_POINTER_COMPLETE run="+run

def audit_lineage(full,admitted,run,pid,after,final,dispatch,ptr):
    if not RUN.fullmatch(run):raise ValueError("run_identity")
    pre_empty=not scoped(admitted,pid)
    pairs=paired(scoped(full,pid),run)
    allowed=bool(final.get("original_history_admitted") is True and
        final.get("pre_dispatch_collector_bytes_exact") is True and
        final.get("pre_dispatch_admitted_prefix_exact") is True and
        dispatch.get("run_id")==run and dispatch.get("dispatch_attempts")==1 and
        dispatch.get("tap_transport_success") is True and
        ptr.get("run_id")==run and ptr.get("admitted") is True and
        ptr.get("original_dispatch_scope_admitted") is True and
        pre_empty and pairs)
    q=classify(full,run,pid if allowed else None,after if allowed else None)
    consistent=False
    if q["admitted"] and len(ptr.get("states",[]))==4:
        consistent=True
        for old,new in zip(ptr["states"],q["states"]):
            expected={"EXACT_STANDALONE":"STANDALONE","EXACT_TOUCH":"TOUCH"}.get(new["lineage"],"OTHER")
            if old["stage"]!=new["stage"] or old["module"]!=expected:consistent=False
            if expected=="OTHER" and old["cache"]:consistent=False
            if expected!="OTHER":
                if old["cache"]!=(new["cache_state"]=="READABLE"):consistent=False
                if old["cache"] and any(old[k]!=new[k] for k in FIELDS[:-1]):consistent=False
    if not consistent:
        q=classify("",run,None,None)
        q["status"]="NO_ADMITTED_ORIGINAL_LINEAGE"
    q.update(original_game=True,fixture_only=False,lineage_fixture_run=49034188722,
        original_history_admitted=final.get("original_history_admitted") is True,
        original_dispatch_scope_admitted=allowed,pre_dispatch_lineage_absent=pre_empty,
        paired_legacy_stages=pairs,legacy_consistent=consistent,
        dispatch_attempts=dispatch.get("dispatch_attempts"),menu_input_cause_confirmed=False)
    return q

def self_test():
    run="123-1";pid=321
    def line(v):return "12-11 00:00:00.001 321 322 I Unity : "+v+"\n"
    rows=[];states=[]
    for stage in STAGES:
        old=dict(stage=stage,module="OTHER",cache=False)
        old.update(dict.fromkeys(FIELDS[:-1],False));states.append(old)
        q=dict(lineage="DERIVED_STANDALONE",origin="PLAYER_SCRIPT",process_origin="UGUI",cache_state="READABLE",count=0)
        q.update(dict.fromkeys(FIELDS,False))
        if stage in ("POST_BEGIN","PRE_END"):
            q["count"]=1
            for k in ("present","left","eligible","press_exact","hit_exact"):q[k]=True
        def val(v):return str(v).lower() if type(v) is bool else str(v)
        rows.extend([line("RAFT_PROOF_POINTER_STATE run="+run+" stage="+stage+" module=OTHER"),
            line(PREFIX+"STATE run="+run+" stage="+stage+" "+" ".join(k+"="+val(v) for k,v in q.items()))])
    rows.append(line("RAFT_PROOF_POINTER_COMPLETE run="+run))
    log="".join(rows)
    f=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
    d=dict(run_id=run,dispatch_attempts=1,tap_transport_success=True)
    p=dict(run_id=run,admitted=True,original_dispatch_scope_admitted=True,states=states)
    def test(full=log,pre="",final=f,dispatch=d,ptr=p,after=pid):
        return audit_lineage(full,pre,run,pid,after,final,dispatch,ptr)
    assert test()["admitted"] and test()["legacy_consistent"]
    assert test()["status"]=="EXACT_INHERITED_PRESS_ELIGIBLE_RELEASED"
    assert not test(pre=rows[1])["admitted"]
    assert not test(full="".join(rows[1:]))["admitted"]
    assert not test(full="".join([rows[1],rows[0]]+rows[2:]))["admitted"]
    assert not test(full=log+rows[1])["admitted"]
    assert not test(after=322)["admitted"]
    for k in f:assert not test(final=dict(f,**{k:False}))["admitted"]
    assert not test(dispatch=dict(d,dispatch_attempts=2))["admitted"]
    assert not test(ptr=dict(p,admitted=False))["admitted"]
    assert not test(ptr=dict(p,states=[dict(s,module="STANDALONE") for s in states]))["admitted"]
    assert not test()["original_menu_handler_executed"] and not test()["menu_input_cause_confirmed"]
    print("RAFT_ORIGINAL_INPUT_LINEAGE_GATE_SELF_TEST cases=13")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
