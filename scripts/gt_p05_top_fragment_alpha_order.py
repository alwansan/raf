#!/usr/bin/env python3
"""Bounded static same-block alpha reaching-store audit, no execution claim."""
import argparse,contextlib,json,re
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_fragment_alpha_source as alpha
need=alpha.need
FIELDS=alpha.FIELDS
PROOF=alpha.contract.BASE/"p05-top-fragment-alpha-source-actual-49177146035.json"
CANDIDATES=FIELDS[1:4]

def previous():
    alpha.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49177146035 and r["head"]=="4952f1418f33a906624784db91c1bb8c07810523" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"alpha_receipt")
    need(q["status"]=="OBSERVED_P05_TOP_FRAGMENT_ALPHA_SOURCE" and q["exact_output_contract_and_trace_replay"] and len(q["rows"])==q["source_routes"]==16,"alpha_scope")
    for row in q["rows"]:
        need(row[FIELDS[0]]["output_writes"][1]["alpha_literal_class"]=="one","original_alpha")
        for k in CANDIDATES:
            pr=row[k]["private_load_roots"]
            need(len(pr)==1 and pr[0]["writer_count"]==2 and [s["destination"] for s in pr[0]["writers"]]==["whole","alpha"] and pr[0]["writers"][1]["alpha_literal_class"]=="one" and all(s["entry_function"] and s["write_kind"]=="store" for s in pr[0]["writers"]) and pr[0]["direct_call_pointer_arguments"]==0 and not pr[0]["has_initializer"],"candidate_alpha")
    return q

def inspect_order(text):
    defs={};locations={};entry=[];instructions=[];func=None;block=None
    for line in text.splitlines():
        m=re.match(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$',line)
        if not m:continue
        ident,op,tail=m.groups();a=(tail or "").split()
        if op=="OpFunction":
            need(func is None and ident,"function_nesting");func=ident;block=None
        if op=="OpLabel":
            need(func and ident,"block_identity");block=ident
        i=len(instructions)
        row=(ident,op,a,func,block,i);instructions.append(row)
        if ident:
            need(ident not in defs,"duplicate_result");defs[ident]=row
        if op=="OpEntryPoint":
            need(len(a)>=2 and a[0]=="Fragment","fragment_model");entry.append(a[1])
        if op=="OpDecorate" and len(a)==3 and a[1]=="Location":
            need(a[0] not in locations,"duplicate_location");locations[a[0]]=a[2]
        if op=="OpFunctionEnd":
            need(func is not None,"function_nesting");func=None;block=None
    need(len(entry)==1 and func is None,"fragment_model")
    out=[x for x,(_,op,a,*_) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Output" and locations.get(x)=="0"]
    need(len(out)==1,"color0_population");out=out[0]
    def root(x):
        seen=set();steps=[]
        while x in defs and x not in seen:
            seen.add(x);_,op,a,*_=defs[x]
            if op=="OpVariable" and len(a)>=2:return x,steps
            if op=="OpCopyObject" and len(a)==2:x=a[1];continue
            if op in ("OpAccessChain","OpInBoundsAccessChain") and len(a)>=3:
                steps=[*a[2:],*steps];x=a[1];continue
            return None,None
        return None,None
    def integer(x):
        row=defs.get(x);a=row[2] if row else []
        if not row or row[1]!="OpConstant" or len(a)!=2 or a[0] not in defs or defs[a[0]][1]!="OpTypeInt":return None
        try:return int(a[1],0)
        except ValueError:return None
    def destination(x):
        _,steps=root(x)
        if steps is None:return "unknown"
        if not steps:return "whole"
        if len(steps)==1 and integer(steps[0])==3:return "alpha"
        return "other"
    def writes(var):
        return [r for r in instructions if r[1] in ("OpStore","OpCopyMemory","OpCopyMemorySized") and len(r[2])>=2 and root(r[2][0])[0]==var]
    def escape_count(var):
        aliases={k for k in defs if root(k)[0]==var}
        n=0
        for ident,op,a,f,b,i in instructions:
            if op in ("OpName","OpMemberName","OpDecorate","OpDecorateId","OpMemberDecorate","OpEntryPoint","OpLine","OpNoLine","OpSource","OpSourceContinued"):continue
            for j,x in enumerate(a):
                if x not in aliases:continue
                valid=(op in ("OpAccessChain","OpInBoundsAccessChain","OpCopyObject") and j==1 and ident in aliases) or (op=="OpLoad" and j==1) or (op=="OpStore" and j==0)
                if not valid:n+=1
        return n
    def block_order(a,b):
        return a[3] is not None and a[4] is not None and a[3:5]==b[3:5] and a[5]<b[5]
    outs=writes(out)
    result=dict(kind="non_private_output",output_write_count=len(outs),output_pointer_escape_count=escape_count(out),private_writer_count=0,private_pointer_escape_count=None,alpha_write_same_block_before_load=False,whole_write_between_alpha_and_load=None,call_between_alpha_and_load=None,load_same_block_before_output=False,alpha_one_at_output_store_conditionally_proved=False,static_same_block_only=True)
    if len(outs)!=1 or outs[0][1]!="OpStore" or destination(outs[0][2][0])!="whole":return result
    store=outs[0];value=defs.get(store[2][1])
    if value is None or value[1]!="OpLoad" or len(value[2])<2:return result
    pr,steps=root(value[2][1])
    if pr is None or steps or defs[pr][2][1]!="Private":return result
    result["kind"]="private_output_load"
    ws=writes(pr);result["private_writer_count"]=len(ws);result["private_pointer_escape_count"]=escape_count(pr)
    aa=[r for r in ws if r[1]=="OpStore" and destination(r[2][0])=="alpha"]
    ww=[r for r in ws if r[1]=="OpStore" and destination(r[2][0])=="whole"]
    if len(ws)!=2 or len(aa)!=1 or len(ww)!=1:return result
    a,w=aa[0],ww[0]
    result["alpha_write_same_block_before_load"]=block_order(a,value)
    result["load_same_block_before_output"]=block_order(value,store)
    if result["alpha_write_same_block_before_load"]:
        result["whole_write_between_alpha_and_load"]=block_order(a,w) and block_order(w,value)
        result["call_between_alpha_and_load"]=any(r[1]=="OpFunctionCall" for r in instructions[a[5]+1:value[5]])
    # The previous literal audit is separately replayed and authenticates the
    # scalar alpha store as one. This only proves a conditional local ordering.
    return result

def classify(text):
    old=alpha.inspect(text);q=inspect_order(text)
    pr=old["private_load_roots"]
    known=(len(pr)==1 and pr[0]["writer_count"]==2 and sum(w["destination"]=="alpha" and w["alpha_literal_class"]=="one" and w["write_kind"]=="store" for w in pr[0]["writers"])==1)
    q["alpha_one_at_output_store_conditionally_proved"]=bool(known and q["kind"]=="private_output_load" and q["output_write_count"]==1 and q["output_pointer_escape_count"]==0 and q["private_writer_count"]==2 and q["private_pointer_escape_count"]==0 and q["alpha_write_same_block_before_load"] and q["whole_write_between_alpha_and_load"] is False and q["call_between_alpha_and_load"] is False and q["load_same_block_before_output"])
    return old,q

def actual(a):
    expected=previous();orig=alpha.inspect
    def audited(text):
        q=orig(text);order=inspect_order(text)
        pr=q["private_load_roots"]
        known=(len(pr)==1 and pr[0]["writer_count"]==2 and sum(w["destination"]=="alpha" and w["alpha_literal_class"]=="one" and w["write_kind"]=="store" for w in pr[0]["writers"])==1)
        order["alpha_one_at_output_store_conditionally_proved"]=bool(known and order["kind"]=="private_output_load" and order["output_write_count"]==1 and order["output_pointer_escape_count"]==0 and order["private_writer_count"]==2 and order["private_pointer_escape_count"]==0 and order["alpha_write_same_block_before_load"] and order["whole_write_between_alpha_and_load"] is False and order["call_between_alpha_and_load"] is False and order["load_same_block_before_output"])
        q["alpha_order"]=order;return q
    with patch.object(alpha,"inspect",side_effect=audited):q=alpha.actual(a)
    rows=[]
    for r in q["rows"]:
        x=dict(route_ordinal=r["route_ordinal"],projected=r["projected"])
        for k in FIELDS:
            c=r[k];x[k]=c["alpha_order"];r[k]={n:v for n,v in c.items() if n!="alpha_order"}
        rows.append(x)
    need(q==expected,"exact_alpha_source_replay")
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_ALPHA_ORDER",prior_alpha_run=49177146035,exact_alpha_source_replay=True,source_routes=16,rows=rows,conditional_proof_counts={k:sum(r[k]["alpha_one_at_output_store_conditionally_proved"] for r in rows) for k in CANDIDATES},static_only=True,actual_final_alpha_verified=False,actual_output_store_executed_verified=False,output_value_equivalence_verified=False,original_runtime_cause_verified=False,selected_runtime_route_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();alpha.selftest()
    base='\n'.join(['OpEntryPoint Fragment %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output','%6 = OpTypePointer Private %2','%7 = OpTypeInt 32 0','%8 = OpConstant %7 3','%9 = OpConstant %2 1','%10 = OpConstant %2 0','%11 = OpConstantComposite %3 %10 %10 %10 %10','%12 = OpTypePointer Private %3','%13 = OpVariable %12 Private','%1 = OpFunction %14 None %15','%16 = OpLabel','OpStore %13 %11','%18 = OpAccessChain %6 %13 %8','OpStore %18 %9','%17 = OpLoad %3 %13','OpStore %5 %17','OpReturn','OpFunctionEnd'])
    _,q=classify(base);need(q["alpha_one_at_output_store_conditionally_proved"],"positive_fixture")
    neg=[base.replace("OpStore %13 %11\n","").replace("OpStore %18 %9\n","OpStore %18 %9\nOpStore %13 %11\n"),
         base.replace("OpStore %18 %9","OpStore %18 %10"),
         base.replace("%17 = OpLoad","%19 = OpFunctionCall %14 %20 %13\n%17 = OpLoad"),
         base.replace("%17 = OpLoad","OpBranch %21\n%21 = OpLabel\n%17 = OpLoad"),
         base.replace("%17 = OpLoad","%19 = OpFunctionCall %14 %20\n%17 = OpLoad")]
    for bad in neg:
        _,q=classify(bad);need(not q["alpha_one_at_output_store_conditionally_proved"],"negative_fixture")
    print("GT_P05_TOP_FRAGMENT_ALPHA_ORDER_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fragment-alpha-order-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_ALPHA_ORDER_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"alpha_receipt","alpha_scope","original_alpha","candidate_alpha","function_nesting","block_identity","duplicate_result","fragment_model","duplicate_location","color0_population","exact_alpha_source_replay","paths"}
        print("GT_P05_TOP_FRAGMENT_ALPHA_ORDER_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
