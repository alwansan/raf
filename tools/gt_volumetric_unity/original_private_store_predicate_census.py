"""Diagnose the exact two rejected Private-load store predicates.

The successful prior census is replayed with a private copy of its globals.
Only the classifier's rejection frame is observed. Neither the validated
original, the non-executable shadow view, nor any acceptance rule changes.
No original IDs, instructions, strings, or payloads are exported.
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
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, pointer_origin, shape
from tools.gt_volumetric_unity.original_private_reaching_definition_census import observe as prior_observe


def observe(a):
    receipt=json.loads(read(a.census_actual,256*1024))
    need(receipt["run"]==48402323556 and receipt["conclusion"]=="success" and receipt["independent_aggregate_pass"] and receipt["private_cleanup_pass"],"prior_receipt")
    expected=receipt["observed"]
    need(expected["distinct_loads"]==2 and expected["terminal_lanes"]==8 and expected["paired_decisions"]==[
        dict(raw_decision="opaque_call",raw_hops=0,shadow_decision="unknown_store_pointer_or_type",shadow_hops=0,lanes=8)],"prior_exact_population")
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024)
    rows=instructions(raw)
    m=SwitchModule(rows)
    indexed=typed_disassembly(p,rows)
    need(all(indexed.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(indexed)
    roots,chains,_=index_roots(m,rows)
    owners={};owner=None
    for op,operands in rows:
        if op==54:owner=operands[1]
        elif op==56:owner=None
        elif op==61:
            need(owner is not None and operands[1] not in owners,"load_owner")
            owners[operands[1]]=owner
    lines,start=inspect.getsourcelines(classify)
    loc=[start+i for i,s in enumerate(lines) if 'return reject("unknown_store_pointer_or_type", hops)' in s]
    need(len(loc)==1,"predicate_line")
    captured={}
    raw_results={}
    shadow_results={}
    def wrapped(view,load_id):
        is_raw=view==rows
        events=[]
        def local(frame,event,arg):
            if event=="line" and frame.f_lineno==loc[0]:
                d=frame.f_locals
                dt=d["dt"];dst=d["dst"];val=d["val"]
                v=d["variables"].get(dst)
                vt=d["values"].get(val)
                # Record only in memory; exact IDs never leave observe().
                events.append((d["root"],dst,val,dt,v,vt,d["hops"],d["t"]))
            return local
        def global_trace(frame,event,arg):
            if event=="call" and frame.f_code is classify.__code__:
                return local
            return None
        old=sys.gettrace()
        need(old is None,"trace_hook")
        try:
            sys.settrace(global_trace)
            result=classify(view,load_id)
        finally:
            sys.settrace(old)
        need(result==classify(view,load_id),"instrumentation_identity")
        dest=raw_results if is_raw else shadow_results
        need(load_id not in dest,"duplicate_load")
        dest[load_id]=result
        if is_raw:
            need(not events and result==dict(decision="opaque_call",hops=0,lanes=[]),"raw_scope")
        else:
            need(result==dict(decision="unknown_store_pointer_or_type",hops=0,lanes=[]) and len(events)==1,"shadow_scope")
            captured[load_id]=events[0]
        return result
    g=dict(prior_observe.__globals__)
    need(g["classify"] is classify,"historical_classifier")
    g["classify"]=wrapped
    cloned=FunctionType(prior_observe.__code__,g,prior_observe.__name__,prior_observe.__defaults__,prior_observe.__closure__)
    need(cloned(a)==expected,"exact_prior_replay")
    need(prior_observe.__globals__["classify"] is classify,"original_globals_unchanged")
    need(len(captured)==2 and captured.keys()==raw_results.keys()==shadow_results.keys(),"exact_load_population")
    groups={}
    for load_id,(root,dst,val,dt,variable,vt,hops,load_type) in captured.items():
        need(hops==0 and load_id in owners and root in roots and roots[root]==(None,6,"variable"),"target_root")
        need(m.values.get(root) in m.types and shape(m,load_type)=="float32_vector" and m.types[load_type][1][1]==4,"target_type")
        pointer=m.types.get(indexed.get(dst),(0,()))
        pointer_known=pointer[0]==32 and len(pointer[1])==2
        storage=pointer[1][0] if pointer_known else None
        pointee=pointer[1][1] if pointer_known else None
        full_value_type=indexed.get(val)
        full_type_match=pointer_known and full_value_type==pointee
        restricted_pointee_known=dt is not None
        restricted_storage_allowed=variable is not None and variable[1] in (6,7)
        restricted_value_indexed=vt is not None
        restricted_value_match=restricted_pointee_known and vt==dt
        # Short-circuit predicate is preserved; report individual observations
        # without treating a complete typed index as alias/effect proof.
        need(not(restricted_pointee_known and restricted_storage_allowed and restricted_value_match),"rejected_predicate")
        base=dst;seen=set()
        while base in chains and base not in seen and len(seen)<64:
            seen.add(base);base=chains[base]
        if base in chains:
            relation="unresolved"
        elif base==root:
            relation="same_variable"
        elif base in roots and roots[base][2]=="variable":
            relation="distinct_variable"
        else:
            relation="unresolved_or_formal"
        origin=pointer_origin(m,roots,chains,owners[load_id],dst)
        row=dict(restricted_pointee_known=restricted_pointee_known,
                 restricted_storage_allowed=restricted_storage_allowed,
                 restricted_value_indexed=restricted_value_indexed,
                 restricted_value_matches=restricted_value_match,
                 full_pointer_typed=pointer_known,full_value_typed=full_value_type is not None,
                 full_value_pointee_match=full_type_match,
                 pointer_storage=storage,pointer_origin=origin,root_relation=relation,
                 direct_variable=dst in roots and roots[dst][2]=="variable",
                 access_chain=dst in chains,pointee_shape=shape(m,pointee),
                 stored_value_shape=shape(m,full_value_type))
        key=json.dumps(row,sort_keys=True)
        group=groups.setdefault(key,dict(predicate=row,loads=0,lanes=0))
        group["loads"]+=1;group["lanes"]+=4
    out=[groups[k] for k in sorted(groups)]
    need(sum(g["loads"] for g in out)==2 and sum(g["lanes"] for g in out)==8,"group_population")
    need(read(p,1024*1024)==raw,"original_bytes")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_STORE_PREDICATE_CENSUS",
                prior_run=48402323556,prior_exact=True,trace_identity=True,
                classifier_globals_unchanged=True,validated_original_replayed=True,
                rejected_loads=2,rejected_lanes=8,groups=out,
                previous_shadow_edges=40,opaque_wrapper_lanes=6,
                additional_edges_applied=0,original_edges_admitted=False,
                original_tracer_changed=False,executable_binary_changed=False,
                original_production_gate_changed=False,private_names_or_payload_exported=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,
                final_output_verified=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:
        o=observe(a)
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_STORE_PREDICATE_CENSUS_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_STORE_PREDICATE_CENSUS "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
