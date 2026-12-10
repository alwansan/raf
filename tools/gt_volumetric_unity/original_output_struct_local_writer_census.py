"""Exact local struct return writer census, with no graph admission.

Reconcile the accepted struct-return census, then classify all explicit
stores and nested calls in the single-block return owner. Resolve only
typed constant struct/vector paths and stop at unknown overlapping writes
or call barriers. Anonymous aggregates only; no original IDs or values.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import FunctionType

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import shape, index_roots
from tools.gt_volumetric_unity.original_private_caller_interval_census import positions
from tools.gt_volumetric_unity.original_private_output_store_frontier_census import definitions
from tools.gt_volumetric_unity.original_output_struct_return_census import (
    observe as previous_observe, census as previous_census, authored_source)
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def scan(rows,complete,defs,endpoints):
    m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"local_type_index")
    m.values.update(complete)
    variables,loads,stores,calls,entries,first=positions(rows)
    roots,chains,callers=index_roots(m,rows)
    known={};ints={}
    for op,a in rows:
        if op in (59,65,66,83) and len(a)>=2:
            need(a[1] not in known and complete.get(a[1])==a[0],"local_definition_index")
            known[a[1]]=(op,a)
        if op==43 and len(a)==3 and m.types.get(a[0]) in ((21,(32,0)),(21,(32,1))) and a[2]<2**31:
            ints[a[1]]=a[2]

    def pointee(p):
        t=m.types.get(complete.get(p),(0,()))
        return t[1] if t[0]==32 and len(t[1])==2 else None

    def descend(t,path):
        for i in path:
            k,a=m.types.get(t,(0,()))
            if k==30 and 0<=i<len(a):t=a[i]
            elif k==23 and len(a)==2 and 0<=i<a[1]:t=a[0]
            else:return None
        return t

    def resolve(p,seen=()):
        if p in seen or len(seen)>=32:return None
        pt=pointee(p)
        if pt is None:return None
        if p in roots:
            return (p,(),pt[1]) if roots[p][1]==pt[0] else None
        op,a=known.get(p,(0,()))
        if op==83 and len(a)==3:
            base=resolve(a[2],seen+(p,))
            if base and pointee(a[2])==pt:return base
        elif op in (65,66) and len(a)>=4:
            base=resolve(a[2],seen+(p,))
            idx=tuple(ints.get(x) for x in a[3:])
            if base and all(x is not None for x in idx) and pointee(a[2])[0]==pt[0] and descend(base[2],idx)==pt[1]:
                return base[0],base[1]+idx,pt[1]
        return None

    def relation(p,root,target):
        v=resolve(p)
        if v is None:return "unresolved",None
        r,path,t=v
        if r!=root:
            # A local variable in the same activation is distinct. A
            # pointer formal is not assumed independent from another formal.
            return ("distinct_variable" if roots.get(r,(None,None,None))[2]=="variable" else "distinct_formal"),v
        n=min(len(path),len(target))
        if path[:n]!=target[:n]:return "disjoint_member",v
        return ("whole_root" if not path else "member" if len(path)==1 else "component"),v

    output=Counter();owners=set();return_roots=set();writer_counts=Counter();call_counts=Counter()
    unique_store_events=set();unique_call_events=set()
    for (lid,lane),(outer_root,path,store) in sorted(endpoints.items()):
        need(len(path)==1 and len(store)==2 and lid in loads,"local_outer_endpoint")
        lt=loads[lid][3][0];member=path[0];value=store[1]
        need(value in callers,"local_outer_call")
        call=callers[value][1];callee=call[2];st=call[0]
        sig=m.signature(callee);need(sig is not None,"local_signature")
        ret,params,body=sig
        need(ret==st and len(body)>0 and len(body)<=20000 and sum(op==248 for op,a in body)==1 and body[-1][0]==254,"local_single_return")
        need(sum(op==254 for op,a in body)==1 and len(body[-1][1])==1,"local_return_count")
        rv=body[-1][1][0]
        need(rv in loads and defs.get(rv)=="OpLoad" and complete.get(rv)==st,"local_return_load")
        fn,block,at,la=loads[rv]
        need(fn==callee and len(la)==3 and la[0]==st,"local_return_load_owner")
        local=resolve(la[2]);need(local is not None and local[1]==() and local[2]==st,"local_return_root")
        root=local[0]
        need(root in variables and variables[root][0]==callee and variables[root][1][2]==7 and len(variables[root][1])==3,"local_uninitialized_root")
        need(m.types.get(st,(0,()))[0]==30 and descend(st,(member,))==lt and 0<=lane<(m.width(lt) or 0),"local_member_type")
        target=(member,lane)
        start=next(i for i in range(at-1,-1,-1) if rows[i][0]==248)
        need(rows[start][1][0]==block,"local_block")
        owners.add(callee);return_roots.add(root)
        # All stores and nested calls before the reload; keep a private
        # event identity set so each event is counted once across lanes.
        for pos in range(start+1,at):
            op,a=rows[pos]
            if op==62:
                rel,v=relation(a[0],root,target)
                # Census relation to the whole root, rather than each lane.
                rootrel,_=relation(a[0],root,())
                event=(callee,pos)
                if event not in unique_store_events:
                    unique_store_events.add(event)
                    writer_counts[rootrel]+=1
            elif op==57:
                event=(callee,pos)
                if event in unique_call_events:continue
                unique_call_events.add(event)
                need(len(a)>=3 and a[1] in callers,"local_nested_call")
                p_args=[x for x in a[3:] if pointee(x) is not None]
                relations=[relation(x,root,())[0] for x in p_args]
                call_counts["calls"]+=1
                call_counts["pointer_arguments"]+=len(p_args)
                for r in relations:call_counts["argument_"+r]+=1

        # This is a boundary census, not a proof of all side effects.
        # Walk back to the first possibly overlapping store or call. Only
        # operations known not to write memory are skipped; other ops stop.
        decision="entry_without_writer";definition="not_resolved";writer_shape="not_resolved"
        typed=False;exact=False;skipped=0;call_relation="not_call"
        for pos in range(at-1,start,-1):
            op,a=rows[pos]
            if op==62:
                need(len(a)>=2,"local_store_operands")
                rel,v=relation(a[0],root,target)
                if rel in ("distinct_variable","disjoint_member"):
                    if len(a)==2 and v is not None and complete.get(a[1])==v[2]:
                        skipped+=1;continue
                    decision="unresolved_distinct_store";break
                if rel in ("unresolved","distinct_formal"):
                    decision="unresolved_store_pointer";break
                decision=rel+"_store"
                definition=defs.get(a[1],"unknown")
                writer_shape=shape(m,complete.get(a[1]))
                typed=len(a)==2 and v is not None and complete.get(a[1])==v[2]
                exact=typed and ((rel=="member" and v[1]==(member,) and v[2]==lt) or
                                  (rel=="component" and v[1]==target and m.width(v[2])==1))
                break
            if op==57:
                decision="nested_call_barrier"
                p_args=[x for x in a[3:] if pointee(x) is not None]
                rels={relation(x,root,())[0] for x in p_args}
                call_relation="root_argument" if rels&{"whole_root","member","component"} else "unresolved_argument" if "unresolved" in rels else "no_explicit_root_argument"
                break
            if op in (8,59,61,65,66,77,79,80,81,82,83,127,129,131,133,136,142,143,144,145,146,148,169,245,317):
                skipped+=1;continue
            decision="opaque_instruction_"+str(op);break
        o=dict(load_width=m.width(lt),first_boundary=decision,writer_definition=definition,
               writer_shape=writer_shape,writer_type_exact=typed,exact_direct_member_or_component_candidate=exact,
               call_relation=call_relation,skipped_instructions=skipped)
        output[json.dumps(o,sort_keys=True)]+=1
    need(len(endpoints)==6 and sum(output.values())==6 and len(owners)==len(return_roots)==1,"local_partition")
    return dict(terminal_lanes=6,distinct_return_owners=len(owners),distinct_local_return_roots=len(return_roots),
        explicit_store_events=len(unique_store_events),store_root_relations=dict(sorted(writer_counts.items())),
        nested_call_events=len(unique_call_events),nested_call_argument_relations=dict(sorted((k,v) for k,v in call_counts.items() if v)),
        groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(output.items())],
        exact_direct_member_or_component_candidate_lanes=sum(n for k,n in output.items() if json.loads(k)["exact_direct_member_or_component_candidate"]))


def authored(mode):
    base=authored_source("reload")
    old="%202 = OpCompositeConstruct %41 %11 %47\nOpStore %203 %202\n%204 = OpLoad %41 %203"
    body="%210 = OpAccessChain %43 %203 %14\n%211 = OpAccessChain %44 %203 %46\nOpStore %210 %11\nOpStore %211 %47\n%204 = OpLoad %41 %203"
    if mode=="whole":return base
    if mode=="call_after":body=body.replace("%204 = OpLoad","%212 = OpFunctionCall %1 %220\n%204 = OpLoad")
    if mode=="call_before":body=body.replace("OpStore %210","%212 = OpFunctionCall %1 %220\nOpStore %210")
    if mode=="missing_member":body=body.replace("OpStore %211 %47\n","")
    need(base.count(old)==1,"authored_fixture_anchor")
    source=base.replace(old,body)
    if mode in ("call_after","call_before"):source+=function(220,"")
    return source


def calibrate(output):
    global phase
    phase="authored_local_writers"
    cases={}
    expected={"members":(6,2,0),"whole":(0,1,0),"call_after":(0,2,1),"call_before":(6,2,1),"missing_member":(4,1,0)}
    with tempfile.TemporaryDirectory(prefix="gt-struct-local-writer-") as d:
        tmp=Path(d)
        for mode,(lanes,stores,calls) in expected.items():
            asm=tmp/(mode+".spvasm");bin=tmp/(mode+".spv")
            asm.write_text(authored(mode),encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(bin)],check=True)
            rows=instructions(bin.read_bytes());complete=validated_index(bin,rows);defs=definitions(bin,complete)
            endpoints={(lid,lane):(310,(member,),(310,110)) for lid,member,width in ((300,0,4),(301,1,2)) for lane in range(width)}
            r=scan(rows,complete,defs,endpoints)
            need((r["exact_direct_member_or_component_candidate_lanes"],r["explicit_store_events"],r["nested_call_events"])==(lanes,stores,calls),"authored_partition")
            cases[mode]=r
    o=dict(status="AUTHORED_OUTPUT_STRUCT_LOCAL_WRITER_CENSUS_PASS",validated_vulkan11=len(cases),cases=cases,
           original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_STRUCT_LOCAL_WRITER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    actual=json.loads(read(a.struct_actual,256*1024));cal=json.loads(read(a.local_writer_calibration,256*1024))
    need(actual["run"]==48467551407 and actual["conclusion"]=="success" and actual["independent_aggregate_pass"] and actual["authored_calibration_independent_pass"] and actual["private_cleanup_pass"],"struct_actual")
    expected=actual["observed"]
    need((expected["terminal_lanes"],expected["distinct_struct_calls"],expected["distinct_callees"],expected["distinct_static_return_sites"],expected["diagnostic_overlay_edges"])==(6,1,1,1,48),"struct_actual_population")
    need(all(g["observation"]["callee_blocks"]==g["observation"]["callee_nested_call_sites"]==g["observation"]["return_sites"]==1 and g["observation"]["callee_load_sites"]==5 and g["observation"]["callee_store_sites"]==4 and g["observation"]["return_groups"][0]["observation"]["classification"]=="whole_struct_reload" for g in expected["groups"]),"struct_actual_scope")
    need(cal["status"]=="AUTHORED_OUTPUT_STRUCT_LOCAL_WRITER_CENSUS_PASS" and cal["validated_vulkan11"]==5 and not cal["original_read"] and not cal["original_edges_admitted"],"local_writer_calibration")
    phase="exact_struct_replay"
    captured=[]
    def wrapped(rows,complete,defs,endpoints):
        old=previous_census(rows,complete,defs,endpoints)
        need(not captured,"local_capture")
        captured.append((rows,complete,defs,endpoints))
        return old
    g=dict(previous_observe.__globals__)
    need(g["census"] is previous_census,"local_global_identity")
    g["census"]=wrapped
    f=FunctionType(previous_observe.__code__,g,previous_observe.__name__,previous_observe.__defaults__,previous_observe.__closure__)
    need(f(a)==expected and len(captured)==1 and previous_observe.__globals__["census"] is previous_census,"local_exact_replay")
    phase="local_writer_census"
    rows,complete,defs,endpoints=captured[0]
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(instructions(raw)==rows and typed_disassembly(p,rows)==complete and definitions(p,complete)==defs,"local_binary_identity")
    o=scan(rows,complete,defs,endpoints)
    need(read(p,1024*1024)==raw,"local_binary_identity")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_STRUCT_LOCAL_WRITER_CENSUS",prior_run=48467551407,
        exact_struct_replay=True,exact_local_return_root=True,original_binary_unchanged=True,
        **o,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_boundary_census_only=True,original_edges_admitted=False,aggregate_edges_added=False,call_return_edges_added=False,
        original_tracer_changed=False,executable_binary_changed=False,original_production_gate_changed=False,
        private_names_or_payload_exported=False,negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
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
              "interval-actual","declaration-calibration","declaration-actual","overlay-calibration","overlay-failure",
              "parity-failure","overlay-actual","output-calibration","frontier-actual","struct-calibration",
              "struct-actual","local-writer-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("local_type_index local_definition_index local_outer_endpoint local_outer_call local_signature local_single_return local_return_count local_return_load local_return_load_owner local_return_root local_uninitialized_root local_member_type local_block local_nested_call local_store_operands local_partition authored_fixture_anchor authored_partition struct_actual struct_actual_population struct_actual_scope local_writer_calibration local_capture local_global_identity local_exact_replay local_binary_identity".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"local_writer_calibration")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_STRUCT_LOCAL_WRITER_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_STRUCT_LOCAL_WRITER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
