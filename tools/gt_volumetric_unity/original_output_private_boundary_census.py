"""Anonymous census of the exact two Private source-load boundaries.

Replay the accepted source-load result and the prior eight-lane Private
frontier on the same immutable binary. Do not extend the memory graph:
the store/call classifications are structural observations, not effects.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import shape
from tools.gt_volumetric_unity.original_private_output_store_frontier_census import definitions
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.original_output_struct_source_load_census import (
    Index, STORAGE, aggregate, observe as prior_observe)
from tools.gt_volumetric_unity.original_private_root_writer_profile_census import capture_frontier
from tools.gt_volumetric_unity.original_private_vector_boundary_census import observe as vector_observe
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def destination(index,p,root,owner):
    pt=index.pointee(p)
    q=index.resolve(p)
    if pt is None or q is None:return "unresolved"
    r,path,t=q
    fn,sc,kind=index.roots[r]
    if r==root:return "same_root"
    if kind=="formal":return "formal"
    if kind!="variable":return "unresolved"
    if fn==owner and sc==7:return "distinct_function_variable"
    if fn is None and sc==6:return "distinct_private_variable"
    if fn is None:return "other_global_variable"
    return "other_variable"


def call_census(index,call,root,owner):
    need(len(call)>=3 and call[1] in index.callers and index.callers[call[1]]==(owner,call),"boundary_call_identity")
    sig=index.m.signature(call[2])
    need(sig is not None,"boundary_call_signature")
    ret,params,body=sig
    need(ret==call[0] and len(params)==len(call[3:]) and all(index.complete.get(x)==t for x,(t,_) in zip(call[3:],params,strict=True)),"boundary_call_signature")
    need(0<len(body)<=20000,"boundary_call_extent")
    args=Counter(destination(index,p,root,owner) for p in call[3:] if index.pointee(p) is not None)
    loads=Counter();stores=Counter();nested=0;other=0
    for op,a in body:
        if op==61:
            need(len(a)>=3,"boundary_callee_load")
            loads[destination(index,a[2],root,call[2])]+=1
        elif op==62:
            need(len(a)>=2,"boundary_callee_store")
            stores[destination(index,a[0],root,call[2])]+=1
        elif op==57:nested+=1
        elif op not in (248,249,250,251,252,253,254,255,246,247) and not index.no_write(op,a):other+=1
    return dict(signature_exact=True,return_shape=shape(index.m,ret),parameters=len(params),
        pointer_arguments=dict(sorted(args.items())),blocks=sum(op==248 for op,_ in body),
        direct_loads=dict(sorted(loads.items())),direct_stores=dict(sorted(stores.items())),
        nested_calls=nested,other_unclassified_instructions=other,
        complete_effect_proven=False)


def boundary(index,lid,lane,old_ids):
    owner,block,at,a=index.loads[lid]
    old=index.classify(lid,lane)
    q=index.resolve(a[2])
    need(q is not None and q[1]==() and index.roots[q[0]]==(None,6,"variable"),"boundary_private_root")
    root=q[0]
    old_roots={index.resolve(index.loads[i][3][2])[0] for i in old_ids}
    prior_root=root in old_roots
    pos=at-1-old["skipped_instructions"]
    need(pos>=0,"boundary_position")
    op,ins=index.rows[pos]
    out=dict(load_width=old["load_width"],historical_boundary=old["first_boundary"],
        matches_prior_private_root=prior_root,matches_prior_private_load=lid in old_ids,
        store=None,call=None)
    if old["first_boundary"]=="possible_alias_store":
        need(op==62 and len(ins)==2,"boundary_store_identity")
        dest=index.resolve(ins[0]);pt=index.pointee(ins[0])
        need(dest is not None and pt is not None and index.complete.get(ins[1])==dest[2],"boundary_store_type")
        relation=destination(index,ins[0],root,owner)
        out["store"]=dict(destination_relation=relation,storage=STORAGE.get(pt[0],"other"),
            root_kind=index.root_kind(dest[0],owner),path_depth=len(dest[1]),
            destination_shape=shape(index.m,dest[2]),typed_store=True,
            concrete_distinct_variable=relation in ("distinct_function_variable","distinct_private_variable"),
            writer_definition=index.defs.get(ins[1],"unknown"))
    elif old["first_boundary"]=="call_barrier":
        need(op==57,"boundary_call_opcode")
        out["call"]=call_census(index,ins,root,owner)
    else:raise ValueError("boundary_prior_scope")
    return out


def census(index,lanes,old_ids):
    need(len(old_ids)==2 and all(i in index.loads for i in old_ids),"boundary_old_population")
    old_roots={index.resolve(index.loads[i][3][2])[0] for i in old_ids}
    need(len(old_roots)==1 and all(index.roots[r]==(None,6,"variable") for r in old_roots),"boundary_old_root")
    groups=Counter();roots=set()
    for lid,lane in sorted(lanes):
        roots.add(index.resolve(index.loads[lid][3][2])[0])
        row=boundary(index,lid,lane,old_ids)
        groups[json.dumps(row,sort_keys=True)]+=1
    return dict(lanes=len(lanes),distinct_loads=len({i for i,_ in lanes}),
        distinct_source_roots=len(roots),prior_private_loads=len(old_ids),
        prior_private_roots=len(old_roots),prior_root_overlap=len(roots&old_roots),
        groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(groups.items())])


def fixtures():
    h=HEADER.replace("%20 = OpVariable","%40 = OpTypePointer Function %4\n%41 = OpTypeFunction %1 %40\n%20 = OpVariable",1)
    h += "%24 = OpVariable %6 Private\n"
    v="%200 = OpVariable %40 Function\n"
    old="%301 = OpLoad %4 %22\n%302 = OpLoad %4 %22\n"
    load="%300 = OpLoad %4 %22"
    call="%210 = OpFunctionCall %1 %220\n"
    formal="%220 = OpFunction %1 None %41\n%221 = OpFunctionParameter %40\n%222 = OpLabel\nOpStore %221 %11\n"+load+"\nOpReturn\nOpFunctionEnd\n"
    return {
        "local_store":(h+function(100,v+old+"OpStore %200 %11\n"+load),("store","distinct_function_variable")),
        "other_private_store":(h+function(100,old+"OpStore %24 %11\n"+load),("store","distinct_private_variable")),
        "formal_store":(h+function(100,v+old+"%210 = OpFunctionCall %1 %220 %200")+formal,("store","formal")),
        "call_empty":(h+function(100,old+call+load)+function(220,""),("call","empty")),
        "call_root_write":(h+function(100,old+call+load)+function(220,"OpStore %22 %11"),("call","root_write")),
        "call_other_write":(h+function(100,old+call+load)+function(220,"OpStore %24 %11"),("call","other_write")),
        "call_read":(h+function(100,old+call+load)+function(220,"%230 = OpLoad %4 %22"),("call","root_read")),
        "call_nested":(h+function(100,old+call+load)+function(220,"%230 = OpFunctionCall %1 %240")+function(240,"OpStore %22 %11"),("call","nested")),
        "distinct_root":(h+function(100,old+"OpStore %22 %11\n%300 = OpLoad %4 %24"),("store","distinct_private_variable")),
    }


def calibrate(output):
    global phase
    phase="authored_boundary_controls"
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-output-private-boundary-") as d:
        tmp=Path(d)
        for name,(source,expected) in fixtures().items():
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes());types=validated_index(binary,rows)
            index=Index(rows,types,definitions(binary,types))
            result=census(index,{(300,i) for i in range(4)},{301,302})
            need(len(result["groups"])==1 and result["groups"][0]["lanes"]==4,"boundary_authored_population")
            o=result["groups"][0]["observation"]
            need(o["matches_prior_private_root"] is (name!="distinct_root") and not o["matches_prior_private_load"],"boundary_authored_root")
            if expected[0]=="store":
                need(o["call"] is None and o["store"]["destination_relation"]==expected[1] and o["store"]["typed_store"],"boundary_authored_store")
            else:
                c=o["call"];need(o["store"] is None and c["signature_exact"] and c["blocks"]==1 and not c["complete_effect_proven"],"boundary_authored_call")
                load={"same_root":1} if name=="call_read" else {}
                store={"same_root":1} if name=="call_root_write" else {"distinct_private_variable":1} if name=="call_other_write" else {}
                need(c["direct_loads"]==load and c["direct_stores"]==store and c["nested_calls"]==(name=="call_nested") and c["other_unclassified_instructions"]==0,"boundary_authored_effect")
            cases[name]=result
    result=dict(status="AUTHORED_OUTPUT_PRIVATE_BOUNDARY_CENSUS_PASS",validated_vulkan11=len(cases),cases=cases,
        original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_BOUNDARY_CENSUS "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    prior=json.loads(read(a.source_load_actual,256*1024))
    cal=json.loads(read(a.private_boundary_calibration,256*1024))
    need(prior["run"]==48475205424 and prior["conclusion"]=="success" and all(prior[k] for k in ("independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass","runner_guard_pass")),"boundary_prior")
    expected=prior["observed"]
    need(expected["lanes"]==6 and expected["distinct_loads"]==2 and expected["diagnostic_overlay_edges"]==48 and expected["typed_covering_store_lanes"]==0 and expected["additional_edges_applied"]==0,"boundary_prior_scope")
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_BOUNDARY_CENSUS_PASS" and cal["validated_vulkan11"]==9 and set(cal["cases"])==set(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"boundary_calibration")
    phase="exact_source_replay"
    captures=[]
    def capture(index,lanes):
        need(not captures,"boundary_capture")
        result=aggregate(index,lanes)
        captures.append((index,lanes))
        return result
    need(prior_observe.__globals__["aggregate"] is aggregate,"boundary_global_identity")
    need(clone(prior_observe,{"aggregate":capture})(a)==expected and len(captures)==1 and prior_observe.__globals__["aggregate"] is aggregate,"boundary_exact_replay")
    index,lanes=captures[0]
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(instructions(raw)==index.rows and typed_disassembly(p,index.rows)==index.complete and definitions(p,index.complete)==index.defs,"boundary_binary_identity")
    phase="prior_private_root_reconciliation"
    vector=json.loads(read(a.vector_actual,256*1024))
    need(vector["run"]==48412026489 and vector["conclusion"]=="success" and vector["independent_aggregate_pass"] and vector["private_cleanup_pass"],"boundary_vector_receipt")
    historical,old_ids=capture_frontier(index.rows,lambda:vector_observe(a))
    need(historical==vector["observed"] and len(old_ids)==2,"boundary_prior_root_replay")
    phase="private_boundary_census"
    result=census(index,lanes,old_ids)
    need(result["lanes"]==6 and result["distinct_loads"]==2 and read(p,1024*1024)==raw,"boundary_binary_identity")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_BOUNDARY_CENSUS",prior_run=48475205424,
        prior_private_frontier_run=48412026489,exact_source_replay=True,exact_prior_private_frontier_replay=True,
        original_binary_unchanged=True,**result,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_boundary_census_only=True,complete_alias_analysis=False,complete_call_effect_proven=False,
        original_edges_admitted=False,aggregate_edges_added=False,call_return_edges_added=False,
        original_tracer_changed=False,executable_binary_changed=False,original_production_gate_changed=False,
        private_names_or_payload_exported=False,negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
        production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior","census-prior","whole-prior",
              "branch-prior","structure-prior","switch-prior","original-switch-prior","shadow-prior","reference-shadow-prior",
              "frontier-prior","terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual","typed-census-actual",
              "arithmetic-calibration","arithmetic-actual","vector-calibration","vector-actual","diagnostic-failure","profile-control",
              "root-actual","interval-calibration","interval-actual","declaration-calibration","declaration-actual","overlay-calibration",
              "overlay-failure","parity-failure","overlay-actual","output-calibration","frontier-actual","struct-calibration","struct-actual",
              "local-writer-calibration","local-writer-actual","source-load-calibration","source-load-actual","private-boundary-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("boundary_call_identity boundary_call_signature boundary_call_extent boundary_callee_load boundary_callee_store boundary_private_root boundary_position boundary_store_identity boundary_store_type boundary_call_opcode boundary_prior_scope boundary_old_population boundary_old_root boundary_authored_population boundary_authored_root boundary_authored_store boundary_authored_call boundary_authored_effect boundary_prior boundary_calibration boundary_capture boundary_global_identity boundary_exact_replay boundary_binary_identity boundary_vector_receipt boundary_prior_root_replay".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"boundary_calibration")
        result=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_PRIVATE_BOUNDARY_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_BOUNDARY_CENSUS "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
