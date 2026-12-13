#!/usr/bin/env python3
"""Anonymous static alpha literal/SSA and Private writer audit.
Replay prior output contract and trace exactly. Never export literal values,
private IDs or shaders. No claim about actual executed writes or visibility.
"""
import argparse,contextlib,json,math,re,struct
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_fragment_store_trace as trace
contract=trace.contract
need=trace.need
FIELDS=trace.FIELDS
PROOF=contract.BASE/"p05-top-fragment-store-trace-actual-49176103740.json"
CLASSES={"zero","one","other_finite","nonfinite","unresolved","specialization","conflicting_static_literals"}

def previous():
    p=trace.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49176103740 and r["head"]=="5512df94a8b2a258152f0f14a4010c4140eecaf0" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"trace_receipt")
    need(q["exact_output_contract_replay"] and q["source_routes"]==len(q["rows"])==16,"trace_scope")
    for row in q["rows"]:
        a=row[FIELDS[0]]
        need(a["direct_derived_relations"]==["direct_before_derived_same_block"] and a["stores"][1]["lane"]=="3" and a["stores"][1]["value_root_kind"]=="constant_or_specialization","alpha_scope")
        need(all(row[k]["stores"][0]["value_root_kind"]=="load" and row[k]["stores"][0]["value_origins"]["kinds"]=={"load_Private":1} for k in FIELDS[1:4]),"private_scope")
    return p,q

def inspect(text):
    defs={};loc={};stores=[];func=None;entry=[];calls=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$',line)
        if not m:continue
        ident,op,tail=m.groups();a=(tail or "").split()
        if ident:
            need(ident not in defs,"duplicate_result");defs[ident]=(op,a)
        if op=="OpEntryPoint":
            need(len(a)>=2 and a[0]=="Fragment","fragment_model");entry.append(a[1])
        elif op=="OpDecorate" and len(a)==3 and a[1]=="Location":
            need(a[0] not in loc,"duplicate_location");loc[a[0]]=a[2]
        elif op=="OpFunction":
            need(func is None and ident,"function_nesting");func=ident
        elif op=="OpFunctionEnd":
            need(func is not None,"function_nesting");func=None
        elif op in ("OpStore","OpCopyMemory","OpCopyMemorySized"):
            need(func and len(a)>=2,"store_operands");stores.append((func,op,a[0],a[1]))
        elif op=="OpFunctionCall" and len(a)>=2:calls.append(a[2:])
    need(len(entry)==1 and func is None,"fragment_model")
    out=[k for k,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Output" and loc.get(k)=="0"]
    need(len(out)==1,"color0_population");out=out[0]
    def root(x):
        seen=set();steps=[]
        while x in defs and x not in seen:
            seen.add(x);op,a=defs[x]
            if op=="OpVariable" and len(a)>=2:return x,steps
            if op=="OpCopyObject" and len(a)==2:x=a[1];continue
            if op in ("OpAccessChain","OpInBoundsAccessChain") and len(a)>=3:
                steps=[*a[2:],*steps];x=a[1];continue
            return None,None
        return None,None
    def int_constant(x):
        op,a=defs.get(x,("",[]))
        if op!="OpConstant" or len(a)!=2 or defs.get(a[0],("",[]))[0]!="OpTypeInt":return None
        try:return int(a[1],0)
        except ValueError:return None
    def width(x):
        op,a=defs.get(x,("",[]))
        if not a:return None
        typ,t=defs.get(a[0],("",[]))
        if typ=="OpTypeFloat" and t==["32"]:return 1
        if typ=="OpTypeVector" and len(t)==2 and defs.get(t[0])==("OpTypeFloat",["32"]):
            return int(t[1]) if t[1].isdigit() and 2<=int(t[1])<=4 else None
        return None
    def literal(x,lane,seen=frozenset()):
        if len(seen)>=64 or (x,lane) in seen:return "unresolved"
        seen=seen|{(x,lane)}
        op,a=defs.get(x,("",[]));w=width(x)
        if w is None or not 0<=lane<w:return "unresolved"
        if op.startswith("OpSpecConstant"):return "specialization"
        if op=="OpConstantNull":return "zero"
        if op=="OpConstant" and w==1 and len(a)==2:
            try:
                v=float.fromhex(a[1]) if "0x" in a[1].lower() else float(a[1])
                v=struct.unpack("<f",struct.pack("<f",v))[0]
            except OverflowError:return "nonfinite"
            except (ValueError,struct.error):return "unresolved"
            return "nonfinite" if not math.isfinite(v) else "zero" if v==0 else "one" if v==1 else "other_finite"
        if op=="OpCopyObject" and len(a)==2:return literal(a[1],lane,seen)
        if op in ("OpCompositeConstruct","OpConstantComposite"):
            i=lane
            for y in a[1:]:
                n=width(y)
                if n is None:return "unresolved"
                if i<n:return literal(y,i,seen)
                i-=n
        if op=="OpCompositeExtract" and w==1 and len(a)==3 and a[2].isdigit():return literal(a[1],int(a[2]),seen)
        if op=="OpCompositeInsert" and len(a)==4 and a[3].isdigit():
            return literal(a[1],0,seen) if lane==int(a[3]) else literal(a[2],lane,seen)
        if op=="OpVectorShuffle" and len(a)==3+w and a[3+lane].isdigit():
            i=int(a[3+lane]);n=width(a[1])
            if n is None:return "unresolved"
            return literal(a[1],i,seen) if i<n else literal(a[2],i-n,seen)
        if op in ("OpPhi","OpSelect"):
            ids=a[1::2] if op=="OpPhi" else a[2:4]
            vals={literal(y,lane,seen) for y in ids}
            if len(vals)==1:return next(iter(vals))
            if vals and vals<={"zero","one","other_finite","nonfinite"}:return "conflicting_static_literals"
        return "unresolved"
    def classify_write(p,v,op):
        _,steps=root(p)
        if steps is None:return "unresolved_pointer","unresolved"
        if not steps:return "whole",literal(v,3) if op=="OpStore" else "unresolved"
        if len(steps)==1:
            i=int_constant(steps[0])
            if i==3:return "alpha",literal(v,0) if op=="OpStore" else "unresolved"
            if i in (0,1,2):return "rgb_only","unresolved"
        return "unresolved_pointer","unresolved"
    output=[];private=[]
    for f,op,p,v in stores:
        r,steps=root(p)
        if r!=out:continue
        kind,lit=classify_write(p,v,op)
        output.append(dict(destination=kind,alpha_literal_class=lit,entry_function=f==entry[0]))
        if kind=="whole" and op=="OpStore":
            vo,va=defs.get(v,("",[]))
            if vo=="OpLoad" and len(va)>=2:
                pr,ps=root(va[1])
                if pr is not None and not ps and defs[pr][1][1]=="Private":
                    writers=[]
                    for wf,wo,wp,wv in stores:
                        if root(wp)[0]!=pr:continue
                        k,l=classify_write(wp,wv,wo)
                        writers.append(dict(destination=k,alpha_literal_class=l,entry_function=wf==entry[0],write_kind="store" if wo=="OpStore" else "copy"))
                    escapes=sum(root(x)[0]==pr for args in calls for x in args)
                    init=defs[pr][1][2:]
                    private.append(dict(writer_count=len(writers),writers=writers,direct_call_pointer_arguments=escapes,has_initializer=bool(init),initializer_alpha_class=literal(init[0],3) if len(init)==1 else "unresolved"))
    return dict(output_writes=output,private_load_roots=private,static_writer_census_only=True,actual_final_alpha_verified=False)

def actual(a):
    expected,prev=previous();orig=contract.contract
    def audited(text):
        q=orig(text);q["trace_replay"]=trace.trace(text);q["alpha_audit"]=inspect(text);return q
    with patch.object(contract,"contract",side_effect=audited):q=contract.actual(a)
    rows=[];tr=[]
    for r in q["rows"]:
        x=dict(route_ordinal=r["route_ordinal"],projected=r["projected"]);t=dict(x)
        for k in FIELDS:
            c=r[k];x[k]=c["alpha_audit"];t[k]=c["trace_replay"];r[k]={n:v for n,v in c.items() if n not in ("alpha_audit","trace_replay")}
            need(len(x[k]["output_writes"])==t[k]["store_count"],"output_write_count")
        rows.append(x);tr.append(t)
    need(q==expected and tr==prev["rows"],"exact_dual_replay")
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_ALPHA_SOURCE",prior_trace_run=49176103740,exact_output_contract_and_trace_replay=True,source_routes=16,rows=rows,static_only=True,host_compiler_only=True,actual_final_alpha_verified=False,output_value_equivalence_verified=False,original_runtime_cause_verified=False,selected_runtime_route_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();trace.selftest()
    base='\n'.join(['OpEntryPoint Fragment %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output','%6 = OpTypePointer Output %2','%7 = OpTypeInt 32 0','%8 = OpConstant %7 3','%9 = OpConstant %2 1','%10 = OpConstant %2 0','%11 = OpConstantComposite %3 %10 %10 %10 %9','%12 = OpTypePointer Private %3','%13 = OpVariable %12 Private','%1 = OpFunction %14 None %15','%16 = OpLabel','OpStore %13 %11','%17 = OpLoad %3 %13','OpStore %5 %17','%18 = OpAccessChain %6 %5 %8','OpStore %18 %10','OpReturn','OpFunctionEnd'])
    q=inspect(base)
    need(q["output_writes"][0]["alpha_literal_class"]=="unresolved" and q["output_writes"][1]["destination"]=="alpha" and q["output_writes"][1]["alpha_literal_class"]=="zero","output_fixture")
    need(q["private_load_roots"][0]["writers"][0]["alpha_literal_class"]=="one","private_fixture")
    need(inspect(base.replace("OpStore %18 %10","OpStore %18 %9"))["output_writes"][1]["alpha_literal_class"]=="one","one_fixture")
    need(inspect(base.replace("OpConstant %2 0","OpSpecConstant %2 0"))["output_writes"][1]["alpha_literal_class"]=="specialization","specialization_fixture")
    for bad in (base.replace("Fragment","Vertex"),base.replace("Location 0","Location 1"),base+"\nOpDecorate %5 Location 1"):
        try:inspect(bad)
        except ValueError:pass
        else:raise AssertionError("invalid alpha fixture admitted")
    print("GT_P05_TOP_FRAGMENT_ALPHA_SOURCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fragment-alpha-source-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_ALPHA_SOURCE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"trace_receipt","trace_scope","alpha_scope","private_scope","duplicate_result","fragment_model","duplicate_location","function_nesting","store_operands","color0_population","output_write_count","exact_dual_replay","paths"}
        print("GT_P05_TOP_FRAGMENT_ALPHA_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
