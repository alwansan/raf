"""Second bounded reference-only shadow memory replay.

Add only the two newly exposed sites already classified by the exact prior
frontier diagnostic. No executable bytes, original tracer or call-return
edges change. All original reference identities remain private.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.audit import read
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.authored_switch_shadow_memory import shadow_view
from tools.gt_volumetric_unity.original_switch_shadow_memory import clone_trace
from tools.gt_volumetric_unity.original_switch_shadow_frontier import observe as previous_observe, capture_shadow
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, structural_row
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly, capture_unchanged_trace
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side
from tools.gt_volumetric_unity.compiled_reflection import reflect, members


# These are fixed source-authored labels, never exception messages from inputs.
GATE_LABELS=["frontier_receipt","prior_population","frontier_exact_replay","typed_index","baseline_exact","first_sites","first_scope","first_exact","second_sites","second_candidate_scope","storage_scope","combined_scope","baseline_edges_exact","first_edges_preserved","second_new_edge_scope","remaining_exact","opaque_wrapper_preserved","candidate_storage_preserved","certified_sites_not_barriers","original_unchanged","first_edge_population","second_edge_population","output"]

class GateFailure(Exception):
    pass

def need(ok,code):
    if not ok:
        raise GateFailure(code if code in GATE_LABELS else "unclassified_gate")

def observe(a):
    receipt=json.loads(read(a.frontier_prior,256*1024))
    shadow_receipt=json.loads(read(a.reference_shadow_prior,256*1024))
    need(receipt["run"]==48388787649 and receipt["conclusion"]=="success" and receipt["independent_aggregate_pass"] and receipt["private_cleanup_pass"],"frontier_receipt")
    prior=receipt["observed"]
    need((prior["original_certified_sites"],prior["potential_certified_sites"],prior["potential_certified_events"],prior["unadmitted_remaining_events"])==(6,2,20,6),"prior_population")
    need(previous_observe(a)==prior,"frontier_exact_replay")
    p=a.private/"1/named.spv";raw=read(p,1024*1024);ref=reflect(p,0)
    rows=instructions(raw);m=SwitchModule(rows);indexed=typed_disassembly(p,rows)
    need(all(indexed.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(indexed)
    roots,chains,callers=index_roots(m,rows)
    exp,_=members(ref,True)
    targets=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(exp.items())]
    baseline,old_events=capture_unchanged_trace(raw,ref,targets)
    need(len(old_events)==50 and baseline==shadow_receipt["observed"]["baseline"],"baseline_exact")
    first=set();wrapper=set()
    for i in {i for i,_,_,_ in old_events}:
        owner,call=callers[i];s=structural_row(m,roots,chains,owner,call)
        (first if s["terminators"].get("251")==1 else wrapper).add(i)
    need(len(first)==6 and len(wrapper)==1,"first_sites")
    first_view,_,allowed=shadow_view(rows,m,first)
    need(allowed==first,"first_scope")
    first_result,frontier=capture_shadow(raw,ref,targets,rows,first_view)
    first_trace,b0,b1,c0,c1=first_result
    need(first_trace==shadow_receipt["observed"]["shadow"] and len(frontier)==26,"first_exact")
    remaining_sites={i for i,_,_,_ in frontier}
    _,_,extra=shadow_view(rows,m,remaining_sites)
    need(len(extra)==2 and not extra&first and not extra&wrapper and remaining_sites==extra|wrapper,"second_sites")
    candidate={(id_,lane):sc for i,sc,id_,lane in frontier if i in extra}
    opaque={(id_,lane):sc for i,sc,id_,lane in frontier if i in wrapper}
    need(len(candidate)==20 and len(opaque)==6 and not (candidate.keys()&opaque.keys()),"second_candidate_scope")
    need(Counter(candidate.values())=={6:8,7:12} and Counter(opaque.values())=={6:6},"storage_scope")
    second_view,_,allowed=shadow_view(rows,m,first|extra)
    need(allowed==first|extra and len(allowed)==8,"combined_scope")
    second_result,residual=capture_shadow(raw,ref,targets,rows,second_view)
    second_trace,base,after,base_counts,after_counts=second_result
    need(base==b0 and base_counts==c0,"baseline_edges_exact")
    need(all(after.get(k)==v for k,v in b1.items()),"first_edges_preserved")
    new=set(after)-set(b1)
    need(new<=candidate.keys() and not(set(after)&opaque.keys()),"second_new_edge_scope")
    remaining={(id_,lane):(i,sc) for i,sc,id_,lane in residual}
    expected_remaining=(candidate.keys()|opaque.keys())-new
    # Counts only: distinguish a still-opaque call from a newly exposed
    # non-call boundary. Diagnostic does not weaken any acceptance check.
    missing=set(expected_remaining)-set(remaining)
    unexpected=set(remaining)-set(expected_remaining)
    diagnostic=dict(status="SECOND_SHADOW_PRE_GATE_DIAGNOSTIC",
                    previous_edges=len(b1),second_edges=len(after),
                    new_edges=len(new),candidate_new_edges=len(new&candidate.keys()),
                    outside_candidate_new_edges=len(new-candidate.keys()),
                    previous_edges_preserved=all(after.get(k)==v for k,v in b1.items()),
                    expected_call_residual=len(expected_remaining),
                    observed_call_residual=len(residual),distinct_call_residual=len(remaining),
                    missing_call_residual_count=len(missing),
                    missing_candidate_storage=dict(sorted(Counter(str(candidate[k]) for k in missing if k in candidate).items())),
                    missing_wrapper_count=len(missing&opaque.keys()),
                    unexpected_call_residual_count=len(unexpected),
                    opaque_wrapper_remaining=sum(k in remaining and remaining[k][0] in wrapper for k in opaque),
                    prior_memory_diagnostics=c1,second_memory_diagnostics=after_counts,
                    acceptance_passed=False)
    print("GT_REFERENCE_SWITCH_SHADOW_SECOND_PRE_GATE "+json.dumps(diagnostic,sort_keys=True))
    need(len(remaining)==len(residual) and remaining.keys()==(candidate.keys()|opaque.keys())-new,"remaining_exact")
    need(all(remaining[k][1]==sc and remaining[k][0] in wrapper for k,sc in opaque.items()),"opaque_wrapper_preserved")
    need(all(remaining[k][1]==candidate[k] for k in candidate.keys()-new),"candidate_storage_preserved")
    need(not({i for i,_ in remaining.values()}&allowed),"certified_sites_not_barriers")
    need(trace_side(raw,ref,targets)==baseline and read(p,1024*1024)==raw,"original_unchanged")
    need((len(b0),len(b1),len(b1)-len(b0))==(4,28,24),"first_edge_population")
    need(second_trace["typed_memory_edges"]==len(after) and len(after)-len(b1)==len(new),"second_edge_population")
    def counts(keys,source):
        return dict(sorted(Counter(str(source[k]) for k in keys).items()))
    unresolved=set(candidate)-new
    return dict(status="OBSERVED_REFERENCE_SWITCH_SHADOW_SECOND",selected_ordinal=12,
                frontier_run=48388787649,first_shadow_run=48386925765,
                prior_frontier_exact=True,first_shadow_exact=True,baseline_edges_exact=True,
                first_edges_preserved=True,original_replay_unchanged=True,
                first_certified_sites=6,new_certified_sites=2,total_certified_sites=8,
                first_restored_events=24,second_candidate_events=20,
                second_restored_events=len(new),second_unresolved_events=len(unresolved),
                total_restored_events=24+len(new),remaining_barrier_events=len(residual),
                remaining_sites=len({i for i,_ in remaining.values()}),
                restored_by_storage=counts(new,candidate),unresolved_by_storage=counts(unresolved,candidate),
                candidate_by_storage=counts(candidate,candidate),opaque_wrapper_sites=1,
                opaque_wrapper_events=6,opaque_wrapper_preserved=True,
                baseline_edge_count=len(b0),first_edge_count=len(b1),second_edge_count=len(after),
                baseline=baseline,first=first_trace,second=second_trace,
                original_tracer_changed=False,executable_binary_changed=False,
                call_return_edges_added=False,original_production_gate_changed=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,
                final_output_verified=False,private_names_or_payload_exported=False,
                production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except GateFailure as exc:
        code=exc.args[0]
        print("GT_REFERENCE_SWITCH_SHADOW_SECOND_FAILED gate="+(code if code in GATE_LABELS else "unclassified_gate"),file=sys.stderr)
        raise SystemExit(1) from None
    except Exception as exc:
        print("GT_REFERENCE_SWITCH_SHADOW_SECOND_FAILED upstream="+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_REFERENCE_SWITCH_SHADOW_SECOND "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
