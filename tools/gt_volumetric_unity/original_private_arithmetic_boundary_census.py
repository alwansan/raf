"""Exact original arithmetic frontier census after separate authored calibration.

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
                    terminal.append((term[frame.f_lineno],d["op"]))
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
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_ARITHMETIC_BOUNDARY_CENSUS",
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


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:
        o=observe(a)
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_ARITHMETIC_BOUNDARY_CENSUS_FAILED "+type(exc).__name__)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_ARITHMETIC_BOUNDARY_CENSUS "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
