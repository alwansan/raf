"""Certify only distinct, uninitialized Function entry declarations.

Preserve all previous interval decisions. Reclassify only validated local
declarations and verify the exact writer value and candidate lanes privately.
No executable or memory graph modification.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import FunctionType

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure
from tools.gt_volumetric_unity.original_private_caller_interval_census import (
    observe as previous_observe, classify as previous_classify, interval as previous_interval, positions)

phase="setup"


def declarations(rows,complete,root):
    m=SwitchModule(rows)
    variables,_,_,_,_,first=positions(rows)
    eligible=set()
    owner=block=None
    prologue=False
    for i,(op,a) in enumerate(rows):
        if op==54:
            owner=a[1];block=None;prologue=False
        elif op==56:
            owner=block=None;prologue=False
        elif op==248:
            block=a[0];prologue=owner is not None and first.get(owner)==block
        elif owner is not None and block is not None:
            if op in (8,317):
                continue
            if op!=59:
                prologue=False
                continue
            if not prologue or len(a)!=3 or a[2]!=7 or a[1]==root:
                continue
            t,v,_=a
            p=m.types.get(t,(0,()))
            if p[0]==32 and len(p[1])==2 and p[1][0]==7 and p[1][1] in m.types and complete.get(v)==t and variables.get(v)==(owner,a):
                eligible.add(i)
    return eligible


def improved_interval(rows,complete,root,start,end):
    old=previous_interval(rows,complete,root,start,end)
    good=declarations(rows,complete,root)
    n=sum(i in good for i in range(start,end))
    need(n<=old["blocked"].get("59",0),"declaration_subset")
    allowed=dict(old["allowed"]);blocked=dict(old["blocked"])
    if n:
        allowed["uninitialized_function_declaration"]=n
        left=blocked["59"]-n
        if left:blocked["59"]=left
        else:del blocked["59"]
    return dict(instructions=old["instructions"],allowed=dict(sorted(allowed.items())),blocked=dict(sorted(blocked.items())),
                no_write_interval_certified=not blocked)


def improved_classify(rows,view,complete,ids,expected_removed=None):
    # A copied globals dictionary only changes the interval helper for the
    # isolated replay. The exact historical function and its globals remain.
    g=dict(previous_classify.__globals__)
    need(g["interval"] is previous_interval,"interval_identity")
    g["interval"]=improved_interval
    clone=FunctionType(previous_classify.__code__,g,previous_classify.__name__,
                       previous_classify.__defaults__,previous_classify.__closure__)
    o=clone(rows,view,complete,ids,expected_removed)
    need(previous_classify.__globals__["interval"] is previous_interval,"interval_identity")
    variables,loads,stores,calls,entries,first=positions(rows)
    target=[loads[i] for i in sorted(ids)]
    owner,_,_,a=target[0]
    t,_,root=a
    m=SwitchModule(rows)
    need(m.width(t)==4 and len(variables[root][1])==3 and m.types.get(complete.get(root))==(32,(6,t)),"root_type")
    writer=[x for x in stores if x[3][0]==root]
    need(len(writer)==1 and len(writer[0][3])==2 and complete.get(writer[0][3][1])==t,"writer_type")
    # Recompute the per-load partition directly instead of inferring identity
    # from sorted anonymous groups. The exact candidate endpoints stay private.
    candidates={}
    wf,wb,wp,wa=writer[0]
    cf,cb,cp,ca=next(x for x in calls if x[3][2]==owner)
    caller=improved_interval(view,complete,root,wp+1,cp)
    raw_decl=declarations(rows,complete,root)
    view_decl=declarations(view,complete,root)
    need(raw_decl==view_decl,"declaration_view_identity")
    relevant=set()
    for lid,(f,b,p,la) in zip(sorted(ids),target,strict=True):
        start=next(i for i in range(p-1,-1,-1) if rows[i][0]==248)+1
        relevant.update(i for i in raw_decl if start<=i<p)
        prefix=improved_interval(view,complete,root,start,p)
        if caller["no_write_interval_certified"] and prefix["no_write_interval_certified"]:
            for lane in range(4):
                need((lid,lane) not in candidates,"lane_duplicate")
                candidates[(lid,lane)]=(wa[1],lane)
    need(len(candidates)==o["shadow_interval_candidate_lanes"] and all(k[1]==v[1] and complete.get(v[0])==t for k,v in candidates.items()),"candidate_identity")
    return o,dict(distinct_certified_entry_declarations=len(relevant),
                  exact_candidate_lane_count=len(candidates),candidate_lane_identity_exact=True,
                  common_whole_writer_value=True,local_declaration_view_identity=True)


def fixture(prefix,after="",caller=""):
    return (HEADER+function(100,"OpStore %22 %11\n"+caller+"%110 = OpFunctionCall %1 %200")+
            function(200,prefix+"%300 = OpLoad %4 %22\n"+after+"%301 = OpLoad %4 %22")+
            function(210,""))


def calibrate(output):
    global phase
    phase="authored_declaration_calibration"
    cases={
        "uninitialized_local":(fixture("%302 = OpVariable %15 Function\n"),8,1),
        "two_uninitialized_locals":(fixture("%302 = OpVariable %15 Function\n%303 = OpVariable %15 Function\n"),8,2),
        "initialized_local_blocked":(fixture("%302 = OpVariable %15 Function %9\n"),0,0),
        "mixed_local_declarations":(fixture("%302 = OpVariable %15 Function\n%303 = OpVariable %15 Function %9\n"),0,1),
        "opaque_call_preserved":(fixture("%302 = OpVariable %15 Function\n","%111 = OpFunctionCall %1 %210\n"),4,1),
        "derived_store_preserved":(fixture("%302 = OpVariable %15 Function\n","%303 = OpAccessChain %5 %22 %14\nOpStore %303 %9\n"),4,1),
        "caller_barrier_preserved":(fixture("%302 = OpVariable %15 Function\n",caller="%111 = OpFunctionCall %1 %210\n"),0,1),
    }
    results={}
    with tempfile.TemporaryDirectory(prefix="gt-private-declarations-") as d:
        tmp=Path(d)
        for name,(source,lanes,count) in cases.items():
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes());index=validated_index(binary,rows)
            old=previous_classify(rows,rows,index,{300,301},0)
            new,extra=improved_classify(rows,rows,index,{300,301},0)
            need(old["shadow_interval_candidate_lanes"]==0 and new["shadow_interval_candidate_lanes"]==lanes and extra["distinct_certified_entry_declarations"]==count,"authored_case")
            results[name]=dict(prior=old,improved=new,identity=extra)
            if name=="uninitialized_local":
                for bad in (None,5):
                    altered=dict(index)
                    if bad is None:del altered[302]
                    else:altered[302]=bad
                    blocked,_=improved_classify(rows,rows,altered,{300,301},0)
                    need(blocked["shadow_interval_candidate_lanes"]==0,"declaration_index_control")
    o=dict(status="AUTHORED_PRIVATE_LOCAL_DECLARATION_PASS",validated_vulkan11=len(results),
           cases=results,missing_type_blocked=True,wrong_type_blocked=True,original_read=False,
           original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_LOCAL_DECLARATION "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    actual=json.loads(read(a.interval_actual,256*1024))
    cal=json.loads(read(a.declaration_calibration,256*1024))
    need(actual["run"]==48419329157 and actual["conclusion"]=="success" and actual["independent_aggregate_pass"] and actual["authored_calibration_independent_pass"] and actual["private_cleanup_pass"],"interval_receipt")
    expected=actual["observed"]
    need(expected["terminal_lanes"]==8 and expected["caller_shadow"]["no_write_interval_certified"] and expected["shadow_interval_candidate_lanes"]==0 and len(expected["load_prefixes"])==2 and all(g["shadow"]["blocked"]=={"59":10} for g in expected["load_prefixes"]),"declaration_frontier")
    need(cal["status"]=="AUTHORED_PRIVATE_LOCAL_DECLARATION_PASS" and cal["validated_vulkan11"]==7 and cal["missing_type_blocked"] and cal["wrong_type_blocked"] and not cal["original_read"] and not cal["original_edges_admitted"],"declaration_calibration")
    phase="exact_prior_replay"
    captured=[]
    def wrapper(rows,view,complete,ids,expected_removed=None):
        need(not captured,"capture_scope")
        old=previous_classify(rows,view,complete,ids,expected_removed)
        new,extra=improved_classify(rows,view,complete,ids,expected_removed)
        captured.append((old,new,extra))
        return old
    g=dict(previous_observe.__globals__)
    need(g["classify"] is previous_classify,"classify_identity")
    g["classify"]=wrapper
    clone=FunctionType(previous_observe.__code__,g,previous_observe.__name__,previous_observe.__defaults__,previous_observe.__closure__)
    need(clone(a)==expected and len(captured)==1,"exact_interval_replay")
    need(previous_observe.__globals__["classify"] is previous_classify,"classify_identity")
    phase="declaration_partition"
    old,new,extra=captured[0]
    need(old["caller_raw"]==new["caller_raw"] and old["caller_shadow"]==new["caller_shadow"],"caller_preserved")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_LOCAL_DECLARATION_CENSUS",prior_run=48419329157,
                prior_exact=True,original_shadow_recertified=True,validated_original_replayed=True,
                classifier_globals_unchanged=True,distinct_loads=2,terminal_lanes=8,
                old_interval=old,improved_interval=new,**extra,
                previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
                hypothetical_candidates_only=True,complete_alias_analysis=False,
                original_edges_admitted=False,original_tracer_changed=False,executable_binary_changed=False,
                original_production_gate_changed=False,private_names_or_payload_exported=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
                production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration",
              "vector-actual","diagnostic-failure","profile-control","root-actual","interval-calibration",
              "interval-actual","declaration-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("declaration_subset interval_identity root_type writer_type declaration_view_identity lane_duplicate candidate_identity authored_case declaration_index_control interval_receipt declaration_frontier declaration_calibration capture_scope classify_identity exact_interval_replay caller_preserved".split())
    try:
        if a.calibrate:
            calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"declaration_calibration")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_PRIVATE_LOCAL_DECLARATION_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_LOCAL_DECLARATION_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
