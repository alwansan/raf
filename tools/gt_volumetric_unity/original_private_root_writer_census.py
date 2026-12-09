"""Private diagnostic of exact unresolved Private roots and explicit writers.

Replay the accepted two-load frontier verbatim. Independently reconcile
binary direct variable/load/store/call instructions with validated SPIR-V
disassembly. Count static root/chain stores and call relationships only;
no cross-call reaching definition, non-use, or runtime claim is made.
"""
import argparse
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from types import FunctionType

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.authored_private_vector_boundary import classify_vector
from tools.gt_volumetric_unity.original_private_vector_boundary_census import observe as previous_observe
from tools.gt_volumetric_unity.original_private_typed_distinct_store_census import traced
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots


def reachable(graph, starts):
    seen=set();todo=list(starts)
    while todo:
        f=todo.pop()
        if f in seen:continue
        need(len(seen)<4096,"graph_bound")
        seen.add(f)
        todo.extend(graph.get(f,())-seen if f in graph else ())
    return seen


def scan(path,rows,loads):
    complete=typed_disassembly(path,rows)
    m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(complete)
    roots,chains,_=index_roots(m,rows)
    fn=block=None
    calls=[];stores=[];variables={};load_rows={};entries=set()
    pointer_defs={};params={};other_memory=[];ext=[]
    for pos,(op,a) in enumerate(rows):
        if op==15:
            need(len(a)>=3,"entry")
            entries.add(a[1])
        elif op==54:
            need(fn is None,"function")
            fn=a[1];block=None
        elif op==56:
            fn=block=None
        elif op==248:
            block=a[0]
        elif op==59:
            need(len(a) in (3,4) and a[1] not in variables,"variable")
            variables[a[1]]=(a,fn)
        elif op==55:
            need(fn is not None,"formal")
            params[a[1]]=fn
        elif op==61:
            need(fn is not None and block is not None and a[1] not in load_rows,"load")
            load_rows[a[1]]=(fn,block,pos,a)
        elif op==62:
            need(fn is not None and block is not None and len(a)>=2,"store")
            stores.append((fn,block,pos,a))
        elif op==57:
            need(fn is not None and block is not None and len(a)>=3,"call")
            calls.append((fn,block,pos,a))
        elif op in (63,64,228,229,230,231,232,233,234,235,236,237,238,239,240,241,242,318,319):
            need(fn is not None and block is not None,"other_memory")
            # Explicit destination of CopyMemory, atomic stores/RMW, flags.
            index=0 if op in (63,64,228,319) else 2
            need(len(a)>index,"other_memory_operands")
            other_memory.append((op,a[index]))
        elif op==12:
            ext.append(a)
        if op in (65,66,67,70,83,169,245) and len(a)>=3 and m.types.get(complete.get(a[1]),(0,()))[0]==32:
            if op in (65,66,67,70,83):
                src=(a[2],)
            elif op==169:
                need(len(a)==5,"pointer_select")
                src=a[3:5]
            else:
                need(len(a)>=4 and len(a)%2==0,"pointer_phi")
                src=a[2::2]
            need(a[1] not in pointer_defs,"pointer_definition")
            pointer_defs[a[1]]=tuple(src)
    need(entries and entries<=m.functions.keys() and all(x[3][2] in m.functions for x in calls),"function_graph")
    # Disassembly supplies an independent exact identity comparison of
    # direct core instructions; private IDs never leave this function.
    proc=subprocess.run(["spirv-dis","--raw-id",str(path)],capture_output=True,timeout=30)
    need(proc.returncode==0 and 0<len(proc.stdout)<=8*1024*1024,"disassembly")
    dis_fn=None;dis_block=None
    ds=[];dc=[];dl=[];dv=[]
    for line in proc.stdout.decode("utf-8").splitlines():
        line=line.strip()
        match=re.fullmatch(r"%(\d+)\s*=\s*OpFunction\s+%(\d+)\s+\S+\s+%(\d+)",line)
        if match:
            dis_fn=int(match[1]);dis_block=None;continue
        match=re.fullmatch(r"%(\d+)\s*=\s*OpLabel",line)
        if match:
            dis_block=int(match[1]);continue
        if line=="OpFunctionEnd":
            dis_fn=dis_block=None;continue
        match=re.match(r"^OpStore\s+%(\d+)\s+%(\d+)(?:\s|$)",line)
        if match:ds.append((dis_fn,dis_block,int(match[1]),int(match[2])));continue
        match=re.match(r"^%(\d+)\s*=\s*OpFunctionCall\s+%(\d+)\s+%(\d+)(.*)$",line)
        if match:
            dc.append((dis_fn,dis_block,int(match[1]),int(match[3]),tuple(int(i) for i in re.findall(r"%(\d+)",match[4]))));continue
        match=re.match(r"^%(\d+)\s*=\s*OpLoad\s+%(\d+)\s+%(\d+)(?:\s|$)",line)
        if match:dl.append((dis_fn,dis_block,int(match[1]),int(match[2]),int(match[3])));continue
        match=re.match(r"^%(\d+)\s*=\s*OpVariable\s+%(\d+)\s+\w+(?:\s+%(\d+))?$",line)
        if match:dv.append((dis_fn,int(match[1]),int(match[2]),int(match[3]) if match[3] else None))
    need(Counter(ds)==Counter((f,b,a[0],a[1]) for f,b,_,a in stores),"store_disassembly_identity")
    need(Counter(dc)==Counter((f,b,a[1],a[2],tuple(a[3:])) for f,b,_,a in calls),"call_disassembly_identity")
    need(Counter(dl)==Counter((f,b,i,a[0],a[2]) for i,(f,b,_,a) in load_rows.items()),"load_disassembly_identity")
    need(Counter(dv)==Counter((f,i,a[0],a[3] if len(a)==4 else None) for i,(a,f) in variables.items()),"variable_disassembly_identity")
    graph=defaultdict(set);reverse=defaultdict(set)
    for f,_,_,a in calls:
        graph[f].add(a[2]);reverse[a[2]].add(f)
    all_reached=reachable(graph,entries)
    def storage(ptr):
        op,a=m.types.get(complete.get(ptr),(0,()))
        return a[0] if op==32 and len(a)==2 else None
    # Overapproximate known explicit origins of pointer copies/chains/merges.
    # Unknown/formal pointers remain unknown, not interpreted as non-aliases.
    origin_cache={}
    def origin(ptr,seen=frozenset()):
        if ptr in origin_cache:return origin_cache[ptr]
        if ptr in seen or len(seen)>=64:return (frozenset(),True)
        if ptr in variables:return (frozenset({ptr}),False)
        if ptr not in pointer_defs:return (frozenset(),True)
        parts=[origin(i,seen|{ptr}) for i in pointer_defs[ptr]]
        result=(frozenset().union(*(x[0] for x in parts)),any(x[1] for x in parts))
        if not result[1]:origin_cache[ptr]=result
        return result
    def belongs(root,ptr):
        known,unknown=origin(ptr)
        if ptr==root:return "direct"
        if root in known:
            return "derived_exact" if known=={root} and not unknown else "derived_mixed"
        return None
    unresolved_private=sum(storage(a[0])==6 and origin(a[0])[1] for _,_,_,a in stores)
    groups=[];target_roots=set();load_owners=set()
    for lid in sorted(loads):
        need(lid in load_rows,"load_identity")
        owner,load_block,load_pos,a=load_rows[lid]
        t,_,root=a[:3]
        need(len(a)==3 and m.width(t)==4 and root in variables and roots.get(root)==(None,6,"variable") and storage(root)==6,"target")
        target_roots.add(root);load_owners.add(owner)
        var,_=variables[root]
        pt=m.types[complete[root]]
        need(pt==(32,(6,t)),"target_pointer")
        ancestors=reachable(reverse,{owner})-{owner}
        descendants=reachable(graph,{owner})-{owner}
        incoming=[x for x in calls if x[3][2]==owner]
        matched=[];store_groups=Counter();store_functions=set()
        for f,b,pos,sa in stores:
            rel=belongs(root,sa[0])
            if rel is None:continue
            matched.append((f,b,pos,sa,rel));store_functions.add(f)
            if f==owner:
                where="same_block_before" if b==load_block and pos<load_pos else "same_block_after" if b==load_block else "same_function_other_block"
            elif f in ancestors:where="caller_ancestor"
            elif f in descendants:where="callee_descendant"
            elif f in all_reached:where="other_entry_reachable"
            else:where="not_entry_reachable"
            pointer=m.types.get(complete.get(sa[0]),(0,()))
            typed=pointer[0]==32 and len(pointer[1])==2 and complete.get(sa[1])==pointer[1][1]
            whole=rel=="direct" and len(sa)==2 and typed and complete.get(sa[1])==t
            store_groups[(rel,where,whole)]+=1
        same_block_prior_call_pairs=sum(1 for cf,cb,cp,_ in incoming for sf,sb,sp,sa,rel in matched
                                        if (cf,cb)==(sf,sb) and sp<cp and rel=="direct" and len(sa)==2 and complete.get(sa[1])==t)
        explicit_other=Counter(str(op) for op,ptr in other_memory if belongs(root,ptr))
        ext_pointer_mentions=sum(1 for ea in ext for ptr in ea[4:] if storage(ptr)==6 and belongs(root,ptr))
        passed=sum(1 for _,_,_,ca in calls for ptr in ca[3:] if storage(ptr)==6 and belongs(root,ptr))
        r=dict(lanes=4,root_has_initializer=len(var)==4,
               initializer_type_matches=len(var)==4 and complete.get(var[3])==t,
               load_owner_is_entry=owner in entries,load_owner_entry_reachable=owner in all_reached,
               load_owner_call_sites=len(incoming),distinct_direct_callers=len({x[0] for x in incoming}),
               strict_ancestor_functions=len(ancestors),strict_descendant_functions=len(descendants),
               direct_or_derived_store_count=len(matched),distinct_store_functions=len(store_functions),
               store_groups=[dict(pointer_relation=k[0],function_relation=k[1],whole_typed_store=k[2],stores=n)
                             for k,n in sorted(store_groups.items())],
               same_block_prior_direct_caller_store_pairs=same_block_prior_call_pairs,
               root_or_derived_pointer_call_arguments=passed,other_explicit_memory_destination_opcodes=dict(sorted(explicit_other.items())),
               extended_pointer_operand_mentions=ext_pointer_mentions,
               derived_pointer_defs=sum(1 for i in pointer_defs if belongs(root,i)))
        groups.append(r)
    # Group identical observations. Counts are per load and may describe the
    # same root; distinct_roots explicitly prevents accidental double-counting.
    grouped={}
    for r in groups:
        key=json.dumps(r,sort_keys=True)
        if key not in grouped:grouped[key]=dict(loads=0,observation=r)
        grouped[key]["loads"]+=1
    return dict(distinct_private_roots=len(target_roots),distinct_load_owners=len(load_owners),
                explicit_private_stores_with_unresolved_origin=unresolved_private,
                core_instruction_disassembly_identity=True,
                groups=[grouped[k] for k in sorted(grouped)])


def observe(a):
    receipt=json.loads(read(a.vector_actual,256*1024))
    need(receipt["run"]==48412026489 and receipt["conclusion"]=="success" and
         receipt["independent_aggregate_pass"] and receipt["authored_calibration_independent_pass"] and receipt["private_cleanup_pass"],"receipt")
    expected=receipt["observed"]
    need(expected["distinct_loads"]==2 and expected["terminal_lanes"]==8 and
         expected["first_shuffle_certified_lanes"]==8 and all(g["decision"]=="entry_without_store" and g["hops"]==0 for g in expected["groups"]),"frontier_exact")
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024);rows=instructions(raw)
    captured={"raw":set(),"shadow":set()}
    def wrapper(fn,args,hook):
        result=traced(fn,args,hook)
        if fn is classify_vector:
            view,lid,_=args
            kind="raw" if view==rows else "shadow"
            need(lid not in captured[kind],"duplicate_load")
            need(result==dict(decision="opaque_call" if kind=="raw" else "entry_without_store",hops=0,lanes=[]),"exact_frontier")
            captured[kind].add(lid)
        return result
    g=dict(previous_observe.__globals__)
    need(g["traced"] is traced and g["classify_vector"] is classify_vector,"historical_globals")
    g["traced"]=wrapper
    clone=FunctionType(previous_observe.__code__,g,previous_observe.__name__,
                       previous_observe.__defaults__,previous_observe.__closure__)
    need(clone(a)==expected,"exact_prior_replay")
    need(previous_observe.__globals__["traced"] is traced and captured["raw"]==captured["shadow"] and len(captured["raw"])==2,"exact_loads")
    census=scan(p,rows,captured["raw"])
    need(read(p,1024*1024)==raw,"original_bytes")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS",
        prior_run=48412026489,prior_exact=True,validated_original_replayed=True,
        classifier_globals_unchanged=True,distinct_loads=2,terminal_lanes=8,
        **census,previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_census_only=True,complete_alias_analysis=False,call_order_or_reaching_definition_proven=False,
        original_edges_admitted=False,original_tracer_changed=False,executable_binary_changed=False,
        original_production_gate_changed=False,private_names_or_payload_exported=False,
        negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
        production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration",
              "vector-actual","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS_FAILED "+type(exc).__name__)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
