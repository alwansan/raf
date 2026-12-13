#!/usr/bin/env python3
"""Static Color0 output-store provenance and intra-function control-flow audit.
Exact replay of the prior five-arm contract; no numeric or runtime equivalence.
Private SPIR-V IDs, literal payloads, and shader names are never published.
"""
import argparse,contextlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_fragment_output_contract as contract
need=contract.need
PROOF=contract.BASE/"p05-top-fragment-output-contract-actual-49173212136.json"
FIELDS=contract.FIELDS+("discard_bypass_host","visible_marker_host")
PTR=contract.PTR_OPS
TERMINATORS={"OpReturn","OpReturnValue","OpKill","OpTerminateInvocation","OpUnreachable","OpBranch","OpBranchConditional","OpSwitch"}
CONST={"OpConstant","OpConstantTrue","OpConstantFalse","OpConstantNull","OpConstantComposite","OpSpecConstant","OpSpecConstantTrue","OpSpecConstantFalse","OpSpecConstantComposite","OpSpecConstantOp"}
VALUE_OPS={"OpCopyObject","OpCompositeConstruct","OpCompositeExtract","OpCompositeInsert","OpVectorShuffle","OpVectorExtractDynamic","OpVectorInsertDynamic","OpSelect","OpPhi","OpExtInst","OpBitcast","OpDot","OpVectorTimesScalar","OpMatrixTimesScalar","OpVectorTimesMatrix","OpMatrixTimesVector","OpMatrixTimesMatrix","OpTranspose","OpLogicalNot","OpLogicalAnd","OpLogicalOr","OpLogicalEqual","OpLogicalNotEqual","OpAny","OpAll"}
STORAGE={"Input","Uniform","UniformConstant","PushConstant","Private","Function","Output","StorageBuffer","Workgroup"}

def previous():
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49173212136 and r["head"]=="430931d612da1f52b43b0b0bd1de8420faddd2e9" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_store_receipt")
    need(q["status"]=="OBSERVED_P05_TOP_FRAGMENT_OUTPUT_CONTRACT" and q["source_routes"]==16 and q["exact_routes"]==q["projected_routes"]==8 and q["exact_prior_termination_replay"] and q["exact_discard_candidate_replay"] and all(v==0 for v in q["output_signature_differences_from_original"].values()),"prior_store_scope")
    for r in q["rows"]:
        for k in FIELDS:
            c=r[k];need(c["color0_count"]==1 and c["entry_output_count"]==1 and c["unresolved_output_pointer_stores"]==0 and len(c["outputs"])==1,"prior_color0")
            v=c["outputs"][0]
            need(v["direct_store"]==1 and v["derived_store"]==(1 if k==FIELDS[0] else 0) and v["copy_memory"]==0 and v["value_type"]==dict(kind="vector",scalar="float",bits=32,lanes=4),"prior_store_shape")
    return q

def trace(text):
    defs={};locations={};entry=[];func=None;block=None;blocks={};order=defaultdict(list);stores=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$',line)
        if not m:continue
        ident,op,tail=m.groups();a=(tail or "").split()
        if ident:
            need(ident not in defs,"duplicate_result");defs[ident]=(op,a)
        if op=="OpEntryPoint":
            need(len(a)>=2 and a[0]=="Fragment","fragment_model");entry.append(a[1])
        elif op=="OpDecorate" and len(a)==3 and a[1]=="Location":
            need(a[0] not in locations,"duplicate_location");locations[a[0]]=a[2]
        elif op=="OpFunction":
            need(ident and func is None,"function_nesting");func=ident;block=None
        elif op=="OpLabel":
            need(func and ident and ident not in blocks,"block_identity");block=ident;blocks[block]=dict(func=func,ops=[]);order[func].append(block)
        elif op=="OpFunctionEnd":
            need(func is not None,"function_nesting");func=None;block=None
        elif block is not None:
            seq=blocks[block]["ops"];seq.append((op,a))
            if op in ("OpStore","OpCopyMemory","OpCopyMemorySized"):
                need(len(a)>=2,"store_operands");stores.append((func,block,len(seq)-1,op,a[0],a[1]))
    need(len(entry)==1 and entry[0] in order and func is None,"fragment_model")
    outputs=[k for k,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Output" and locations.get(k)=="0"]
    need(len(outputs)==1,"color0_population");output=outputs[0]
    def pointer_storage(x):
        op,a=defs.get(x,("",[]));t=defs.get(a[0],("",[])) if a else ("",[])
        return t[1][0] if t[0]=="OpTypePointer" and len(t[1])==2 else None
    def ptr_path(x):
        seen=set();chain=[]
        while x!=output:
            if x in seen or x not in defs:return None
            seen.add(x);op,a=defs[x]
            if op not in PTR or len(a)<2:return None
            chain.append((op,a[2:]));x=a[1]
        return chain
    def lane(chain):
        if not chain:return "whole"
        steps=[(op,a) for op,a in chain if op!="OpCopyObject"]
        if not steps:return "whole_alias"
        if len(steps)!=1 or steps[0][0] not in ("OpAccessChain","OpInBoundsAccessChain") or len(steps[0][1])!=1:return "unresolved"
        op,a=defs.get(steps[0][1][0],("",[]))
        if op!="OpConstant" or len(a)!=2:return "dynamic_or_unresolved"
        try:v=int(a[1],0)
        except ValueError:return "unresolved"
        return str(v) if 0<=v<4 else "out_of_range"
    edges={};incomplete=set()
    for b,row in blocks.items():
        seq=row["ops"];targets=[]
        if not seq:incomplete.add(row["func"]);continue
        op,a=seq[-1]
        if op=="OpBranch" and len(a)==1:targets=a
        elif op=="OpBranchConditional" and len(a)>=3:targets=a[1:3]
        elif op=="OpSwitch" and len(a)>=2:targets=[x for x in a[1:] if re.fullmatch(r"%\d+",x)]
        elif op not in TERMINATORS or op in ("OpBranch","OpBranchConditional","OpSwitch"):incomplete.add(row["func"])
        if any(x not in blocks or blocks[x]["func"]!=row["func"] for x in targets):incomplete.add(row["func"]);targets=[]
        edges[b]=set(targets)
    def reaches(a,b):
        seen=set();work=list(edges.get(a,()))
        while work:
            x=work.pop()
            if x==b:return True
            if x in seen:continue
            seen.add(x);work.extend(edges.get(x,set())-seen)
        return False
    def root_kind(op):
        if op in CONST:return "constant_or_specialization"
        if op=="OpLoad":return "load"
        if op.startswith(("OpImageSample","OpImageSparseSample","OpImageFetch","OpImageRead","OpImageGather","OpImageDrefGather")):return "image_read_or_sample"
        if op=="OpFunctionCall":return "function_call"
        if op=="OpFunctionParameter":return "function_parameter"
        if op=="OpUndef":return "undef"
        if op in VALUE_OPS or (not op.startswith(("OpImage","OpFunction","OpInBounds")) and op.startswith(("OpF","OpI","OpSConvert","OpUConvert","OpConvert","OpSNegate","OpSDiv","OpUDiv","OpUMod","OpSRem","OpSMod","OpShift","OpBitwise","OpNot","OpSLess","OpULess","OpSGreater","OpUGreater"))):return "ssa_expression"
        return "other_or_unresolved"
    def origins(value):
        seen=set();work=[value];counts=Counter();limited=False
        while work:
            x=work.pop()
            if x in seen:continue
            if len(seen)>=8192:limited=True;break
            seen.add(x);op,a=defs.get(x,("",[]));kind=root_kind(op)
            if kind=="load":
                s=pointer_storage(a[1]) if len(a)>=2 else None
                counts["load_"+(s if s in STORAGE else "unknown")]+=1
            elif kind!="ssa_expression":counts[kind]+=1
            else:
                counts["ssa_expression"]+=1
                if op=="OpPhi":args=a[1::2]
                elif op=="OpCompositeExtract":args=a[1:2]
                elif op=="OpCompositeInsert":args=a[1:3]
                elif op=="OpVectorShuffle":args=a[1:3]
                elif op=="OpExtInst":args=a[3:]
                else:args=a[1:]
                ids=[z for z in args if re.fullmatch(r"%\d+",z)]
                if not ids:counts["unresolved_operand"]+=1
                work.extend(ids)
        return dict(nodes=len(seen),kinds=dict(counts),limit_reached=limited)
    rows=[];private=[];unresolved=0
    for f,b,i,op,p,v in stores:
        chain=ptr_path(p)
        if chain is None:
            if pointer_storage(p)=="Output":unresolved+=1
            continue
        kind=("direct" if not chain else "derived") if op=="OpStore" else "copy"
        vop=defs.get(v,("",[]))[0]
        rows.append(dict(kind=kind,lane=lane(chain),pointer_chain_depth=len(chain),value_root_kind=root_kind(vop) if kind!="copy" else "memory_copy",value_origins=origins(v) if kind!="copy" else dict(nodes=0,kinds={},limit_reached=False),entry_function=f==entry[0],reachable_from_function_entry=None if f in incomplete else (b==order[f][0] or reaches(order[f][0],b))))
        private.append((f,b,i,kind))
    relations=[]
    for f,b,i,k in private:
        if k!="direct":continue
        for g,c,j,l in private:
            if l!="derived":continue
            if f!=g:r="different_functions"
            elif b==c:r="direct_before_derived_same_block" if i<j else "derived_before_direct_same_block"
            elif f in incomplete:r="cfg_unresolved"
            else:
                x,y=reaches(b,c),reaches(c,b)
                r="both_paths" if x and y else "direct_to_derived" if x else "derived_to_direct" if y else "neither_path"
            relations.append(r)
    return dict(store_count=len(rows),direct=sum(r["kind"]=="direct" for r in rows),derived=sum(r["kind"]=="derived" for r in rows),copy=sum(r["kind"]=="copy" for r in rows),unresolved_output_stores=unresolved,stores=rows,direct_derived_relations=relations,static_path_only=True)

def actual(a):
    expected=previous();original=contract.contract
    def inspected(text):
        q=original(text);q["store_trace"]=trace(text);return q
    with patch.object(contract,"contract",side_effect=inspected):q=contract.actual(a)
    rows=[]
    for row in q["rows"]:
        r=dict(route_ordinal=row["route_ordinal"],projected=row["projected"])
        for k in FIELDS:
            c=row[k];t=c["store_trace"];row[k]={n:v for n,v in c.items() if n!="store_trace"};v=c["outputs"][0]
            need(t["direct"]==v["direct_store"] and t["derived"]==v["derived_store"] and t["copy"]==v["copy_memory"] and t["unresolved_output_stores"]==c["unresolved_output_pointer_stores"],"store_count_replay")
            r[k]=t
        rows.append(r)
    need(q==expected,"exact_output_contract_replay")
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_STORE_TRACE",prior_output_run=49173212136,exact_output_contract_replay=True,source_routes=16,rows=rows,static_only=True,host_compiler_only=True,output_value_equivalence_verified=False,original_runtime_cause_verified=False,selected_runtime_route_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();contract.selftest()
    fixture='\n'.join(['OpEntryPoint Fragment %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output','%6 = OpTypePointer Output %2','%7 = OpTypeInt 32 0','%8 = OpConstant %7 3','%9 = OpConstant %2 1','%10 = OpCompositeConstruct %3 %9 %9 %9 %9','%1 = OpFunction %11 None %12','%13 = OpLabel','OpStore %5 %10','OpBranch %14','%14 = OpLabel','%15 = OpAccessChain %6 %5 %8','OpStore %15 %9','OpReturn','OpFunctionEnd'])
    r=trace(fixture);need(r["direct"]==r["derived"]==1 and r["stores"][0]["lane"]=="whole" and r["stores"][1]["lane"]=="3" and r["stores"][1]["value_root_kind"]=="constant_or_specialization" and r["direct_derived_relations"]==["direct_to_derived"] and all(x["reachable_from_function_entry"] for x in r["stores"]),"fixture")
    same=trace(fixture.replace("OpBranch %14\n%14 = OpLabel\n",""));need(same["direct_derived_relations"]==["direct_before_derived_same_block"],"same_block_control")
    reverse=trace(fixture.replace("OpStore %5 %10\n","").replace("OpReturn\n","OpStore %5 %10\nOpReturn\n"));need(reverse["direct_derived_relations"]==["derived_before_direct_same_block"],"reverse_control")
    for bad in (fixture.replace("Fragment","Vertex"),fixture.replace("Location 0","Location 1"),fixture+"\nOpDecorate %5 Location 1"):
        try:trace(bad)
        except ValueError:pass
        else:raise AssertionError("invalid store trace admitted")
    print("GT_P05_TOP_FRAGMENT_STORE_TRACE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fragment-store-trace-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_STORE_TRACE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_store_receipt","prior_store_scope","prior_color0","prior_store_shape","duplicate_result","fragment_model","duplicate_location","function_nesting","block_identity","store_operands","color0_population","store_count_replay","exact_output_contract_replay","paths"}
        print("GT_P05_TOP_FRAGMENT_STORE_TRACE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
