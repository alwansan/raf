"""Isolated lane-key correction and exact Private writer edge overlay.

Keep all historical sources, results and gates immutable. Calibrate the
one predicate/index correction, replay the exact original overlay using
legacy traversal, then compare all three memory views using the corrected
traversal. This is a diagnostic, not an executable or production change.
"""
import argparse
import inspect
import json
import sys
import tempfile
from pathlib import Path
from types import FunctionType
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.authored_matrix_vertex_private import component_trace, same_block_memory_edges
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side, component_trace as compiled_component_trace
from tools.gt_volumetric_unity.original_private_reaching_definition_census import terminal_capture
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import safe_failure
from tools.gt_volumetric_unity import original_private_writer_edge_overlay as previous

phase="setup"


def lane_component_trace(types,ops,constants,imports,seeds,targets,memory_edges=None,load_classes=None):
    """Typed scalar/vector lanes and optional conservative same-block memory edges."""
    memory_edges=memory_edges or {};load_classes=load_classes or {};terminal_loads={};followed_loads={}
    def lanes(t):
        row=types.get(t)
        if row is None:return None
        op,a=row
        if op in (21,22):return 1
        if op==23 and len(a)==2 and a[1] in (2,3,4) and lanes(a[0])==1:return a[1]
        return None
    def width(id_):
        return lanes(ops[id_][1]) if id_ in ops else None
    def next_lanes(id_,lane):
        row=ops.get(id_)
        if row is None:return None
        op,t,a=row
        w=width(id_)
        if op==61:return (memory_edges[(id_,lane)],) if (id_,lane) in memory_edges else ()
        if op in (1,41,42,43,44,45,46):return ()
        if op in (83,127) and len(a)==1 and width(a[0])==w:return ((a[0],lane),)
        if op in (129,131,133,136) and len(a)==2 and all(width(x)==w for x in a):
            return tuple((x,lane) for x in a)
        if op==148 and len(a)==2 and w==1 and width(a[0])==width(a[1]) and width(a[0]) in (2,3,4):
            return tuple((x,l) for x in a for l in range(width(x)))
        if op==142 and len(a)==2 and width(a[0])==w and width(a[1])==1:
            return ((a[0],lane),(a[1],0))
        if op==12 and len(a)==5 and imports.get(a[0])=="GLSL.std.450" and a[1]==50 and all(width(x)==w for x in a[2:]):
            return tuple((x,lane) for x in a[2:])
        if op==80 and a and all(width(x) is not None for x in a):
            ws=[width(x) for x in a]
            if sum(ws)!=w:return None
            for x,k in zip(a,ws,strict=True):
                if lane<k:return ((x,lane),)
                lane-=k
            return None
        if op==79 and len(a)>=3:
            x,y,*selectors=a;wx,wy=width(x),width(y)
            if wx is None or wy is None or len(selectors)!=w:return None
            k=selectors[lane]
            if k==0xffffffff:return ()
            if k<wx:return ((x,k),)
            if k<wx+wy:return ((y,k-wx),)
            return None
        if op==81 and len(a)==2 and w==1 and width(a[0]) is not None and 0<=a[1]<width(a[0]):
            return ((a[0],a[1]),)
        if op==77 and len(a)==2 and w==1 and a[1] in constants and width(a[0]) is not None:
            i=constants[a[1]]
            if 0<=i<width(a[0]):return ((a[0],i),)
        if op==82 and len(a)==3 and width(a[0])==1 and width(a[1])==w and 0<=a[2]<w:
            return ((a[0],0),) if lane==a[2] else ((a[1],lane),)
        return None
    reached={x:set() for x in targets};frontier={};used={};sink_rows=[]
    for seed in seeds:
        label,id_=seed[:2];base_lane=seed[2] if len(seed)==3 else 0
        w=width(id_)
        if w is None:
            sink_rows.append(dict(sink=label,lanes=0,unadmitted=True))
            continue
        sink_rows.append(dict(sink=label,lanes=w,base_lane=base_lane,unadmitted=False))
        for out_lane in range(w):
            todo=[(id_,out_lane)];seen=set()
            while todo:
                x,l=todo.pop()
                if (x,l) in seen:continue
                seen.add((x,l));need(len(seen)<=100000,"component_graph_bound")
                wx=width(x)
                if wx is None or not 0<=l<wx:
                    frontier["unknown_or_invalid_lane"]=frontier.get("unknown_or_invalid_lane",0)+1;continue
                if (x,l) in targets:
                    reached[(x,l)].add((label,base_lane+out_lane));continue
                row=ops.get(x);op=row[0] if row else None
                children=next_lanes(x,l)
                if children is None:
                    key=str(op) if op is not None else "unknown"
                    frontier[key]=frontier.get(key,0)+1;continue
                if op==61:
                    dest=followed_loads if children else terminal_loads
                    k=label+":storage:"+str(load_classes.get(x,"unknown"));dest[k]=dest.get(k,0)+1
                if children:used[str(op)]=used.get(str(op),0)+1
                todo.extend(children)
    return reached,dict(sinks=sink_rows,frontier_opcodes=frontier,traversed_opcodes=used,terminal_loads=terminal_loads,followed_loads=followed_loads)


def exact_correction():
    old=inspect.getsource(component_trace).rstrip()
    new=inspect.getsource(lane_component_trace).rstrip()
    anchor="                if x in targets:\n                    reached[x].add((label,base_lane+out_lane));continue"
    replacement="                if (x,l) in targets:\n                    reached[(x,l)].add((label,base_lane+out_lane));continue"
    need(old.count(anchor)==1 and new==old.replace(anchor,replacement).replace("def component_trace(","def lane_component_trace(",1),"lane_source_delta")
    need(compiled_component_trace is not component_trace and inspect.getsource(compiled_component_trace).rstrip()==new.replace("def lane_component_trace(","def component_trace(",1),"compiled_source_parity")
    need(trace_side.__globals__["component_trace"] is compiled_component_trace and trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges,"compiled_globals")


def copy_function(fn,changes):
    g=dict(fn.__globals__);g.update(changes)
    return FunctionType(fn.__code__,g,fn.__name__,fn.__defaults__,fn.__closure__)


def calibrate(output):
    global phase
    phase="authored_lane_controls"
    exact_correction()
    # Reproduce the exact failed authored gate before using corrected lookup.
    with tempfile.TemporaryDirectory(prefix="gt-lane-repro-") as tmp:
        failed=Path(tmp)/"failed.json"
        try:previous.calibrate(failed)
        except ValueError as exc:need(str(exc)=="authored_output","legacy_failure_identity")
        else:raise ValueError("legacy_failure_not_reproduced")
        need(not failed.exists(),"legacy_no_result")
    types={3:(22,(32,)),4:(23,(3,4))}
    ops={11:(44,4,(9,10,9,10)),12:(44,4,(10,9,10,9)),
         20:(79,4,(11,12,3,1,0xffffffff,0)),21:(81,3,(11,2))}
    leaves={(i,l):None for i in (11,12) for l in range(4)}
    before,_=component_trace(types,ops,{}, {},[("position",11,0)],leaves)
    after,_=lane_component_trace(types,ops,{}, {},[("position",11,0)],leaves)
    need(all(not x for x in before.values()),"legacy_tuple_failure")
    need(after=={k:{("position",k[1])} if k[0]==11 else set() for k in leaves},"direct_exact_lanes")
    shuffle,_=lane_component_trace(types,ops,{}, {},[("position",20,0)],leaves)
    expected={k:set() for k in leaves}
    expected[(11,3)]={("position",0)};expected[(11,1)]={("position",1)};expected[(11,0)]={("position",3)}
    need(shuffle==expected,"shuffle_lane_identity")
    extract,_=lane_component_trace(types,ops,{}, {},[("varying",21,2)],leaves)
    need(extract=={k:{("varying",2)} if k==(11,2) else set() for k in leaves},"extract_lane_identity")
    only,_=lane_component_trace(types,ops,{}, {},[("position",20,0)],{(11,2):None})
    need(only=={(11,2):set()},"nonmatching_lane")
    need(previous.calibrate.__globals__["component_trace"] is component_trace,"legacy_globals")
    clone=copy_function(previous.calibrate,{"component_trace":lane_component_trace})
    clone(output)
    need(previous.calibrate.__globals__["component_trace"] is component_trace,"legacy_globals")
    d=json.loads(output.read_text())
    with tempfile.TemporaryDirectory(prefix="gt-compiled-overlay-parity-") as tmp:
        path=Path(tmp)/"compiled.json"
        copy_function(previous.calibrate,{"component_trace":compiled_component_trace})(path)
        need(json.loads(path.read_text())==d,"compiled_authored_parity")
    d["compiled_parity"]=dict(distinct_functions=True,corrected_source_exact=True,
        authored_fixture_results_exact=True,compiled_globals_unchanged=True)
    d["lane_controls"]=dict(exact_two_line_source_delta=True,legacy_authored_failure_reproduced=True,
        direct_tuple_lane_match=True,shuffle_undef_and_permutation_exact=True,extract_lane_match=True,
        nonmatching_lane_unreached=True,legacy_globals_unchanged=True)
    output.write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_WRITER_COMPILED_PARITY "+json.dumps(d,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    exact_correction()
    failure=json.loads(read(a.overlay_failure,256*1024))
    parity_failure=json.loads(read(a.parity_failure,256*1024))
    need(parity_failure["run"]==48424563791 and parity_failure["conclusion"]=="failure" and parity_failure["failed_phase"]=="corrected_lane_comparison" and parity_failure["failed_gate"]=="legacy_globals" and parity_failure["authored_calibration_independent_pass"] and parity_failure["private_cleanup_pass"] and not parity_failure["artifact_published"],"parity_failure_receipt")
    cal=json.loads(read(a.overlay_calibration,256*1024))
    need(failure["run"]==48422960679 and failure["conclusion"]=="failure" and failure["failed_phase"]=="authored_overlay" and failure["failed_gate"]=="authored_output" and failure["original_acquisition_skipped"] and failure["original_overlay_skipped"] and failure["private_cleanup_pass"] and not failure["artifact_published"],"overlay_failure_receipt")
    need(cal["lane_controls"]==dict(exact_two_line_source_delta=True,legacy_authored_failure_reproduced=True,
        direct_tuple_lane_match=True,shuffle_undef_and_permutation_exact=True,extract_lane_match=True,
        nonmatching_lane_unreached=True,legacy_globals_unchanged=True),"lane_controls")
    need(cal["compiled_parity"]==dict(distinct_functions=True,corrected_source_exact=True,authored_fixture_results_exact=True,compiled_globals_unchanged=True),"compiled_calibration_parity")
    need({k:v for k,v in cal.items() if k!="compiled_parity"}==parity_failure["calibration"],"prior_calibration_exact")
    phase="legacy_overlay_replay"
    captured=[];combined=[]
    def observe_terminal(raw,ref,targets,rows,view):
        r=terminal_capture(raw,ref,targets,rows,view)
        need(not captured,"terminal_capture_scope")
        captured.append((raw,ref,targets,rows,view,r[0]))
        return r
    def observe_overlay(*args):
        result=previous.overlay(*args)
        need(not combined,"overlay_capture_scope")
        combined.append(result)
        return result
    need(previous.observe.__globals__["terminal_capture"] is terminal_capture and previous.observe.__globals__["overlay"] is previous.overlay,"legacy_globals")
    clone=copy_function(previous.observe,{"terminal_capture":observe_terminal,"overlay":observe_overlay})
    legacy=clone(a)
    need(len(captured)==len(combined)==1,"overlay_capture_scope")
    need(previous.observe.__globals__["terminal_capture"] is terminal_capture and previous.observe.__globals__["overlay"] is previous.overlay,"legacy_globals")
    raw,ref,targets,rows,view,second=captured[0]
    second_trace,before,after,base_counts,shadow_counts=second
    new,new_counts=combined[0]
    need(legacy["before"]==second_trace and len(before)==4 and len(after)==40 and len(new)==48,"legacy_partition")
    phase="corrected_lane_comparison"
    need(trace_side.__globals__["component_trace"] is compiled_component_trace and trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges,"legacy_globals")
    def corrected(expected_edges,expected_counts):
        calls=[]
        def memory_scan(ins,types,ops,variables,ptr,imports):
            need(ins==rows and not calls,"corrected_view")
            calls.append(True)
            return dict(expected_edges),dict(expected_counts)
        f=copy_function(trace_side,{"same_block_memory_edges":memory_scan,"component_trace":lane_component_trace})
        r=f(raw,ref,targets)
        need(len(calls)==1 and r["typed_memory_edges"]==len(expected_edges) and r["memory_diagnostics"]==expected_counts,"corrected_edge_identity")
        return r
    corrected_base=corrected(before,base_counts)
    corrected_shadow=corrected(after,shadow_counts)
    corrected_overlay=corrected(new,new_counts)
    old_terminal=json.loads(read(a.terminal_actual,256*1024))["observed"]
    legacy_base=old_terminal["baseline"]
    for x,y in ((legacy_base,corrected_base),(legacy["before"],corrected_shadow),(legacy["after"],corrected_overlay)):
        need(x==y,"compiled_result_parity")
        need(x["typed_memory_edges"]==y["typed_memory_edges"] and x["memory_diagnostics"]==y["memory_diagnostics"] and x["component"]["sinks"]==y["component"]["sinks"],"corrected_scope")
        need(len(x["rows"])==len(y["rows"])==2,"corrected_rows")
        for a0,b0 in zip(x["rows"],y["rows"],strict=True):
            need(all(a0[k]==b0[k] for k in ("raw_layout_admitted","typed_load_events","typed_value_lane_count","unresolved_member_loads")),"corrected_target_identity")
    for x,y in ((corrected_base,corrected_shadow),(corrected_shadow,corrected_overlay)):
        for a0,b0 in zip(x["rows"],y["rows"],strict=True):
            need(a0["reachable_load_lanes"]<=b0["reachable_load_lanes"] and a0["reachable_storage_elements"]<=b0["reachable_storage_elements"] and set(a0["position_lanes"])<=set(b0["position_lanes"]) and set(a0["varying_lanes"])<=set(b0["varying_lanes"]),"corrected_monotonic")
    need(trace_side.__globals__["component_trace"] is compiled_component_trace and trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges and trace_side(raw,ref,targets)==legacy_base and read(a.private/"1/named.spv",1024*1024)==raw,"legacy_unchanged")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_WRITER_EDGE_OVERLAY_COMPILED_PARITY",
        prior_run=48421071547,failed_overlay_run=48422960679,failed_parity_run=48424563791,exact_two_line_source_delta=True,
        legacy_overlay=legacy,legacy_baseline=legacy_base,corrected_baseline=corrected_base,
        corrected_shadow=corrected_shadow,corrected_overlay=corrected_overlay,
        exact_memory_views_preserved=True,original_tracer_globals_unchanged=True,original_binary_unchanged=True,
        diagnostic_only=True,compiled_traversal_already_correct=True,authored_helper_correction_matches_compiled=True,compiled_and_isolated_results_exact=True,
        original_edges_admitted=False,original_tracer_changed=False,executable_binary_changed=False,
        call_return_edges_added=False,original_production_gate_changed=False,private_names_or_payload_exported=False,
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
              "interval-actual","declaration-calibration","declaration-actual","overlay-calibration","overlay-failure","parity-failure","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("compiled_source_parity compiled_globals compiled_authored_parity parity_failure_receipt compiled_calibration_parity prior_calibration_exact compiled_result_parity lane_source_delta legacy_failure_identity legacy_failure_not_reproduced legacy_no_result legacy_tuple_failure direct_exact_lanes shuffle_lane_identity extract_lane_identity nonmatching_lane legacy_globals overlay_failure_receipt lane_controls terminal_capture_scope overlay_capture_scope legacy_partition corrected_view corrected_edge_identity corrected_scope corrected_rows corrected_target_identity corrected_monotonic legacy_unchanged".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"overlay_failure_receipt")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_PRIVATE_WRITER_EDGE_OVERLAY_COMPILED_PARITY_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_WRITER_EDGE_OVERLAY_COMPILED_PARITY "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
