"""Exact original vector frontier census after separate authored calibration.

Replays the independently verified typed-store diagnostic with its original
classifier result, then observes the newly calibrated arithmetic classifier
on the same private views. No source IDs, values, or new edges are published.
"""
import argparse
import inspect
import json
from pathlib import Path
from types import FunctionType
from collections import Counter
from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import classify_typed
from tools.gt_volumetric_unity.authored_private_arithmetic_boundary import (
    classify_arithmetic, arithmetic_kind, import_index)
from tools.gt_volumetric_unity.authored_private_vector_boundary import classify_vector, composite_kind
from tools.gt_volumetric_unity.original_private_typed_distinct_store_census import (
    observe as previous_observe, traced, DECISIONS)


def observe(a):
    receipt=json.loads(read(a.typed_census_actual,256*1024))
    cal=json.loads(read(a.arithmetic_calibration,256*1024))
    need(receipt["run"]==48408127707 and receipt["conclusion"]=="success" and
         receipt["independent_aggregate_pass"] and receipt["private_cleanup_pass"],"prior_receipt")
    expected=receipt["observed"]
    need(expected["distinct_loads"]==2 and expected["terminal_lanes"]==8 and
         sorted((x["shadow_terminal_opcode"],x["lanes"]) for x in expected["groups"])==[(12,4),(133,4)],"prior_population")
    need(cal["status"]=="AUTHORED_PRIVATE_ARITHMETIC_BOUNDARY_PASS" and cal["frontier_exact"] and
         (cal["prior_cases_exact"],cal["validated_vulkan11"],cal["new_cases"],
          cal["new_positive_cases"],cal["new_positive_lanes"],cal["new_nonadmitted_cases"])==(26,37,11,5,14,6),"calibration")
    need(cal["allowed_arithmetic"]==["float32_fmul","float32_glsl_fma"] and
         len(cal["negative_index_controls"])==2 and
         all(all(x.values()) for x in cal["negative_index_controls"].values()) and
         not any(cal[k] for k in ("original_read","original_edges_admitted","original_tracer_changed",
                                 "executable_binary_changed","arithmetic_value_edges_added")),"calibration_scope")
    actual=json.loads(read(a.arithmetic_actual,256*1024))
    vec=json.loads(read(a.vector_calibration,256*1024))
    need(actual["run"]==48410219647 and actual["conclusion"]=="success" and
         actual["independent_aggregate_pass"] and actual["authored_calibration_independent_pass"] and actual["private_cleanup_pass"],"arithmetic_actual")
    need(actual["calibration"]==cal,"arithmetic_calibration_identity")
    need(vec["status"]=="AUTHORED_PRIVATE_VECTOR_BOUNDARY_PASS" and vec["frontier_exact"] and
         (vec["prior_cases_exact"],vec["validated_vulkan11"],vec["new_cases"],vec["new_positive_cases"],
          vec["new_positive_lanes"],vec["new_nonadmitted_cases"])==(37,53,16,8,32,8),"vector_calibration")
    need(vec["old_results"]==cal["old_results"] and vec["typed_results"]==cal["typed_results"] and
         vec["arithmetic_results"]=={k:v["arithmetic"] for k,v in cal["new_results"].items()},"vector_regression")
    need(vec["allowed_vector_ops"]==["vector_shuffle","vector_construct","vector_extract","vector_insert"] and
         len(vec["negative_index_controls"])==4 and all(all(x.values()) for x in vec["negative_index_controls"].values()) and
         not any(vec[k] for k in ("original_read","original_edges_admitted","original_tracer_changed",
                                 "executable_binary_changed","arithmetic_value_edges_added","vector_value_edges_added")),"vector_scope")
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024)
    rows=instructions(raw)
    old_lines,old_start=inspect.getsourcelines(classify_typed)
    old_loc=[old_start+i for i,s in enumerate(old_lines)
             if 'return reject("unsupported_instruction", hops)' in s]
    new_lines,new_start=inspect.getsourcelines(classify_arithmetic)
    new_loc=[new_start+i+1 for i,s in enumerate(new_lines)
             if 'if arithmetic_kind(op, a, types, imports, complete_types) is not None:' in s
             and new_lines[i+1].strip()=="continue"]
    term={}
    for i,s in enumerate(new_lines):
        for reason in ("unsupported_store_operands","unknown_store_pointer_or_type",
                       "store_type","same_block_store","opaque_call","unsupported_instruction"):
            if 'return reject("'+reason+'", hops)' in s:
                need(reason not in term.values(),"terminal_unique")
                term[new_start+i]=reason
    need(len(old_loc)==len(new_loc)==1 and len(term)==6,"trace_hooks")
    views={"raw":{},"shadow":{}}
    vector_views={"raw":{},"shadow":{}}
    vector_lines,vector_start=inspect.getsourcelines(classify_vector)
    vector_loc=[vector_start+i+1 for i,s in enumerate(vector_lines)
                if "if composite_kind(op, a, types, complete_types) is not None:" in s
                and vector_lines[i+1].strip()=="continue"]
    vector_term={}
    for i,s in enumerate(vector_lines):
        for reason in ("unsupported_store_operands","unknown_store_pointer_or_type",
                       "store_type","same_block_store","opaque_call","unsupported_instruction"):
            if 'return reject("'+reason+'", hops)' in s:
                need(reason not in vector_term.values(),"vector_terminal_unique")
                vector_term[vector_start+i]=reason
    need(len(vector_loc)==1 and len(vector_term)==6,"vector_hooks")

    def vector_replay(view,load_id,complete,kind,arithmetic_result,prior_terminal):
        crossed=[];terminal=[]
        def hook(frame,event,arg):
            if event=="line":
                d=frame.f_locals
                if frame.f_lineno==vector_loc[0]:
                    op,operands=d["op"],d["a"]
                    match=composite_kind(op,operands,d["types"],complete)
                    need(match in ("vector_shuffle","vector_construct","vector_extract","vector_insert"),"vector_domain")
                    crossed.append((op,operands,match))
                elif frame.f_lineno in vector_term:
                    terminal.append((vector_term[frame.f_lineno],d["op"]))
            return hook
        new=traced(classify_vector,(view,load_id,complete),hook)
        need(new["decision"] in DECISIONS and type(new["hops"]) is int and 0<=new["hops"]<=4,"vector_decision")
        if new["decision"]=="admitted_cross_block":
            ls=new["lanes"]
            need(1<=new["hops"]<=4 and len(ls)==4 and
                 all(len(x)==3 and all(type(y) is int for y in x) for x in ls) and
                 [x[0] for x in ls]==list(range(4)) and all(x[0]==x[2] for x in ls) and
                 len({x[1] for x in ls})==1,"vector_candidate_lanes")
        else:
            need(not new["lanes"],"vector_blocked_lanes")
        need(len(terminal)<=1 and (not terminal or terminal[0][0]==new["decision"]),"vector_terminal_scope")
        opcode=terminal[0][1] if terminal else None
        need(load_id not in vector_views[kind],"vector_load_identity")
        if kind=="raw":
            need(new==arithmetic_result==dict(decision="opaque_call",hops=0,lanes=[]) and not crossed and opcode==57,"vector_raw_unchanged")
            vector_views[kind][load_id]=True
        else:
            need(arithmetic_result==dict(decision="unsupported_instruction",hops=0,lanes=[]) and
                 len(prior_terminal)==1 and prior_terminal[0][:2]==("unsupported_instruction",79),"vector_prior_exact")
            first=prior_terminal[0][2]
            if crossed:
                need(crossed[0]==(79,first,"vector_shuffle"),"vector_first_exact")
            else:
                need(new==arithmetic_result and opcode==79,"vector_unmatched_preserved")
            counts=Counter(x[2] for x in crossed)
            vector_views[kind][load_id]=dict(first_shuffle_certified=bool(crossed),
                vector_skips=dict(sorted(counts.items())),decision=new["decision"],hops=new["hops"],
                terminal_opcode=opcode,lanes=4)


    def capture(fn,args,callback):
        old=traced(fn,args,callback)
        if fn is not classify_typed:
            return old
        view,load_id,complete=args
        kind="raw" if view==rows else "shadow"
        need(load_id not in views[kind],"load_scope")
        rejected=[]
        def old_hook(frame,event,arg):
            if event=="line" and frame.f_lineno==old_loc[0]:
                d=frame.f_locals
                op,operands=d["op"],d["a"]
                # Only local identities, never emitted.
                match=arithmetic_kind(op,operands,d["types"],import_index(view),complete)
                is_glsl=op==12 and len(operands)>=4 and import_index(view).get(operands[2]) is True
                ext_kind=("glsl_fma" if is_glsl and operands[3]==50 else
                          "other_glsl" if is_glsl else "other_import") if op==12 else "not_extended"
                rejected.append((op,operands,match,ext_kind))
            return old_hook
        need(traced(fn,args,old_hook)==old,"old_trace_identity")
        admitted=[];terminal=[]
        def new_hook(frame,event,arg):
            if event=="line":
                d=frame.f_locals
                if frame.f_lineno==new_loc[0]:
                    op,operands=d["op"],d["a"]
                    match=arithmetic_kind(op,operands,d["types"],d["imports"],complete)
                    need(match in ("fmul","glsl_fma"),"arithmetic_domain")
                    admitted.append((op,operands,match))
                elif frame.f_lineno in term:
                    terminal.append((term[frame.f_lineno],d["op"],d["a"]))
            return new_hook
        new=traced(classify_arithmetic,args,new_hook)
        need(new["decision"] in DECISIONS and type(new["hops"]) is int and 0<=new["hops"]<=4,"decision")
        if new["decision"]=="admitted_cross_block":
            ls=new["lanes"]
            need(1<=new["hops"]<=4 and len(ls)==4 and
                 all(len(x)==3 and all(type(y) is int for y in x) for x in ls) and
                 [x[0] for x in ls]==list(range(4)) and all(x[0]==x[2] for x in ls) and
                 len({x[1] for x in ls})==1,"candidate_lanes")
        else:
            need(not new["lanes"],"blocked_lanes")
        need(len(terminal)<=1 and (not terminal or terminal[0][0]==new["decision"]),"terminal_scope")
        opcode=terminal[0][1] if terminal else None
        if kind=="raw":
            need(old==new==dict(decision="opaque_call",hops=0,lanes=[]) and not rejected and not admitted and opcode==57,"raw_unchanged")
            views[kind][load_id]=True
        else:
            need(old==dict(decision="unsupported_instruction",hops=0,lanes=[]) and
                 len(rejected)==1 and rejected[0][0] in (12,133),"shadow_scope")
            op,operands,match,ext_kind=rejected[0]
            if match:
                need(admitted and admitted[0]==(op,operands,match),"first_exact_arithmetic")
            else:
                need(not admitted and new==old and opcode==op,"unmatched_barrier_preserved")
            counts=Counter(x[2] for x in admitted)
            views[kind][load_id]=dict(prior_opcode=op,extended_instruction_kind=ext_kind,
                first_arithmetic_certified=match is not None,arithmetic_skips=dict(sorted(counts.items())),
                decision=new["decision"],hops=new["hops"],terminal_opcode=opcode,lanes=4)
        vector_replay(view,load_id,complete,kind,new,terminal)
        return old

    g=dict(previous_observe.__globals__)
    need(g["traced"] is traced,"historical_globals")
    g["traced"]=capture
    clone=FunctionType(previous_observe.__code__,g,previous_observe.__name__,
                       previous_observe.__defaults__,previous_observe.__closure__)
    need(clone(a)==expected,"prior_exact_replay")
    need(previous_observe.__globals__["traced"] is traced and len(views["raw"])==2 and
         views["raw"].keys()==views["shadow"].keys(),"scope")
    groups=sorted(views["shadow"].values(),key=lambda x:x["prior_opcode"])
    need([g["prior_opcode"] for g in groups]==[12,133] and read(p,1024*1024)==raw,"exact_population_and_bytes")
    historical=dict(status="OBSERVED_ORIGINAL_PRIVATE_ARITHMETIC_BOUNDARY_CENSUS",
                prior_run=48408127707,prior_exact=True,authored_calibration_same_job=True,
                original_replay_unchanged=True,validated_original_replayed=True,
                classifier_globals_unchanged=True,raw_unchanged=True,distinct_loads=2,terminal_lanes=8,
                groups=groups,first_arithmetic_certified_lanes=sum(g["lanes"] for g in groups if g["first_arithmetic_certified"]),
                hypothetical_candidates=sum(g["lanes"] for g in groups if g["decision"]=="admitted_cross_block"),
                previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
                shadow_validated_or_executable=False,original_edges_admitted=False,
                original_tracer_changed=False,executable_binary_changed=False,
                arithmetic_value_edges_added=False,call_return_edges_added=False,
                original_production_gate_changed=False,private_names_or_payload_exported=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,
                final_output_verified=False,production=False,device=False,XAPK=False)
    need(historical==actual["observed"],"arithmetic_exact_replay")
    need(len(vector_views["raw"])==2 and vector_views["raw"].keys()==vector_views["shadow"].keys()==views["raw"].keys(),"vector_population")
    rows_out=sorted((dict(v,prior_arithmetic_opcode=views["shadow"][i]["prior_opcode"])
                     for i,v in vector_views["shadow"].items()),key=lambda x:x["prior_arithmetic_opcode"])
    need([x["prior_arithmetic_opcode"] for x in rows_out]==[12,133] and read(p,1024*1024)==raw,"vector_exact_population")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_VECTOR_BOUNDARY_CENSUS",
        prior_run=48410219647,prior_exact=True,authored_calibration_same_job=True,
        original_replay_unchanged=True,validated_original_replayed=True,
        classifier_globals_unchanged=True,raw_unchanged=True,distinct_loads=2,terminal_lanes=8,
        groups=rows_out,first_shuffle_certified_lanes=sum(x["lanes"] for x in rows_out if x["first_shuffle_certified"]),
        hypothetical_candidates=sum(x["lanes"] for x in rows_out if x["decision"]=="admitted_cross_block"),
        previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
        shadow_validated_or_executable=False,original_edges_admitted=False,
        original_tracer_changed=False,executable_binary_changed=False,arithmetic_value_edges_added=False,
        vector_value_edges_added=False,call_return_edges_added=False,original_production_gate_changed=False,
        private_names_or_payload_exported=False,negative_nonuse_proven=False,numeric_equivalence_verified=False,
        final_output_verified=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:
        o=observe(a)
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_VECTOR_BOUNDARY_CENSUS_FAILED "+type(exc).__name__)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_VECTOR_BOUNDARY_CENSUS "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
