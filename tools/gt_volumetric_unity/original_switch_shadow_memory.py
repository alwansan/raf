"""Private original reference shadow-memory diagnostic, not a shader edit.

Use the exact historical trace code with a private copied globals mapping.
Only its memory scan sees the certified, non-executable shadow instruction
view; SSA, source binary, original globals and call-return edges are unchanged.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from types import FunctionType
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.authored_switch_shadow_memory import shadow_view
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges
from tools.gt_volumetric_unity.original_switch_uniform_accessor import observe as prior_observe
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, structural_row
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly, capture_unchanged_trace
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side
from tools.gt_volumetric_unity.compiled_reflection import reflect, members


def clone_trace(raw, ref, targets, rows, view):
    """Isolate the memory scan without changing the original function/globals."""
    need(trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges,"historical_helper")
    globals_copy=dict(trace_side.__globals__);captured=[]
    def memory_scan(ins,types,ops,variables,ptr,imports):
        need(ins==rows and not captured,"exact_instruction_view")
        before,base_counts=same_block_memory_edges(ins,types,ops,variables,ptr,imports)
        after,shadow_counts=same_block_memory_edges(view,types,ops,variables,ptr,imports)
        captured.append((before,after,base_counts,shadow_counts))
        return after,shadow_counts
    globals_copy["same_block_memory_edges"]=memory_scan
    f=FunctionType(trace_side.__code__,globals_copy,trace_side.__name__,trace_side.__defaults__,trace_side.__closure__)
    result=f(raw,ref,targets)
    need(len(captured)==1 and trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges,"isolated_scan")
    return result,*captured[0]


def observe(a):
    prior=json.loads(read(a.original_switch_prior,256*1024))
    cal=json.loads(read(a.shadow_prior,256*1024))
    need(prior["run"]==48382879109 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"],"reference_receipt")
    need(cal["run"]==48385058227 and cal["conclusion"]=="success" and cal["independent_aggregate_pass"] and cal["superseded_run"]["aggregate_exact"],"shadow_receipt")
    c=cal["observed"]
    need((c["baseline_edges"],c["shadow_edges"],c["new_edges"],c["blocked_probes"])==(5,24,19,11) and c["baseline_preserved"] and c["prior_calibration_exact"],"calibration")
    need(all(not c[k] for k in ("original_read","original_tracer_changed","executable_binary_changed","call_return_edges_added")),"calibration_scope")
    historical=prior_observe(a)
    need(historical==prior["observed"] and historical["selected_provenance_events"]==44,"reference_exact")
    p=a.private/"1/named.spv";raw=read(p,1024*1024);ref=reflect(p,0)
    rows=instructions(raw);m=SwitchModule(rows)
    indexed=typed_disassembly(p,rows)
    need(all(indexed.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(indexed)
    roots,chains,callers=index_roots(m,rows)
    exp,_=members(ref,True)
    targets=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(exp.items())]
    need(len(targets)==2,"matrix_population")
    baseline,events=capture_unchanged_trace(raw,ref,targets)
    need(len(events)==50 and len({i for i,_,_,_ in events})==7,"baseline_population")
    requested=set();wrapper=set()
    for i in {i for i,_,_,_ in events}:
        need(i in callers,"site_owner")
        owner,call=callers[i]
        s=structural_row(m,roots,chains,owner,call)
        (requested if s["terminators"].get("251")==1 else wrapper).add(i)
    need(len(requested)==6 and len(wrapper)==1,"site_population")
    view,decisions,allowed=shadow_view(rows,m,requested)
    need(allowed==requested and all(v=="certified_known_uniform_case" for v in decisions.values()),"certified_sites")
    candidate={(id_,lane):sc for i,sc,id_,lane in events if i in allowed}
    opaque={(id_,lane):sc for i,sc,id_,lane in events if i in wrapper}
    need(len(candidate)==44 and len(opaque)==6 and not (candidate.keys()&opaque.keys()),"candidate_population")
    # Empty shadow is a positive identity control against the entire historical trace.
    identity,b0,b1,c0,c1=clone_trace(raw,ref,targets,rows,rows)
    need(identity==baseline and b0==b1 and c0==c1,"empty_shadow_identity")
    after,before_edges,shadow_edges,before_counts,shadow_counts=clone_trace(raw,ref,targets,rows,view)
    need(before_edges==b0 and before_counts==c0,"baseline_edges_exact")
    need(all(shadow_edges.get(k)==v for k,v in before_edges.items()),"baseline_preserved")
    new=set(shadow_edges)-set(before_edges)
    need(new<=candidate.keys() and not (new&opaque.keys()),"new_edge_scope")
    need(not (set(shadow_edges)&opaque.keys()),"wrapper_remains_opaque")
    need(trace_side(raw,ref,targets)==baseline and read(p,1024*1024)==raw,"original_unchanged")
    need(baseline["typed_memory_edges"]==len(before_edges) and after["typed_memory_edges"]==len(shadow_edges),"edge_totals")
    # Do not export ids, operands, source values, offsets or raw binary.
    def counts(keys,source):
        return dict(sorted(Counter(str(source[k]) for k in keys).items()))
    unresolved=set(candidate)-new
    # Historical component summary and matrix rows already contain only counts/sink classes.
    return dict(status="OBSERVED_REFERENCE_SWITCH_SHADOW_MEMORY",selected_ordinal=12,
                original_switch_run=48382879109,shadow_calibration_run=48385058227,
                prior_reference_exact=True,empty_shadow_identity=True,baseline_edges_exact=True,
                baseline_preserved=True,original_replay_unchanged=True,certified_sites=6,
                candidate_events=44,opaque_wrapper_sites=1,opaque_wrapper_events=6,
                restored_candidate_events=len(new),unresolved_candidate_events=len(unresolved),
                restored_by_storage=counts(new,candidate),unresolved_by_storage=counts(unresolved,candidate),
                candidate_by_storage=counts(candidate,candidate),opaque_by_storage=counts(opaque,opaque),
                baseline_edge_count=len(before_edges),shadow_edge_count=len(shadow_edges),
                baseline=baseline,shadow=after,
                call_return_edges_added=False,original_tracer_changed=False,executable_binary_changed=False,
                original_production_gate_changed=False,negative_nonuse_proven=False,
                numeric_equivalence_verified=False,final_output_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except Exception as exc:
        print("GT_REFERENCE_SWITCH_SHADOW_MEMORY_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_REFERENCE_SWITCH_SHADOW_MEMORY "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
