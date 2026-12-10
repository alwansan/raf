"""Join the two exact Private source-load call sites and classify writer SSA operands.

All analysis is on a validated immutable module. No call effects or graph
edges are admitted. The historical writer census is replayed unchanged.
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
from tools.gt_volumetric_unity.original_output_private_writer_census import (
    Refined, scan, callee, census as prior_census, observe as prior_observe)
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def writer_operand(index,value,owner,root):
    t=index.complete.get(value)
    need(t in index.m.types,"join_operand")
    kind=shape(index.m,t)
    source="not_load"
    if value in index.loads:
        f,b,p,a=index.loads[value]
        q=index.resolve(a[2]) if len(a)==3 else None
        source="unresolved"
        if q is not None:
            source="same_private_root" if q[0]==root else STORAGE.get(index.roots[q[0]][1],"other")+":"+index.root_kind(q[0],owner)
    return dict(shape=kind,width=index.m.width(t),definition=index.defs.get(value,"unknown"),
        load_source=source)


def writer_shape(index,fn,root,value,store_pos):
    definition=index.defs.get(value,"unknown")
    out=dict(definition=definition,extended_class="not_extended",operand_count=None,operands=[],result_type_exact=False)
    if definition!="OpExtInst":return out
    matches=[(pos,a) for pos,(op,a) in enumerate(index.rows) if op==12 and len(a)>=4 and a[1]==value]
    need(len(matches)==1,"join_definition")
    pos,a=matches[0]
    starts=[p for p,(op,args) in enumerate(index.rows) if op==54 and args[1]==fn]
    need(len(starts)==1 and starts[0]<pos<store_pos and not any(op==56 for op,_ in index.rows[starts[0]+1:pos]),"join_definition")
    need(index.complete.get(value)==a[0] and a[2] in index.imports,"join_definition")
    # Only classify these known GLSL.std.450 operations. An unrecognized
    # extended opcode stays opaque, with no operand-role interpretation.
    names={50:("glsl_fma",3),43:("glsl_fclamp",3),69:("glsl_normalize",1)}
    cls,n=names.get(a[3],("other_glsl",None)) if index.imports[a[2]] else ("other_import",None)
    out.update(extended_class=cls,operand_count=len(a)-4)
    if n is not None:
        need(len(a)==4+n and index.m.width(a[0]) is not None and all(index.complete.get(x)==a[0] for x in a[4:]),"join_operand")
        out.update(operands=[writer_operand(index,x,fn,root) for x in a[4:]],result_type_exact=True)
    return out


def exact_call(index,refined,lid,width):
    owner,block,at,a=index.loads[lid]
    q=index.resolve(a[2])
    need(len(a)==3 and index.m.width(a[0])==width and q is not None and q[1]==() and index.roots[q[0]]==(None,6,"variable"),"join_load")
    root=q[0]
    calls=[]
    for n in range(width):
        s,_,_=scan(refined,owner,block,at,root,(n,))
        need(s["first_boundary"]=="call_barrier","join_call")
        p=at-1-s["skipped_instructions"]
        op,call=index.rows[p]
        need(op==57 and len(call)>=3 and index.callers[call[1]]==(owner,call),"join_call")
        calls.append((p,call))
    need(all(x==calls[0] for x in calls),"join_call")
    return owner,block,root,calls[0][0],calls[0][1]


def inspect(index,refined,width,root,call):
    fn=call[2];sig=index.m.signature(fn)
    need(sig is not None,"join_call")
    ret,params,body=sig
    need(ret==call[0] and len(params)==len(call[3:]) and all(index.complete.get(x)==t for x,(t,_) in zip(call[3:],params,strict=True)),"join_call")
    out=dict(load_width=width,parameters=len(params),blocks=sum(op==248 for op,_ in body),
             signature_exact=True,analysis="unsupported_callee",same_root_stores=None,return_candidates=0,groups=[])
    if params or shape(index.m,ret)!="void" or out["blocks"]!=1 or not body or body[0][0]!=248 or body[-1]!=(253,()):return out
    stores=[]
    for f,b,p,a in index.stores:
        if f!=fn or not a:continue
        q=index.resolve(a[0])
        if q is not None and q[0]==root:stores.append((p,a,q))
    out["same_root_stores"]=len(stores)
    if len(stores)!=1:
        out["analysis"]="missing_or_multiple_root_stores";return out
    pos,a,q=stores[0];counts=Counter()
    for n in range(width):
        c=callee(refined,call,root,(n,))
        need(c["same_root_store_count"]==1,"join_root")
        w=writer_shape(index,fn,root,a[1],pos) if c["store"]["typed"] else None
        counts[json.dumps(dict(writer=c["store"],post_store=c["post_store"],return_scan=c["return_scan"],
            candidate=c["exact_writer_at_return_candidate"],ssa=w),sort_keys=True)]+=1
    out.update(analysis="single_root_store",groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(counts.items())],
        return_candidates=sum(n for k,n in counts.items() if json.loads(k)["candidate"]))
    return out


def census(index,lanes):
    loads={lid for lid,n in lanes}
    by_width={index.m.width(index.loads[lid][3][0]):lid for lid in loads}
    need(len(loads)==2 and set(by_width)=={2,4} and set(lanes)=={(lid,n) for w,lid in by_width.items() for n in range(w)},"join_population")
    refined=Refined(index.rows,index.complete,index.defs)
    records={w:exact_call(index,refined,lid,w) for w,lid in by_width.items()}
    a,b=records[2],records[4]
    need(a[2]!=b[2],"join_root")
    result=dict(lanes=6,distinct_loads=2,distinct_source_roots=2,
        distinct_call_sites=len({a[3],b[3]}),distinct_callees=len({a[4][2],b[4][2]}),
        same_caller_block=a[:2]==b[:2],
        rows=[inspect(index,refined,w,records[w][2],records[w][4]) for w in (2,4)])
    result["return_candidate_lanes"]=sum(r["return_candidates"] for r in result["rows"])
    return result


def fixtures():
    h=HEADER.replace("OpMemoryModel Logical GLSL450",'%90 = OpExtInstImport "GLSL.std.450"\nOpMemoryModel Logical GLSL450',1)
    h=h.replace("%20 = OpVariable","%40 = OpTypeVector %3 2\n%41 = OpTypePointer Private %40\n%42 = OpTypePointer Function %4\n%43 = OpTypeFunction %1 %42\n%44 = OpConstantComposite %40 %9 %10\n%20 = OpVariable",1)
    h+="%24 = OpVariable %41 Private\n"
    v="%200 = OpVariable %42 Function\n"
    a="%110 = OpFunctionCall %1 %220\n%300 = OpLoad %4 %22\n"
    b="OpStore %200 %300\n%301 = OpLoad %40 %24"
    store2="OpStore %24 %44\n"
    fma="%230 = OpExtInst %4 %90 Fma %11 %12 %11\nOpStore %22 %230"
    clamp="%230 = OpExtInst %4 %90 FClamp %11 %11 %12\nOpStore %22 %230"
    norm="%230 = OpExtInst %4 %90 Normalize %11\nOpStore %22 %230"
    return {
        "shared_fma":(h+function(100,v+a+b)+function(220,store2+fma),(1,1,6,"glsl_fma")),
        "separate_same_callee":(h+function(100,v+a+"%111 = OpFunctionCall %1 %220\n"+b)+function(220,store2+fma),(2,1,6,"glsl_fma")),
        "separate_callees":(h+function(100,v+a+"%111 = OpFunctionCall %1 %240\n"+b)+function(220,fma)+function(240,store2.strip()),(2,2,6,"glsl_fma")),
        "shared_clamp":(h+function(100,v+a+b)+function(220,store2+clamp),(1,1,4,"glsl_fclamp")),
        "shared_normalize":(h+function(100,v+a+b)+function(220,store2+norm),(1,1,4,"glsl_normalize")),
        "post_call":(h+function(100,v+a+b)+function(220,store2+"%231 = OpFunctionCall %1 %240\n"+fma)+function(240,""),(1,1,4,"glsl_fma")),
        "formal_callee":(h+function(100,v+a+"%111 = OpFunctionCall %1 %240 %200\n"+b)+function(220,fma)+
            "%240 = OpFunction %1 None %43\n%241 = OpFunctionParameter %42\n%242 = OpLabel\n"+store2+"OpReturn\nOpFunctionEnd\n",(2,2,4,"glsl_fma")),
        "missing_root":(h+function(100,v+a+b)+function(220,fma),(1,1,4,"glsl_fma")),
    }


def calibrate(output):
    global phase
    phase="authored_call_join"
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-output-private-call-join-") as d:
        tmp=Path(d)
        for name,(source,expected) in fixtures().items():
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes());types=validated_index(binary,rows)
            index=Index(rows,types,definitions(binary,types))
            r=census(index,{(lid,n) for lid,w in ((300,4),(301,2)) for n in range(w)})
            four=r["rows"][1];need(len(four["groups"])==1,"join_authored")
            s=four["groups"][0]["observation"]["ssa"]
            need((r["distinct_call_sites"],r["distinct_callees"],r["return_candidate_lanes"],s["extended_class"])==expected,"join_authored")
            need(s["result_type_exact"] and s["operand_count"]==len(s["operands"]) and all(x["definition"]=="OpConstantComposite" and x["width"]==4 for x in s["operands"]),"join_authored")
            cases[name]=r
    result=dict(status="AUTHORED_OUTPUT_PRIVATE_CALL_JOIN_PASS",validated_vulkan11=len(cases),cases=cases,
        original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_CALL_JOIN "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    receipt=json.loads(read(a.private_writer_actual,256*1024));cal=json.loads(read(a.private_call_join_calibration,256*1024))
    need(receipt["run"]==48480193272 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("runner_guard_pass","independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass")),"join_receipt")
    expected=receipt["observed"]
    need(expected["lanes"]==6 and expected["distinct_loads"]==2 and expected["diagnostic_overlay_edges"]==48 and expected["additional_edges_applied"]==0,"join_receipt")
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_CALL_JOIN_PASS" and cal["validated_vulkan11"]==8 and set(cal["cases"])==set(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"join_calibration")
    phase="exact_writer_replay"
    captures=[]
    def capture(index,lanes):
        need(not captures,"join_capture")
        r=prior_census(index,lanes);captures.append((index,lanes));return r
    need(prior_observe.__globals__["census"] is prior_census,"join_replay")
    need(clone(prior_observe,{"census":capture})(a)==expected and len(captures)==1 and prior_observe.__globals__["census"] is prior_census,"join_replay")
    index,lanes=captures[0];p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(instructions(raw)==index.rows and typed_disassembly(p,index.rows)==index.complete and definitions(p,index.complete)==index.defs,"join_binary")
    phase="call_join"
    result=census(index,lanes)
    four=result["rows"][1]
    need(four["return_candidates"]==4 and all(g["observation"]["ssa"]["definition"]=="OpExtInst" for g in four["groups"]),"join_four")
    need(read(p,1024*1024)==raw,"join_binary")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_CALL_JOIN",prior_run=48480193272,exact_prior_writer_replay=True,
        original_binary_unchanged=True,**result,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_writer_census_only=True,complete_alias_analysis=False,complete_call_effect_proven=False,original_edges_admitted=False,
        aggregate_edges_added=False,call_return_edges_added=False,original_tracer_changed=False,executable_binary_changed=False,
        original_production_gate_changed=False,private_names_or_payload_exported=False,negative_nonuse_proven=False,
        numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)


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
              "private-boundary-actual","private-writer-calibration","private-writer-actual","private-call-join-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("join_load join_call join_definition join_operand join_root join_population join_calibration join_authored join_receipt join_capture join_replay join_binary join_four".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"join_calibration")
        result=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_PRIVATE_CALL_JOIN_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_WRITER_CENSUS "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
