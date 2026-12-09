"""Exact eight-lane diagnostic overlay; never changes the original tracer or SPIR-V.

Replays the accepted declaration census, independently reconstructs the
historical shadow partition, and joins only the exact private endpoints.
The original call-return and output barriers remain in place.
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
from tools.gt_volumetric_unity.authored_switch_shadow_memory import shadow_view
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, structural_row
from tools.gt_volumetric_unity.original_direct_call_census import capture_unchanged_trace, typed_disassembly
from tools.gt_volumetric_unity.original_switch_shadow_frontier import capture_shadow
from tools.gt_volumetric_unity.original_private_reaching_definition_census import terminal_capture
from tools.gt_volumetric_unity.compiled_reflection import reflect, members
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges, component_trace
from tools.gt_volumetric_unity.original_private_local_declaration_census import (
    observe as previous_observe, improved_classify, improved_interval)
from tools.gt_volumetric_unity.original_private_caller_interval_census import positions
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def overlay(edges, counts, candidates, missing, opaque, types, ops):
    """Admit only exact disjoint typed vec4 load->writer lane endpoints."""
    need(len(candidates)==len(missing)==8 and set(candidates)==set(missing),"overlay_exact_scope")
    need(not(set(candidates)&set(edges)) and not(set(candidates)&set(opaque)),"overlay_disjoint")
    def vec4(t):
        op,a=types.get(t,(0,()))
        return op==23 and len(a)==2 and a[1]==4 and types.get(a[0])==(22,(32,))
    need(len({k[0] for k in candidates})==2 and len({v[0] for v in candidates.values()})==1,"overlay_endpoint_population")
    for (load,lane),(value,source_lane) in candidates.items():
        need(load in ops and value in ops and ops[load][0]==61 and
             ops[load][1]==ops[value][1] and vec4(ops[load][1]) and
             type(lane) is int and 0<=lane<4 and source_lane==lane,"overlay_type")
    need(all({lane for l,lane in candidates if l==load}==set(range(4)) for load in {k[0] for k in candidates}),"overlay_lane_partition")
    result=dict(edges);result.update(candidates)
    diagnostic=dict(counts)
    for k in ("no_prior_same_block_store","storage_6_no_prior_same_block_store","unadmitted_storage_6"):
        need(diagnostic.get(k,0)>=8,"overlay_count_partition")
        diagnostic[k]-=8
        if diagnostic[k]==0:del diagnostic[k]
    diagnostic["admitted_storage_6"]=diagnostic.get("admitted_storage_6",0)+8
    need(len(result)==len(edges)+8 and all(result.get(k)==v for k,v in edges.items()) and not(set(result)&set(opaque)),"overlay_preservation")
    return result,diagnostic


def candidates_from_view(rows,view,complete,ids):
    variables,loads,stores,calls,entries,first=positions(rows)
    targets=[loads[i] for i in sorted(ids)]
    need(len(targets)==2 and len({(f,a[2],a[0]) for f,b,p,a in targets})==1,"overlay_shared_root")
    owner,_,_,a=targets[0];t,_,root=a
    writer=[x for x in stores if x[3][0]==root]
    incoming=[x for x in calls if x[3][2]==owner]
    need(len(writer)==len(incoming)==1,"overlay_unique_writer")
    wf,wb,wp,wa=writer[0];cf,cb,cp,ca=incoming[0]
    need((wf,wb)==(cf,cb) and wp<cp and complete.get(wa[1])==t,"overlay_writer_order")
    need(improved_interval(view,complete,root,wp+1,cp)["no_write_interval_certified"],"overlay_caller_interval")
    candidates={}
    for lid,(f,b,p,a) in zip(sorted(ids),targets,strict=True):
        need(b==first[owner] and a==(t,lid,root),"overlay_load_identity")
        start=next(i for i in range(p-1,-1,-1) if rows[i][0]==248)+1
        need(improved_interval(view,complete,root,start,p)["no_write_interval_certified"],"overlay_entry_interval")
        for lane in range(4):candidates[(lid,lane)]=(wa[1],lane)
    return candidates


def calibrate(output):
    global phase
    phase="authored_overlay"
    # Real validated source-free vertex module; no source resource is used.
    header=HEADER.replace('OpEntryPoint GLCompute %100 "main"\nOpExecutionMode %100 LocalSize 1 1 1',
        'OpEntryPoint Vertex %100 "main" %30\nOpDecorate %30 BuiltIn Position')
    header=header.replace("%20 = OpVariable", "%16 = OpTypePointer Output %4\n%30 = OpVariable %16 Output\n%20 = OpVariable",1)
    source=header+function(100,"OpStore %22 %11\n%110 = OpFunctionCall %1 %200")+function(200,
        "%300 = OpLoad %4 %22\n%301 = OpLoad %4 %22\nOpStore %30 %300\nOpStore %30 %301")
    with tempfile.TemporaryDirectory(prefix="gt-private-overlay-authored-") as d:
        tmp=Path(d);asm=tmp/"overlay.spvasm";binary=tmp/"overlay.spv"
        asm.write_text(source,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
        rows=instructions(binary.read_bytes());complete=validated_index(binary,rows)
        cand=candidates_from_view(rows,rows,complete,{300,301})
        expected={(i,l):(11,l) for i in (300,301) for l in range(4)}
        need(cand==expected,"authored_endpoints")
        m=SwitchModule(rows)
        ops={a[1]:(op,a[0],a[2:]) for op,a in rows if op in (43,44,61)}
        counts={"no_prior_same_block_store":8,"storage_6_no_prior_same_block_store":8,"unadmitted_storage_6":8}
        old={}
        new,diag=overlay(old,counts,cand,set(cand),set(),m.types,ops)
        need(new==expected and diag=={"admitted_storage_6":8} and old=={} and counts["unadmitted_storage_6"]==8,"authored_overlay")
        seeds=[("position",300,0),("position",301,0)]
        leaves={(11,i):("authored",i) for i in range(4)}
        before,bc=component_trace(m.types,ops,{}, {},seeds,leaves,old,{300:6,301:6})
        after,ac=component_trace(m.types,ops,{}, {},seeds,leaves,new,{300:6,301:6})
        need(all(not v for v in before.values()) and all(v=={("position",i)} for (_,i),v in after.items()),"authored_output")
        need(bc["terminal_loads"]=={"position:storage:6":8} and ac["followed_loads"]=={"position:storage:6":8} and not ac["terminal_loads"],"authored_followed")
        failures={}
        bad=dict(cand);bad[(300,0)]=(11,1)
        wrong=dict(ops);wrong[11]=(44,3,(9,10,9,10))
        for name,args,reason in (
            ("overlap",({(300,0):(11,0)},counts,cand,set(cand),set(),m.types,ops),"overlay_disjoint"),
            ("opaque",({},counts,cand,set(cand),{(301,0)},m.types,ops),"overlay_disjoint"),
            ("missing_lane",({},counts,cand,set(cand)-{(300,0)},set(),m.types,ops),"overlay_exact_scope"),
            ("wrong_lane",({},counts,bad,set(cand),set(),m.types,ops),"overlay_type"),
            ("wrong_type",({},counts,cand,set(cand),set(),m.types,wrong),"overlay_type"),
            ("count_underflow",({},dict(counts,unadmitted_storage_6=7),cand,set(cand),set(),m.types,ops),"overlay_count_partition")):
            try:overlay(*args)
            except ValueError as exc:need(str(exc)==reason,"authored_negative_reason")
            else:raise ValueError("authored_negative_accepted")
            failures[name]=True
    o=dict(status="AUTHORED_PRIVATE_WRITER_EDGE_OVERLAY_PASS",validated_vulkan11=1,
           exact_candidate_lanes=8,baseline_edges=0,overlay_edges=8,position_leaf_lanes_before=0,
           position_leaf_lanes_after=4,terminal_load_events_before=8,followed_load_events_after=8,
           rejected_controls=failures,original_read=False,original_edges_admitted=False,
           production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_WRITER_EDGE_OVERLAY "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    actual=json.loads(read(a.declaration_actual,256*1024))
    terminal=json.loads(read(a.terminal_actual,256*1024))
    cal=json.loads(read(a.overlay_calibration,256*1024))
    need(actual["run"]==48421071547 and actual["conclusion"]=="success" and actual["independent_aggregate_pass"] and actual["authored_calibration_independent_pass"] and actual["private_cleanup_pass"],"declaration_receipt")
    expected=actual["observed"]
    need(expected["distinct_certified_entry_declarations"]==10 and expected["exact_candidate_lane_count"]==8 and expected["candidate_lane_identity_exact"] and expected["common_whole_writer_value"] and expected["additional_edges_applied"]==0,"declaration_exact")
    need(terminal["run"]==48398527554 and terminal["conclusion"]=="success" and terminal["independent_aggregate_pass"] and terminal["private_cleanup_pass"],"terminal_receipt")
    need(cal["status"]=="AUTHORED_PRIVATE_WRITER_EDGE_OVERLAY_PASS" and cal["validated_vulkan11"]==1 and cal["exact_candidate_lanes"]==8 and cal["overlay_edges"]==8 and cal["position_leaf_lanes_after"]==4 and len(cal["rejected_controls"])==6 and all(cal["rejected_controls"].values()) and not cal["original_read"],"overlay_calibration")
    phase="exact_declaration_replay"
    captured=[]
    def wrapper(rows,view,complete,ids,expected_removed=None):
        need(not captured,"overlay_capture")
        o,extra=improved_classify(rows,view,complete,ids,expected_removed)
        need(extra["exact_candidate_lane_count"]==8 and extra["distinct_certified_entry_declarations"]==10,"overlay_capture")
        cand=candidates_from_view(rows,view,complete,ids)
        captured.append((rows,view,complete,cand))
        return o,extra
    g=dict(previous_observe.__globals__)
    need(g["improved_classify"] is improved_classify,"overlay_global")
    g["improved_classify"]=wrapper
    clone=FunctionType(previous_observe.__code__,g,previous_observe.__name__,previous_observe.__defaults__,previous_observe.__closure__)
    need(clone(a)==expected and len(captured)==1,"declaration_replay")
    need(previous_observe.__globals__["improved_classify"] is improved_classify,"overlay_global")
    rows,view,complete,cand=captured[0]
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(instructions(raw)==rows and typed_disassembly(p,rows)==complete,"overlay_binary_identity")
    phase="historical_partition"
    ref=reflect(p,0);m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"overlay_complete_index")
    m.values.update(complete)
    roots,chains,callers=index_roots(m,rows)
    exp,_=members(ref,True)
    targets=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(exp.items())]
    need(len(targets)==2,"overlay_matrix_population")
    h=terminal["observed"]
    base,old_events=capture_unchanged_trace(raw,ref,targets)
    need(base==h["baseline"] and len(old_events)==50,"overlay_baseline")
    first=set();wrapper_sites=set()
    for i in {i for i,_,_,_ in old_events}:
        owner,call=callers[i];s=structural_row(m,roots,chains,owner,call)
        (first if s["terminators"].get("251")==1 else wrapper_sites).add(i)
    need(len(first)==6 and len(wrapper_sites)==1,"overlay_first_sites")
    first_view,_,allowed=shadow_view(rows,m,first)
    need(allowed==first,"overlay_first_certification")
    first_result,frontier=capture_shadow(raw,ref,targets,rows,first_view)
    first_trace,b0,b1,c0,c1=first_result
    need(first_trace==h["first"] and len(b0)==4 and len(b1)==28 and len(frontier)==26,"overlay_first_replay")
    remaining={i for i,_,_,_ in frontier}
    _,_,extra=shadow_view(rows,m,remaining)
    need(len(extra)==2 and remaining==extra|wrapper_sites and not extra&first,"overlay_extra_sites")
    candidate={(lid,lane):sc for i,sc,lid,lane in frontier if i in extra}
    opaque={(lid,lane):sc for i,sc,lid,lane in frontier if i in wrapper_sites}
    need(len(candidate)==20 and len(opaque)==6 and not(set(candidate)&set(opaque)),"overlay_frontier")
    second_view,_,allowed=shadow_view(rows,m,first|extra)
    need(second_view==view and len(allowed)==8,"overlay_shadow_identity")
    second_result,residual,terminals=terminal_capture(raw,ref,targets,rows,view)
    second_trace,before,after,base_counts,shadow_counts=second_result
    need(second_trace==h["second"] and before==b0 and base_counts==c0 and len(after)==40 and all(after.get(k)==v for k,v in b1.items()),"overlay_second_replay")
    new=set(after)-set(b1)
    missing=set(candidate)-new
    need(len(new)==12 and new<=set(candidate) and missing==set(cand) and all(candidate[k]==6 and terminals.get(k)==(6,"no_prior_same_block_store") for k in missing),"overlay_missing_exact")
    need({(lid,lane) for i,sc,lid,lane in residual}==set(opaque) and all(terminals.get(k)==(6,"opaque_barrier_57") for k in opaque),"overlay_opaque_exact")
    phase="diagnostic_overlay"
    original_helper=trace_side.__globals__["same_block_memory_edges"]
    need(original_helper is same_block_memory_edges,"overlay_trace_identity")
    memory_captures=[]
    def memory_scan(ins,types,ops,variables,ptr,imports):
        need(ins==rows and not memory_captures,"overlay_trace_view")
        previous,counts=same_block_memory_edges(view,types,ops,variables,ptr,imports)
        need(previous==after and counts==shadow_counts,"overlay_previous_exact")
        combined,adjusted=overlay(previous,counts,cand,missing,opaque,types,ops)
        memory_captures.append((combined,adjusted))
        return combined,adjusted
    gl=dict(trace_side.__globals__);gl["same_block_memory_edges"]=memory_scan
    trace=FunctionType(trace_side.__code__,gl,trace_side.__name__,trace_side.__defaults__,trace_side.__closure__)
    result=trace(raw,ref,targets)
    need(len(memory_captures)==1 and result["typed_memory_edges"]==48 and result["memory_diagnostics"]==memory_captures[0][1],"overlay_trace_result")
    need(trace_side.__globals__["same_block_memory_edges"] is original_helper and trace_side(raw,ref,targets)==base and read(p,1024*1024)==raw,"overlay_original_unchanged")
    need(len(result["rows"])==len(second_trace["rows"])==2 and result["component"]["sinks"]==second_trace["component"]["sinks"],"overlay_sink_identity")
    for old,row in zip(second_trace["rows"],result["rows"],strict=True):
        need(all(row[k]==old[k] for k in ("raw_layout_admitted","typed_load_events","typed_value_lane_count","unresolved_member_loads")) and row["reachable_load_lanes"]>=old["reachable_load_lanes"] and row["reachable_storage_elements"]>=old["reachable_storage_elements"] and set(old["position_lanes"])<=set(row["position_lanes"]) and set(old["varying_lanes"])<=set(row["varying_lanes"]),"overlay_monotonic")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_WRITER_EDGE_OVERLAY",prior_run=48421071547,
        prior_declaration_exact=True,terminal_partition_exact=True,original_shadow_recertified=True,
        validated_original_replayed=True,exact_candidate_endpoint_identity=True,prior_edges_preserved=True,
        baseline_edges=4,prior_shadow_edges=40,diagnostic_overlay_edges=48,new_private_overlay_edges=8,
        opaque_wrapper_lanes=6,opaque_wrapper_preserved=True,original_baseline_unchanged=True,
        before=second_trace,after=result,diagnostic_overlay_only=True,original_edges_admitted=False,
        original_tracer_changed=False,executable_binary_changed=False,call_return_edges_added=False,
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
              "interval-actual","declaration-calibration","declaration-actual","overlay-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("overlay_exact_scope overlay_disjoint overlay_endpoint_population overlay_type overlay_lane_partition overlay_count_partition overlay_preservation overlay_shared_root overlay_unique_writer overlay_writer_order overlay_caller_interval overlay_load_identity overlay_entry_interval authored_endpoints authored_overlay authored_output authored_followed authored_negative_reason authored_negative_accepted declaration_receipt declaration_exact terminal_receipt overlay_calibration overlay_capture overlay_global declaration_replay overlay_binary_identity overlay_complete_index overlay_matrix_population overlay_baseline overlay_first_sites overlay_first_certification overlay_first_replay overlay_extra_sites overlay_frontier overlay_shadow_identity overlay_second_replay overlay_missing_exact overlay_opaque_exact overlay_trace_identity overlay_trace_view overlay_previous_exact overlay_trace_result overlay_original_unchanged overlay_sink_identity overlay_monotonic".split())
    try:
        if a.calibrate:
            calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"overlay_calibration")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_PRIVATE_WRITER_EDGE_OVERLAY_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_WRITER_EDGE_OVERLAY "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
