"""Refine exact Private output writer boundaries, without adding graph edges.

The only new skip is a typed concrete distinct variable in Function or
Private storage. Unresolved pointers, formals, unknown instructions and
calls remain barriers. Callee observations are bounded to the exact
single-block void/no-argument direct call, not a general effect proof.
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
from tools.gt_volumetric_unity.original_output_struct_source_load_census import Index, STORAGE
from tools.gt_volumetric_unity.original_output_private_boundary_census import (
    census as prior_census, observe as prior_observe)
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


class Refined(Index):
    def relation(self,p,root,target,owner):
        r,q=super().relation(p,root,target,owner)
        if r!="possible_alias" or q is None:return r,q
        if self.roots[root]!=(None,6,"variable"):return r,q
        if self.roots[q[0]]==(owner,7,"variable"):return "distinct_function_variable",q
        if self.roots[q[0]]==(None,6,"variable"):return "distinct_private_variable",q
        return r,q


def scan(index,owner,block,at,root,target):
    reason,store,q,skipped=index.backward(owner,block,at,root,target)
    distinct=Counter()
    for op,a in index.rows[at-skipped:at]:
        if op==62:
            need(len(a)==2,"writer_skipped_store")
            r,d=index.relation(a[0],root,target,owner)
            need(d is not None and index.complete.get(a[1])==d[2] and r in ("distinct_function_variable","distinct_private_variable","distinct_local","disjoint_path"),"writer_skipped_store")
            if r in ("distinct_function_variable","distinct_private_variable"):distinct[r]+=1
    o=dict(first_boundary=reason,skipped_instructions=skipped,skipped_distinct_function_stores=distinct["distinct_function_variable"],
        skipped_distinct_private_stores=distinct["distinct_private_variable"],typed_covering_store=reason=="covering_store",
        writer_shape=shape(index.m,q[2]) if q is not None else "not_resolved",
        writer_definition=index.defs.get(store[1],"unknown") if store is not None else "not_resolved")
    return o,store,q


def callee(index,call,root,target):
    need(len(call)==3 and call[1] in index.callers,"writer_call_shape")
    owner,exact=index.callers[call[1]]
    need(exact==call,"writer_call_identity")
    fn=call[2];sig=index.m.signature(fn)
    need(sig is not None,"writer_callee_signature")
    ret,params,body=sig
    need(ret==call[0] and shape(index.m,ret)=="void" and not params and body and body[0][0]==248 and body[-1]==(253,()) and sum(op==248 for op,_ in body)==1,"writer_callee_signature")
    block=body[0][1][0]
    starts=[p for p,(op,a) in enumerate(index.rows) if op==54 and a[1]==fn]
    need(len(starts)==1,"writer_callee_extent")
    start=starts[0];end=start+len(body)
    need(index.rows[start+1:end+1]==list(body) and index.rows[end+1]==(56,()),"writer_callee_extent")
    events=[]
    for f,b,p,a in index.stores:
        if f!=fn:continue
        need(b==block and start<p<end,"writer_callee_site")
        if not a:continue
        q=index.resolve(a[0])
        if q is not None and q[0]==root:events.append((p,a,q))
    need(len(events)<=1,"writer_same_root_population")
    o=dict(same_root_store_count=len(events),store=None,post_store=None,return_scan=None,
           exact_writer_at_return_candidate=False)
    summary,writer,d=scan(index,fn,block,end,root,target)
    o["return_scan"]=summary
    if not events:return o
    pos,a,q=events[0]
    typed=len(a)==2 and index.complete.get(a[1])==q[2]
    src_kind="not_load"
    if typed and a[1] in index.loads:
        f,b,p,load=index.loads[a[1]]
        source=index.resolve(load[2]) if len(load)==3 else None
        src_kind="unresolved"
        if source is not None:
            k=index.root_kind(source[0],fn)
            src_kind=STORAGE.get(index.roots[source[0]][1],"other")+":"+k
        need(f==fn and b==block and p<pos,"writer_callee_load_order")
    o["store"]=dict(path_depth=len(q[1]),shape=shape(index.m,q[2]),typed=typed,
        whole_root=not q[1],definition=index.defs.get(a[1],"unknown") if typed else "not_resolved",
        load_source_kind=src_kind)
    counts=Counter()
    for op,args in index.rows[pos+1:end]:
        if op==57:counts["calls"]+=1
        elif op==62:
            if len(args)!=2:counts["unresolved_or_alias_stores"]+=1;continue
            r,dest=index.relation(args[0],root,target,fn)
            if dest is not None and index.complete.get(args[1])==dest[2] and r in ("distinct_function_variable","distinct_private_variable","disjoint_path"):
                counts["typed_disjoint_stores"]+=1
            else:counts["unresolved_or_alias_stores"]+=1
        elif index.no_write(op,args):counts["known_no_write"]+=1
        else:counts["unclassified"]+=1
    o["post_store"]={k:counts[k] for k in ("calls","typed_disjoint_stores","unresolved_or_alias_stores","known_no_write","unclassified")}
    need(sum(o["post_store"].values())==end-pos-1,"writer_post_partition")
    o["exact_writer_at_return_candidate"]=bool(typed and writer==a and d==q and summary["typed_covering_store"] and not any(counts[k] for k in ("calls","unresolved_or_alias_stores","unclassified")))
    return o


def lane(index,refined,lid,n):
    owner,block,at,a=index.loads[lid]
    q=index.resolve(a[2]);width=index.m.width(a[0])
    need(q is not None and q[1]==() and index.roots[q[0]]==(None,6,"variable") and width in (2,4) and 0<=n<width,"writer_source_root")
    root=q[0];target=(n,)
    old=index.classify(lid,n)
    newer,_,_=scan(refined,owner,block,at,root,target)
    out=dict(load_width=width,historical_boundary=old["first_boundary"],refined_scan=newer,callee=None)
    if newer["first_boundary"]=="call_barrier":
        pos=at-1-newer["skipped_instructions"]
        op,call=index.rows[pos]
        need(op==57,"writer_call_opcode")
        # The two-lane scan may expose an unrelated, unsupported call.
        # Only the already authenticated four-lane boundary gets inspected.
        if width==4 and old["first_boundary"]=="call_barrier":
            out["callee"]=callee(refined,call,root,target)
    return out


def census(index,lanes):
    # Rebuild the index rather than mutate the historical classifier.
    refined=Refined(index.rows,index.complete,index.defs)
    groups=Counter(json.dumps(lane(index,refined,i,n),sort_keys=True) for i,n in sorted(lanes))
    return dict(lanes=len(lanes),distinct_loads=len({i for i,_ in lanes}),
        groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(groups.items())])


def fixtures():
    h=HEADER.replace("%20 = OpVariable","%40 = OpTypePointer Function %4\n%41 = OpTypeStruct %4 %4\n%42 = OpTypePointer Function %41\n%43 = OpTypeFunction %1 %40\n%44 = OpTypeInt 32 1\n%45 = OpTypePointer Function %13\n%46 = OpConstant %13 1\n%47 = OpTypeArray %4 %46\n%48 = OpTypePointer Function %47\n%20 = OpVariable",1)
    h+="%24 = OpVariable %6 Private\n"
    write="OpStore %22 %11\n";load="%300 = OpLoad %4 %22";v="%200 = OpVariable %40 Function\n"
    member="%200 = OpVariable %42 Function\n%210 = OpAccessChain %40 %200 %14\n"
    call="%110 = OpFunctionCall %1 %220\n"
    return {
        "local_member":(h+function(100,member+write+"OpStore %210 %12\n"+load),("possible_alias_store","covering_store",1,0,None)),
        "other_private":(h+function(100,write+"OpStore %24 %12\n"+load),("possible_alias_store","covering_store",0,1,None)),
        "formal":(h+function(100,v+"%110 = OpFunctionCall %1 %220 %200")+
            "%220 = OpFunction %1 None %43\n%221 = OpFunctionParameter %40\n%222 = OpLabel\n"+write+"OpStore %221 %12\n"+load+"\nOpReturn\nOpFunctionEnd\n",
            ("possible_alias_store","possible_alias_store",0,0,None)),
        "dynamic":(h+function(100,"%200 = OpVariable %48 Function\n%201 = OpVariable %45 Function\nOpStore %201 %14\n%210 = OpLoad %13 %201\n%211 = OpAccessChain %40 %200 %210\n"+write+"OpStore %211 %12\n"+load),("unresolved_store","unresolved_store",0,0,None)),
        "call_exact":(h+function(100,call+load)+function(220,write.strip()),("call_barrier","call_barrier",0,0,("covering_store",True,0,0,0))),
        "call_before":(h+function(100,call+load)+function(220,"%230 = OpFunctionCall %1 %240\n"+write.strip())+function(240,""),("call_barrier","call_barrier",0,0,("covering_store",True,0,0,0))),
        "call_after":(h+function(100,call+load)+function(220,write+"%230 = OpFunctionCall %1 %240")+function(240,"OpStore %22 %12"),("call_barrier","call_barrier",0,0,("call_barrier",False,1,0,0))),
        "call_disjoint":(h+function(100,call+load)+function(220,member+write+"OpStore %210 %12\nOpStore %24 %12"),("call_barrier","call_barrier",0,0,("covering_store",True,0,2,0))),
        "call_unknown":(h+function(100,call+load)+function(220,v+"%201 = OpVariable %40 Function\nOpStore %201 %12\n"+write+"OpCopyMemory %200 %201"),("call_barrier","call_barrier",0,0,("opaque_instruction",False,0,0,1))),
    }


def calibrate(output):
    global phase
    phase="authored_writer_controls"
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-output-private-writer-") as d:
        tmp=Path(d)
        for name,(source,expected) in fixtures().items():
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes());types=validated_index(binary,rows);index=Index(rows,types,definitions(binary,types))
            r=census(index,{(300,i) for i in range(4)})
            need(len(r["groups"])==1 and r["groups"][0]["lanes"]==4,"writer_authored_population")
            o=r["groups"][0]["observation"];s=o["refined_scan"]
            need((o["historical_boundary"],s["first_boundary"],s["skipped_distinct_function_stores"],s["skipped_distinct_private_stores"])==expected[:4],"writer_authored_boundary")
            c=o["callee"]
            if expected[4] is None:need(c is None,"writer_authored_call")
            else:
                p=c["post_store"]
                need(c["same_root_store_count"]==1 and c["store"]==dict(path_depth=0,shape="float32_vector",typed=True,whole_root=True,definition="OpConstantComposite",load_source_kind="not_load"),"writer_authored_store")
                need((c["return_scan"]["first_boundary"],c["exact_writer_at_return_candidate"],p["calls"],p["typed_disjoint_stores"],p["unclassified"])==expected[4],"writer_authored_post")
            cases[name]=r
    o=dict(status="AUTHORED_OUTPUT_PRIVATE_WRITER_CENSUS_PASS",validated_vulkan11=len(cases),cases=cases,
        original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_WRITER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    receipt=json.loads(read(a.private_boundary_actual,256*1024));cal=json.loads(read(a.private_writer_calibration,256*1024))
    need(receipt["run"]==48477579731 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("runner_guard_pass","independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass")),"writer_receipt")
    expected=receipt["observed"]
    need(expected["lanes"]==6 and expected["distinct_source_roots"]==2 and expected["prior_root_overlap"]==0 and expected["diagnostic_overlay_edges"]==48 and expected["additional_edges_applied"]==0,"writer_prior_scope")
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_WRITER_CENSUS_PASS" and cal["validated_vulkan11"]==9 and set(cal["cases"])==set(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"writer_calibration")
    phase="exact_boundary_replay"
    captures=[]
    def capture(index,lanes,ids):
        need(not captures,"writer_capture")
        r=prior_census(index,lanes,ids);captures.append((index,lanes));return r
    need(prior_observe.__globals__["census"] is prior_census,"writer_global_identity")
    need(clone(prior_observe,{"census":capture})(a)==expected and len(captures)==1 and prior_observe.__globals__["census"] is prior_census,"writer_exact_replay")
    index,lanes=captures[0];p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(instructions(raw)==index.rows and typed_disassembly(p,index.rows)==index.complete and definitions(p,index.complete)==index.defs,"writer_binary_identity")
    phase="private_writer_census"
    result=census(index,lanes)
    need(result["lanes"]==6 and result["distinct_loads"]==2 and read(p,1024*1024)==raw,"writer_binary_identity")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_WRITER_CENSUS",prior_run=48477579731,
        exact_prior_boundary_replay=True,original_binary_unchanged=True,**result,
        diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,static_writer_census_only=True,
        complete_alias_analysis=False,complete_call_effect_proven=False,original_edges_admitted=False,aggregate_edges_added=False,
        call_return_edges_added=False,original_tracer_changed=False,executable_binary_changed=False,original_production_gate_changed=False,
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
              "local-writer-calibration","local-writer-actual","source-load-calibration","source-load-actual","private-boundary-calibration",
              "private-boundary-actual","private-writer-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("writer_skipped_store writer_call_shape writer_call_identity writer_callee_signature writer_callee_extent writer_callee_site writer_same_root_population writer_callee_load_order writer_post_partition writer_source_root writer_call_opcode writer_authored_population writer_authored_boundary writer_authored_call writer_authored_store writer_authored_post writer_receipt writer_prior_scope writer_calibration writer_capture writer_global_identity writer_exact_replay writer_binary_identity".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"writer_calibration")
        result=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_PRIVATE_WRITER_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_WRITER_CENSUS "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
