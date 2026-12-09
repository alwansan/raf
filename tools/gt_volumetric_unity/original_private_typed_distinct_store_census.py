"""Replay exact original Private frontier with calibrated distinct-store skip.

The historical diagnostics are replayed verbatim. The calibrated classifier
runs separately on the validated original and certified non-executable
shadow; no edges are applied to the original tracer or executable.
"""
import argparse
import inspect
import json
import sys
from collections import Counter
from pathlib import Path
from types import FunctionType

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import classify
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import classify_typed
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, pointer_origin
from tools.gt_volumetric_unity.original_private_reaching_definition_census import observe as prior_census
from tools.gt_volumetric_unity.original_private_store_predicate_census import observe as prior_predicate

DECISIONS={"admitted_cross_block","unsupported_target","unsupported_cfg",
           "unreachable_cfg","cycle","unsupported_store_operands",
           "unknown_store_pointer_or_type","store_type","same_block_store",
           "opaque_call","unsupported_instruction","entry_without_store",
           "multiple_predecessors","non_unconditional_predecessor","hop_bound","block_bound"}


def traced(fn,args,hook):
    def global_trace(frame,event,arg):
        return hook if event=="call" and frame.f_code is fn.__code__ else None
    need(sys.gettrace() is None,"trace_available")
    try:
        sys.settrace(global_trace)
        result=fn(*args)
    finally:
        sys.settrace(None)
    need(result==fn(*args),"trace_identity")
    return result


def observe(a):
    pred=json.loads(read(a.predicate_actual,256*1024))
    cal=json.loads(read(a.typed_actual,256*1024))
    census=json.loads(read(a.census_actual,256*1024))
    need(pred["run"]==48404217242 and pred["conclusion"]=="success" and
         pred["independent_aggregate_pass"] and pred["private_cleanup_pass"],"predicate_receipt")
    need(cal["run"]==48406164186 and cal["conclusion"]=="success" and
         cal["independent_aggregate_pass"] and cal["runner_guard_pass"],"calibration_receipt")
    co=cal["observed"]
    need((co["validated_vulkan11"],co["prior_cases_exact"],co["new_cases"],
          co["new_positive_cases"],co["new_positive_lanes"],co["new_nonadmitted_cases"])==
          (26,18,8,2,5,6),"calibration_population")
    need(co["missing_complete_index_rejected"] and co["conflicting_complete_index_rejected"] and
         co["prior_predicate_exact"] and not co["original_read"] and not co["original_edges_admitted"],"calibration_scope")
    need(prior_predicate(a)==pred["observed"],"predicate_exact_replay")
    # prior_predicate validates the original and preserves the input bytes.
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024)
    rows=instructions(raw)
    complete=typed_disassembly(p,rows)
    m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(complete)
    roots,chains,_=index_roots(m,rows)
    owners={}
    owner=None
    for op,operands in rows:
        if op==54:owner=operands[1]
        elif op==56:owner=None
        elif op==61:
            need(owner is not None and operands[1] not in owners,"load_owner")
            owners[operands[1]]=owner
    old_src,old_start=inspect.getsourcelines(classify)
    old_reject=[old_start+i for i,s in enumerate(old_src)
                if 'return reject("unknown_store_pointer_or_type", hops)' in s]
    new_src,new_start=inspect.getsourcelines(classify_typed)
    skip=[new_start+i+1 for i,s in enumerate(new_src)
          if "and val not in values and complete_types.get(val) == dt):" in s
          and new_src[i+1].strip()=="continue"]
    term={}
    for i,s in enumerate(new_src):
        for reason in ("unsupported_store_operands","unknown_store_pointer_or_type",
                       "store_type","same_block_store","opaque_call","unsupported_instruction"):
            if 'return reject("'+reason+'", hops)' in s:
                need(reason not in term.values(),"terminal_hook_unique")
                term[new_start+i]=reason
    need(len(old_reject)==len(skip)==1 and len(term)==6,"trace_hooks")
    observed={"raw":{},"shadow":{}}

    def wrapped(view,load_id):
        kind="raw" if view==rows else "shadow"
        need(load_id in owners and load_id not in observed[kind],"load_scope")
        rejects=[]
        def old_hook(frame,event,arg):
            if event=="line" and frame.f_lineno==old_reject[0]:
                d=frame.f_locals
                rejects.append((d["root"],d["dst"],d["val"]))
            return old_hook
        old=traced(classify,(view,load_id),old_hook)
        skips=[];terminal=[]
        def new_hook(frame,event,arg):
            if event=="line":
                d=frame.f_locals
                if frame.f_lineno==skip[0]:
                    root,dst,val=d["root"],d["dst"],d["val"]
                    need(dst!=root and roots.get(dst)==(owners[load_id],7,"variable") and
                         dst not in chains and pointer_origin(m,roots,chains,owners[load_id],dst)=="caller_local_whole" and
                         d["dt"] is not None and val not in d["values"] and complete.get(val)==d["dt"],"skip_domain")
                    skips.append((root,dst,val))
                elif frame.f_lineno in term:
                    terminal.append((term[frame.f_lineno],d["op"]))
            return new_hook
        typed=traced(classify_typed,(view,load_id,complete),new_hook)
        need(typed["decision"] in DECISIONS and type(typed["hops"]) is int and 0<=typed["hops"]<=4,"decision_domain")
        lanes=typed["lanes"]
        if typed["decision"]=="admitted_cross_block":
            need(1<=typed["hops"]<=4 and len(lanes)==4 and
                 all(type(x) is list and len(x)==3 and all(type(y) is int for y in x) for x in lanes) and
                 [x[0] for x in lanes]==list(range(4)) and all(x[0]==x[2] for x in lanes) and
                 len({x[1] for x in lanes})==1,"candidate_lanes")
        else:
            need(not lanes,"blocked_lanes")
        need(len(terminal)<=1 and (not terminal or terminal[0][0]==typed["decision"]),"terminal_scope")
        opcode=terminal[0][1] if terminal else None
        need(opcode is None or type(opcode) is int and 0<=opcode<=65535,"opcode_domain")
        if kind=="raw":
            need(old==typed==dict(decision="opaque_call",hops=0,lanes=[]) and not rejects and not skips and opcode==57,"raw_unchanged")
        else:
            need(old==dict(decision="unknown_store_pointer_or_type",hops=0,lanes=[]) and
                 len(rejects)==1 and 1<=len(skips)<=4096 and skips[0]==rejects[0],"exact_first_skip")
        observed[kind][load_id]=(typed,len(skips),opcode)
        # Never substitute the new classifier into the historical result.
        return old

    g=dict(prior_census.__globals__)
    need(g["classify"] is classify,"historical_classifier")
    g["classify"]=wrapped
    clone=FunctionType(prior_census.__code__,g,prior_census.__name__,prior_census.__defaults__,prior_census.__closure__)
    need(clone(a)==census["observed"],"prior_census_exact")
    need(prior_census.__globals__["classify"] is classify,"original_globals_unchanged")
    need(len(observed["raw"])==2 and observed["raw"].keys()==observed["shadow"].keys(),"exact_load_population")
    groups=Counter()
    for i,(r,rs,ro) in observed["raw"].items():
        s,ss,so=observed["shadow"][i]
        groups[(r["decision"],r["hops"],ro,s["decision"],s["hops"],so,ss)]+=1
    result=[]
    for key,n in sorted(groups.items(),key=lambda x:str(x[0])):
        rd,rh,ro,sd,sh,so,sk=key
        result.append(dict(raw_decision=rd,raw_hops=rh,raw_terminal_opcode=ro,
                           shadow_decision=sd,shadow_hops=sh,shadow_terminal_opcode=so,
                           skipped_distinct_stores_per_load=sk,loads=n,lanes=4*n))
    need(sum(x["lanes"] for x in result)==8 and read(p,1024*1024)==raw,"exact_population_and_bytes")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_TYPED_DISTINCT_STORE_CENSUS",
                predicate_run=48404217242,calibration_run=48406164186,census_run=48402323556,
                prior_predicate_exact=True,prior_census_exact=True,calibration_authenticated=True,
                validated_original_replayed=True,trace_identity=True,classifier_globals_unchanged=True,
                exact_first_rejected_store_skipped=True,distinct_loads=2,terminal_lanes=8,
                groups=result,raw_candidates=0,
                shadow_hypothetical_candidates=sum(x["lanes"] for x in result if x["shadow_decision"]=="admitted_cross_block"),
                total_shadow_skip_events=sum(x["loads"]*x["skipped_distinct_stores_per_load"] for x in result),
                previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
                shadow_validated_or_executable=False,original_edges_admitted=False,
                original_tracer_changed=False,executable_binary_changed=False,
                original_production_gate_changed=False,private_names_or_payload_exported=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,
                final_output_verified=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:
        o=observe(a)
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_TYPED_DISTINCT_STORE_CENSUS_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_TYPED_DISTINCT_STORE_CENSUS "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
