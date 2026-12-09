"""Private reference-only structural census at the seven exact call barriers.

Only aggregate classifications are exported. The previous two classifiers
and opaque memory tracer are unmodified, and no new edge is admitted.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.authored_direct_call_boundary import Module, instructions
from tools.gt_volumetric_unity.authored_function_pointer_effect import classify as whole
from tools.gt_volumetric_unity.authored_function_pointer_branch_effect import classify as diamond
from tools.gt_volumetric_unity.original_direct_call_census import (
    observe as previous_observe, typed_disassembly, capture_unchanged_trace)
from tools.gt_volumetric_unity.compiled_reflection import reflect, members
from tools.gt_volumetric_unity.audit import need, read


def shape(m,t):
    op,a=m.types.get(t,(0,()))
    if op==19:return "void"
    if op==20:return "bool"
    if op==21:return "integer_scalar"
    if op==22:return "float32_scalar" if a==(32,) else "other_float"
    if op==23:
        if len(a)==2 and m.width(t) is not None:return "float32_vector"
        return "other_vector"
    if op==24:return "matrix"
    if op==28:return "array"
    if op==29:return "runtime_array"
    if op==30:return "struct"
    if op==32:return "pointer"
    return "unknown_or_other"


def index_roots(m,rows):
    owner=None;roots={};chains={};callers={}
    for op,a in rows:
        if op==54:owner=a[1]
        elif op==56:owner=None
        elif op==59:
            need(len(a)>=3 and a[1] not in roots,"variable_definition")
            roots[a[1]]=(owner,a[2],"variable")
        elif op==55:
            if m.types.get(a[0],(0,()))[0]==32:
                roots[a[1]]=(owner,m.types[a[0]][1][0],"formal")
        elif op in (65,66,67,70):
            need(len(a)>=3,"access_chain")
            chains[a[1]]=a[2]
        elif op==57:
            need(owner is not None and a[1] not in callers,"call_owner")
            callers[a[1]]=(owner,a)
    return roots,chains,callers


def pointer_origin(m,roots,chains,owner,p):
    t=m.types.get(m.values.get(p),(0,()))
    if t[0]!=32 or len(t[1])!=2:return "unknown_pointer_type"
    sc=t[1][0];base=p;seen=set()
    while base in chains:
        if base in seen or len(seen)>=64:return "unresolved_chain"
        seen.add(base);base=chains[base]
    if base not in roots:return "unresolved_pointer"
    defined,storage,kind=roots[base]
    if storage!=sc:return "storage_mismatch"
    if defined is None:root="global"
    elif defined!=owner:root="foreign"
    elif kind=="formal":root="caller_formal"
    elif storage==7:root="caller_local"
    else:root="other_local"
    return root+("_chain" if seen else "_whole")


def cfg(body):
    blocks={};label=None
    for op,a in body:
        if op==248:
            need(len(a)==1 and a[0] not in blocks,"label")
            label=a[0];blocks[label]=[]
        else:
            need(label is not None,"body_label")
            blocks[label].append((op,a))
    need(bool(blocks) and all(blocks.values()),"block_population")
    terms=Counter();edges={};unsupported=False
    for k,rows in blocks.items():
        op,a=rows[-1];terms[str(op)]+=1
        if op==249 and len(a)==1:targets=list(a)
        elif op==250 and len(a) in (3,5):targets=list(a[1:3])
        elif op in (252,253,254,255):targets=[]
        else:targets=[];unsupported=True
        need(all(t in blocks for t in targets),"branch_target")
        edges[k]=targets
    merge=Counter(str(op) for op,a in body if op in (246,247))
    # Kahn traversal of the graph. Switch is not decoded, so no DAG claim then.
    indegree=Counter(t for es in edges.values() for t in es)
    pending=[k for k in blocks if not indegree[k]];seen=0
    while pending:
        k=pending.pop();seen+=1
        for t in edges[k]:
            indegree[t]-=1
            if indegree[t]==0:pending.append(t)
    if unsupported:kind="unsupported_terminator"
    elif seen!=len(blocks) or merge.get("246",0):kind="cycle_or_loop"
    elif len(blocks)==1:kind="single_block"
    elif terms.get("250",0):kind="acyclic_conditional"
    else:kind="acyclic_unconditional"
    return kind,len(blocks),dict(terms),dict(merge)


def structural_row(m,roots,chains,owner,call):
    sig=m.signature(call[2]);need(sig is not None,"signature")
    ret,params,body=sig
    need(ret==call[0] and len(params)==len(call[3:]) and all(m.values.get(x)==t for x,(t,_) in zip(call[3:],params,strict=True)),"call_signature")
    kind,n,terms,merges=cfg(body)
    ptrs=Counter();origins=Counter();params_shape=Counter();memory=Counter()
    for actual,(t,_) in zip(call[3:],params,strict=True):
        op,a=m.types.get(t,(0,()))
        if op==32 and len(a)==2:
            ptrs[str(a[0])+":"+shape(m,a[1])]+=1
            origins[pointer_origin(m,roots,chains,owner,actual)]+=1
        else:params_shape[shape(m,t)]+=1
    opcounts=Counter(op for op,_ in body)
    for op,a in body:
        if op not in (61,62):continue
        p=a[2] if op==61 else a[0]
        pt=m.types.get(m.values.get(p),(0,()))
        sc=str(pt[1][0]) if pt[0]==32 and len(pt[1])==2 else "unknown"
        k=("read" if op==61 else "write")+":"+sc+":"+pointer_origin(m,roots,chains,call[2],p)
        memory[k]+=1
    a=whole(m,owner,call);b=diamond(m,owner,call)
    # Never export effects: they contain original IDs. Classify only.
    accepted=[a["classification"]=="ordered_whole_function_root",b["classification"]=="equal_diamond_effect"]
    need(sum(accepted)<=1,"overlapping_calibration")
    return dict(cfg=kind,blocks=n,terminators=terms,merges=merges,
                return_shape=shape(m,ret),pointer_parameter_shapes=dict(ptrs),
                actual_pointer_origins=dict(origins),nonpointer_parameter_shapes=dict(params_shape),
                direct_memory_operations=dict(memory),
                nested_calls=opcounts[57],phi=opcounts[245],
                access_chains=sum(opcounts[x] for x in (65,66,67,70)),
                whole_classifier=a["classification"],diamond_classifier=b["classification"],
                bounded_effect_class_admitted=any(accepted))


def observe(a):
    previous=json.loads(read(a.census_prior,256*1024))
    need(previous["run"]==48368735485 and previous["conclusion"]=="success" and previous["private_cleanup_pass"],"census_prior")
    for p,run,admit in ((a.whole_prior,48370867834,7),(a.branch_prior,48373098740,5)):
        r=json.loads(read(p,256*1024))
        need(r["run"]==run and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["observed"]["admitted"]==admit,"effect_prior")
    historical=previous_observe(a)
    need(historical==previous["observed"],"prior_census_exact")
    p=a.private/"1/named.spv";raw=read(p,1024*1024);ref=reflect(p,0)
    rows=instructions(raw);m=Module(rows)
    indexed=typed_disassembly(p,rows)
    need(all(indexed.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(indexed)
    roots,chains,callers=index_roots(m,rows)
    expected,_=members(ref,True)
    targets=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(expected.items())]
    _,events=capture_unchanged_trace(raw,ref,targets)
    need(len(events)==50 and len({i for i,_,_,_ in events})==7,"barrier_count")
    counts=Counter(i for i,_,_,_ in events)
    storage={}
    for i,sc,_,_ in events:storage.setdefault(i,Counter())[str(sc)]+=1
    grouped={}
    for i,n in counts.items():
        need(i in callers,"site_owner")
        owner,call=callers[i]
        row=structural_row(m,roots,chains,owner,call)
        key=json.dumps(row,sort_keys=True)
        g=grouped.setdefault(key,dict(structure=row,sites=0,barrier_events=0,barrier_events_by_storage={}))
        g["sites"]+=1;g["barrier_events"]+=n
        g["barrier_events_by_storage"]=dict(Counter(g["barrier_events_by_storage"])+storage[i])
    groups=[grouped[k] for k in sorted(grouped)]
    need(sum(g["sites"] for g in groups)==7 and sum(g["barrier_events"] for g in groups)==50,"group_totals")
    admitted=sum(g["barrier_events"] for g in groups if g["structure"]["bounded_effect_class_admitted"])
    by_whole=Counter();by_diamond=Counter();by_cfg=Counter()
    for g in groups:
        s=g["structure"];n=g["barrier_events"]
        by_whole[s["whole_classifier"]]+=n;by_diamond[s["diamond_classifier"]]+=n;by_cfg[s["cfg"]]+=n
    return dict(status="OBSERVED_REFERENCE_POINTER_CALL_STRUCTURE",selected_ordinal=12,
                prior_census_run=48368735485,whole_calibration_run=48370867834,
                diamond_calibration_run=48373098740,prior_census_exact=True,validated_reference_modules=2,
                barrier_sites=7,barrier_events=50,groups=groups,
                barrier_events_by_whole_classifier=dict(by_whole),
                barrier_events_by_diamond_classifier=dict(by_diamond),
                barrier_events_by_cfg=dict(by_cfg),
                bounded_effect_class_admitted_barrier_events=admitted,
                bounded_effect_class_unadmitted_barrier_events=50-admitted,
                barrier_relaxation_applied=False,original_tracer_changed=False,
                original_dataflow_verified=False,negative_nonuse_proven=False,
                original_numeric_visual_verified=False,private_names_or_payload_exported=False,
                production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except Exception as exc:
        print("GT_REFERENCE_POINTER_CALL_STRUCTURE_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_REFERENCE_POINTER_CALL_STRUCTURE "+json.dumps(o,sort_keys=True))

if __name__=="__main__":
    main()
