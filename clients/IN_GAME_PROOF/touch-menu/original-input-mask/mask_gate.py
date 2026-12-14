#!/usr/bin/env python3
"""Bounded clone-only asset-mask contrast joined to admitted final binding evidence."""
import re,sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"original-input-binding"))
from binding_gate import COMPLETE as BINDING_COMPLETE
P="RAFT_PROOF_MASK_"
FLAGS=("admitted","baseline","restored","original_unchanged","disabled_clone","no_loss","mask_present")
TRIPLES=("point","click","total_point","total_click")
STATUS="OBSERVED|NOT_EXACT_SOURCE|NO_ASSET_MASK|BOUND|CLONE_NOT_EQUIVALENT|BASELINE_MISMATCH|CONTRAST_UNADMITTED|UNAVAILABLE"
PAT=re.compile(P+r"DEVICE run=([0-9]+-[0-9]+) ordinal=([1-8]) source=(MOUSE|TOUCHSCREEN) status=("+STATUS+r")"
    +"".join(" "+k+r"=(true|false)" for k in FLAGS)
    +"".join(" "+k+r"=([0-9]{1,3}),([0-9]{1,3}),([0-9]{1,3})" for k in TRIPLES))
COMPLETE=re.compile(P+r"COMPLETE run=([0-9]+-[0-9]+) devices=([0-8])")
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
        if r and r[1]==run and len(rows)<8:
            v=r.groups();q=dict(ordinal=int(v[1]),source=v[2],status=v[3])
            q.update({k:x=="true" for k,x in zip(FLAGS,v[4:11])})
            for i,k in enumerate(TRIPLES):q[k]=list(map(int,v[11+i*3:14+i*3]))
            if q["ordinal"]!=len(rows)+1 or q["ordinal"]>bc:bad+=1
            for k in ("point","click"):
                if any(not 0<=a<=b<=512 for a,b in zip(q[k],q["total_"+k])):bad+=1
            if q["admitted"]!=(q["status"]=="OBSERVED"):bad+=1
            if q["admitted"]:
                if not all(q[k] for k in FLAGS if k!="no_loss"):bad+=1
                if any(q[k][0]!=q[k][2] for k in TRIPLES):bad+=1
                if q["no_loss"] and any(q[k][1]<q[k][0] for k in TRIPLES):bad+=1
            rows.append(q);continue
        r=COMPLETE.fullmatch(s)
        if r and r[1]==run and int(r[2])==bc==len(rows):
            complete=bc;continue
        bad+=1
    return dict(rows=rows,complete=complete,binding_complete=bc,bad=bad)
def audit(full,prefix,run,pid,case,binding):
    pre=parse(prefix,run,pid);q=parse(full,run,pid)
    history=bool(case in ("touch","mouse") and binding.get("run_id")==run and binding.get("trial")==case
        and binding.get("binding_history_admitted") and prefix and full.startswith(prefix)
        and not(pre["bad"] or q["bad"] or pre["rows"])
        and pre["complete"] is None and pre["binding_complete"] is None
        and q["complete"] is not None and len(binding.get("devices",[]))==2*q["complete"])
    if history:
        for i,r in enumerate(q["rows"]):
            p,c=binding["devices"][2*i:2*i+2]
            if (p["ordinal"],c["ordinal"],p["source"],c["source"],p["action"],c["action"])!=(r["ordinal"],r["ordinal"],r["source"],r["source"],"POINT","CLICK"):
                history=False;break
            if r["admitted"] and not(p["status"]==c["status"]=="OBSERVED" and p["action_enabled"] and c["action_enabled"]
                and p["asset_mask"] and c["asset_mask"] and
                (r["point"][0],r["click"][0],r["total_point"][0],r["total_click"][0])==
                (p["exact_controls"],c["exact_controls"],p["controls"],c["controls"])):
                history=False;break
    rows=q["rows"] if history else []
    isolated=bool(history and binding.get("source_device_isolated") and binding.get("source_device_final_resolved")
        and len(rows)==1 and rows[0]["source"]==("TOUCHSCREEN" if case=="touch" else "MOUSE"))
    contrast=bool(isolated and rows[0]["admitted"])
    r=rows[0] if contrast else None
    recovered=bool(r and r["no_loss"] and r["point"][0]==r["click"][0]==0 and r["point"][1]>0 and r["click"][1]>0)
    outcome="UNADMITTED"
    if contrast:
        outcome=("BOTH_EXACT_CONTROLS_RECOVER_ON_CLONE" if recovered else
            "PARTIAL_EXACT_CONTROL_GAIN" if r["point"][1]>r["point"][0] or r["click"][1]>r["click"][0] else
            "NO_EXACT_CONTROL_GAIN")
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,mask_history_admitted=history,
        source_device_isolated=isolated,clone_contrast_admitted=contrast,clone_only=True,final_only_metadata=True,
        cloned_asset_mask_suppression_of_both_exact_controls=recovered,outcome=outcome,
        device_rows=rows,malformed=pre["bad"]+q["bad"],
        event_time_mask_causality_verified=False,live_mask_changed=False,live_input_repair_verified=False,
        original_menu_repair_verified=False,white_mesh_repair_verified=False,physical_device_tested=False)
def self_test():
    run="123-1";pid=321
    def l(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    pre=l("RAFT_PROOF_BINDING_ROUTER run=123-1 seq=1 outcome=SUBSCRIBED phase=UNKNOWN")
    bc=l("RAFT_PROOF_BINDING_COMPLETE run=123-1 devices=1")
    row=l(P+"DEVICE run=123-1 ordinal=1 source=TOUCHSCREEN status=OBSERVED admitted=true baseline=true restored=true original_unchanged=true disabled_clone=true no_loss=true mask_present=true point=0,2,0 click=0,1,0 total_point=0,3,0 total_click=0,2,0")
    end=l(P+"COMPLETE run=123-1 devices=1")
    def bind(action):return dict(ordinal=1,source="TOUCHSCREEN",action=action,status="OBSERVED",action_enabled=True,asset_mask=True,exact_controls=0,controls=0)
    b=dict(run_id=run,trial="touch",binding_history_admitted=True,source_device_isolated=True,source_device_final_resolved=True,devices=[bind("POINT"),bind("CLICK")])
    good=pre+bc+row+end
    def a(s=good,binding=b,p=pre,case="touch"):return audit(s,p,run,pid,case,binding)
    assert a()["cloned_asset_mask_suppression_of_both_exact_controls"]
    assert a(good.replace("click=0,1,0","click=0,0,0"))["outcome"]=="PARTIAL_EXACT_CONTROL_GAIN"
    assert a(good.replace("click=0,1,0","click=0,0,0").replace("point=0,2,0","point=0,0,0"))["outcome"]=="NO_EXACT_CONTROL_GAIN"
    assert not a(good.replace("point=0,2,0","point=0,2,1"))["mask_history_admitted"]
    assert not a(good.replace("point=0,2,0","point=0,4,0"))["mask_history_admitted"]
    assert not a(good.replace("baseline=true","baseline=false"))["mask_history_admitted"]
    assert not a(good.replace("ordinal=1","ordinal=2"))["mask_history_admitted"]
    assert not a(good.replace("source=TOUCHSCREEN","source=MOUSE"))["mask_history_admitted"]
    assert not a(good.replace("run=123-1 ordinal","run=123-2 ordinal"))["mask_history_admitted"]
    assert not a(good.replace("321 322","322 322"))["mask_history_admitted"]
    assert not a(pre+row+bc+end)["mask_history_admitted"]
    assert not a(good+end)["mask_history_admitted"]
    assert not a(good,binding=dict(b,binding_history_admitted=False))["mask_history_admitted"]
    assert not a(good,binding=dict(b,devices=[dict(bind("POINT"),controls=1),bind("CLICK")]))["mask_history_admitted"]
    assert not a(good,p=pre+bc)["mask_history_admitted"]
    q=a(good.replace("status=OBSERVED admitted=true","status=BASELINE_MISMATCH admitted=false").replace("baseline=true","baseline=false"))
    assert q["mask_history_admitted"] and not q["clone_contrast_admitted"]
    q=a(pre+bc.replace("devices=1","devices=0")+end.replace("devices=1","devices=0"),binding=dict(b,trial="mouse",devices=[],source_device_isolated=False,source_device_final_resolved=False),case="mouse")
    assert q["mask_history_admitted"] and not q["clone_contrast_admitted"]
    assert not a(good.replace("no_loss=true","no_loss=false"))["cloned_asset_mask_suppression_of_both_exact_controls"]
    print("RAFT_ORIGINAL_MASK_SELF_TEST cases=18")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
