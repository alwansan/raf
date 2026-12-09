"""Exact terminal output store predicate census after 48-edge overlay.

Capture only private in-process identities from the accepted parity replay.
Independently locate the precise blocking same-block stores at the
historical helper's rejection line. Publish only aggregate shapes and
predicates; no new memory or call-return edge is admitted.
"""
import argparse
import inspect
import json
import re
import sys
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from types import FunctionType

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges, value_width
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import shape
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side, component_trace
from tools.gt_volumetric_unity.original_private_writer_edge_overlay_parity import observe as prior_observe, copy_function, lane_component_trace
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def definitions(path,complete):
    p=subprocess.run(["spirv-dis","--raw-id",str(path)],capture_output=True,timeout=30)
    need(p.returncode==0 and 0<len(p.stdout)<=8*1024*1024,"definition_disassembly")
    found={}
    for line in p.stdout.decode("utf-8").splitlines():
        r=re.match(r"^\s*%(\d+)\s*=\s*(Op\w+)\s+%(\d+)(?:\s|$)",line)
        if r and int(r[1]) in complete:
            i,t=int(r[1]),int(r[3])
            need(i not in found and complete[i]==t,"definition_identity")
            found[i]=r[2]
    need(set(found)==set(complete),"definition_population")
    return found


def predicates(types,ops,variables,ptr,complete,defs,m,load,lane,target,store,stored_type,store_lanes):
    root,path=ptr(ops[load][2][0])
    dest,val=store[:2]
    y=ptr(dest)
    need(y is not None and y[0]==root and store_lanes is None,"frontier_overlap")
    dt=m.types.get(complete.get(dest),(0,()))
    full_value=complete.get(val)
    full_pointee=dt[1][1] if dt[0]==32 and len(dt[1])==2 else None
    load_type=ops[load][1]
    return dict(load_shape=shape(m,load_type),root_shape=shape(m,m.types[variables[root][0]][1][1]),
                load_path_depth=len(path),store_path_depth=len(y[1]),
                store_path_relation="equal" if y[1]==path else "ancestor" if path[:len(y[1])]==y[1] else "descendant" if y[1][:len(path)]==path else "lane_overlap",
                store_value_indexed=val in ops,restricted_store_type_known=stored_type is not None,
                full_value_type_known=full_value is not None,full_pointer_type_known=full_pointee is not None,
                full_value_pointee_match=full_value is not None and full_value==full_pointee,
                full_value_shape=shape(m,full_value),full_pointee_shape=shape(m,full_pointee),
                full_value_definition=defs.get(val,"unknown"),
                full_value_scalar_vector_width=value_width(types,full_value) or 0,
                store_operand_count=len(store),store_destination_direct=dest==root,
                load_storage=variables[root][1])


def capture_store_rejections(ins,types,ops,variables,ptr,imports,keys,complete,defs,m):
    lines,start=inspect.getsourcelines(same_block_memory_edges)
    reject=[start+i for i,s in enumerate(lines) if 'if overlap(target,y[1]):reason="unsupported_overlapping_store";break' in s]
    terminal=[start+i for i,s in enumerate(lines) if 'if not admitted:bump(reason);' in s]
    need(len(reject)==len(terminal)==1,"frontier_trace_lines")
    candidates={};reasons={}
    def local(frame,event,arg):
        if event!="line":return local
        d=frame.f_locals
        if frame.f_lineno not in (reject[0],terminal[0]):return local
        key=(d["id_"],d["lane"])
        if key not in keys:return local
        if frame.f_lineno==reject[0]:
            # The traced line has a condition, so ignore nonoverlapping paths.
            target,y=d["target"],d["y"]
            n=min(len(target),len(y[1]))
            if target[:n]!=y[1][:n]:return local
            need(key not in candidates,"frontier_duplicate_store")
            candidates[key]=(d["a2"],d["st"],d["sp"],target)
        else:
            need(key not in reasons,"frontier_duplicate_terminal")
            reasons[key]=(d["sc"],d["reason"],d["admitted"])
        return local
    def hook(frame,event,arg):
        return local if event=="call" and frame.f_code is same_block_memory_edges.__code__ else None
    need(sys.gettrace() is None,"frontier_trace_available")
    try:
        sys.settrace(hook)
        traced=same_block_memory_edges(ins,types,ops,variables,ptr,imports)
    finally:sys.settrace(None)
    need(traced==same_block_memory_edges(ins,types,ops,variables,ptr,imports),"frontier_trace_identity")
    need(set(reasons)==set(keys) and all(sc==7 and not admitted for sc,reason,admitted in reasons.values()),"frontier_terminal_scope")
    need(set(candidates)=={k for k,(sc,reason,admitted) in reasons.items() if reason=="unsupported_overlapping_store"},"frontier_store_partition")
    result={}
    for key,(sc,reason,_) in reasons.items():
        if key in candidates:
            store,st,sp,target=candidates[key]
            result[key]=dict(reason=reason,**predicates(types,ops,variables,ptr,complete,defs,m,*key,target,store,st,sp))
        else:result[key]=dict(reason=reason,load_storage=sc)
    return traced,result


def calibrate(output):
    global phase
    phase="authored_frontier"
    # Local whole-vector store with a typed SSA opcode outside the historical
    # value index, then a load. Control: known scalar/vector value admitted.
    header=HEADER
    source=header+function(100,
        "%310 = OpVariable %15 Function\n"
        "%311 = OpFDiv %3 %9 %10\n"
        "OpStore %310 %311\n%300 = OpLoad %3 %310")
    # FDiv is in the historical index; use OpFRem (opcode 140) instead.
    source=source.replace("OpFDiv","OpFRem")
    with tempfile.TemporaryDirectory(prefix="gt-output-store-frontier-") as d:
        tmp=Path(d);asm=tmp/"control.spvasm";bin=tmp/"control.spv"
        asm.write_text(source,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(bin)],check=True)
        rows=instructions(bin.read_bytes());complete=validated_index(bin,rows);defs=definitions(bin,complete)
        m=SwitchModule(rows)
        types=m.types
        ops={a[1]:(op,a[0],tuple(a[2:])) for op,a in rows if op in (43,44,61)}
        variables={a[1]:(a[0],a[2]) for op,a in rows if op==59}
        def ptr(i):return (i,()) if i in variables else None
        (edges,counts),result=capture_store_rejections(rows,types,ops,variables,ptr,{}, {(300,0)},complete,defs,m)
        expected=dict(reason="unsupported_overlapping_store",load_shape="float32_scalar",root_shape="float32_scalar",
            load_path_depth=0,store_path_depth=0,store_path_relation="equal",store_value_indexed=False,
            restricted_store_type_known=False,full_value_type_known=True,full_pointer_type_known=True,
            full_value_pointee_match=True,full_value_shape="float32_scalar",full_pointee_shape="float32_scalar",full_value_definition="OpFRem",
            full_value_scalar_vector_width=1,store_operand_count=2,store_destination_direct=True,load_storage=7)
        need(result=={(300,0):expected} and not edges and counts.get("storage_7_unsupported_overlapping_store")==1,"authored_frontier_exact")
        # FRem is itself an opaque memory barrier to earlier stores, but the
        # immediately following direct store is the first overlapping write.
        # A full type index alone is not a value provenance proof.
        control=dict(ops);control[311]=(140,3,(9,10))
        admitted,mc=same_block_memory_edges(rows,types,control,variables,ptr,{})
        need(admitted=={(300,0):(311,0)} and mc.get("admitted_storage_7")==1,"authored_index_control")
    o=dict(status="AUTHORED_OUTPUT_STORE_FRONTIER_CENSUS_PASS",validated_vulkan11=1,
           missing_restricted_type_predicate_exact=True,complete_type_index_recovers_store_shape=True,
           historical_trace_result_unchanged=True,authored_observation=expected,
           original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_STORE_FRONTIER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    prior=json.loads(read(a.overlay_actual,256*1024))
    cal=json.loads(read(a.output_calibration,256*1024))
    need(prior["run"]==48426212793 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["authored_calibration_independent_pass"] and prior["private_cleanup_pass"],"overlay_actual")
    expected=prior["observed"]
    need(expected["legacy_overlay"]["diagnostic_overlay_edges"]==48 and expected["compiled_and_isolated_results_exact"] and expected["corrected_overlay"]["component"]["terminal_loads"]=={"position:storage:7":4,"varying:storage:7":2} and not expected["corrected_overlay"]["component"]["followed_loads"],"overlay_exact")
    need(cal["status"]=="AUTHORED_OUTPUT_STORE_FRONTIER_CENSUS_PASS" and cal["validated_vulkan11"]==1 and cal["missing_restricted_type_predicate_exact"] and cal["complete_type_index_recovers_store_shape"] and cal["historical_trace_result_unchanged"] and not cal["original_read"],"output_calibration")
    phase="exact_parity_replay"
    captures=[];terminal_views=[]
    def copied(fn,changes):
        g=dict(changes)
        if fn is trace_side and "component_trace" in g and "same_block_memory_edges" in g:
            old_memory=g["same_block_memory_edges"]
            old_component=g["component_trace"]
            need(old_component is lane_component_trace,"capture_component")
            local=[]
            def memory(ins,types,ops,variables,ptr,imports):
                r=old_memory(ins,types,ops,variables,ptr,imports)
                local.append((ins,types,ops,variables,ptr,imports,r))
                return r
            def component(types,ops,constants,imports,seeds,targets,edges,classes):
                need(len(local)==1,"capture_memory")
                r=old_component(types,ops,constants,imports,seeds,targets,edges,classes)
                if len(edges)==48:
                    need(not captures,"capture_unique")
                    captures.append((local[0],types,ops,seeds,edges,classes,r))
                return r
            g["same_block_memory_edges"]=memory;g["component_trace"]=component
        elif "terminal_capture" in g:
            old=g["terminal_capture"]
            def capture(raw,ref,targets,rows,view):
                r=old(raw,ref,targets,rows,view)
                need(not terminal_views,"capture_terminal_unique")
                terminal_views.append((rows,view,r))
                return r
            g["terminal_capture"]=capture
        return copy_function(fn,g)
    g=dict(prior_observe.__globals__)
    need(g["copy_function"] is copy_function,"copy_identity")
    g["copy_function"]=copied
    clone=FunctionType(prior_observe.__code__,g,prior_observe.__name__,prior_observe.__defaults__,prior_observe.__closure__)
    need(clone(a)==expected and len(captures)==len(terminal_views)==1,"parity_replay")
    need(prior_observe.__globals__["copy_function"] is copy_function,"copy_identity")
    phase="terminal_output_census"
    ((ins,types,ops,variables,ptr,imports,edge_result),ct,co,seeds,edges,classes,comp)=captures[0]
    rows,view,tr=terminal_views[0]
    second,residual,terminals=tr
    need(ins==rows and ct==types and co==ops and edge_result[0]==edges and len(edges)==48,"capture_identity")
    need(comp[1]==expected["corrected_overlay"]["component"],"component_identity")
    keys={};sinks=Counter()
    for label,id_,base in seeds:
        need(label in ("position","varying") and base==0 and ops[id_][0]==61 and classes.get(id_)==7,"output_seed")
        w=value_width(types,ops[id_][1])
        need(w in (2,4),"output_seed_width")
        for lane in range(w):
            key=(id_,lane)
            need(key not in keys and key not in edges,"output_seed_disjoint")
            keys[key]=label;sinks[label]+=1
    need(sinks=={"position":4,"varying":2} and len(keys)==6,"output_population")
    need(all(terminals.get(k)==(7,"unsupported_overlapping_store") for k in keys),"output_terminal_identity")
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(instructions(raw)==rows,"output_binary_identity")
    complete=typed_disassembly(p,rows);defs=definitions(p,complete);m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"output_complete_index")
    m.values.update(complete)
    (old,counts),r=capture_store_rejections(view,types,ops,variables,ptr,imports,set(keys),complete,defs,m)
    need(old==second[2] and counts==second[4] and len(old)==40,"output_shadow_identity")
    groups=Counter()
    for key,o in r.items():
        groups[json.dumps(dict(sink=keys[key],**o),sort_keys=True)]+=1
    need(sum(groups.values())==6 and read(p,1024*1024)==raw,"output_partition")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_STORE_FRONTIER_CENSUS",prior_run=48426212793,
        exact_parity_replayed=True,original_shadow_recertified=True,historical_trace_result_unchanged=True,
        exact_terminal_seed_identity=True,distinct_terminal_loads=len({k[0] for k in keys}),
        terminal_output_lanes=6,position_lanes=4,varying_lanes=2,
        groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(groups.items())],
        diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_predicate_census_only=True,original_edges_admitted=False,original_tracer_changed=False,
        executable_binary_changed=False,call_return_edges_added=False,original_production_gate_changed=False,
        private_names_or_payload_exported=False,negative_nonuse_proven=False,numeric_equivalence_verified=False,
        final_output_verified=False,production=False,device=False,XAPK=False)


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
              "parity-failure","overlay-actual","output-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("definition_disassembly definition_identity definition_population frontier_overlap frontier_trace_lines frontier_duplicate_store frontier_duplicate_terminal frontier_trace_available frontier_trace_identity frontier_terminal_scope frontier_store_partition authored_frontier_exact authored_index_control overlay_actual overlay_exact output_calibration capture_component capture_memory capture_unique capture_terminal_unique copy_identity parity_replay capture_identity component_identity output_seed output_seed_width output_seed_disjoint output_population output_terminal_identity output_binary_identity output_complete_index output_shadow_identity output_partition".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"output_calibration")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_STORE_FRONTIER_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_STORE_FRONTIER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
