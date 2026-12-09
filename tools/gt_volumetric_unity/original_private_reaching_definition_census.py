"""Bounded census of the eight original Private terminal lanes.

Add only the two newly exposed sites already classified by the exact prior
frontier diagnostic. No executable bytes, original tracer or call-return
edges change. All original reference identities remain private.
"""
import argparse
import json
import inspect
import sys
import subprocess
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.audit import read
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.authored_switch_shadow_memory import shadow_view
from tools.gt_volumetric_unity.original_switch_shadow_memory import clone_trace
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges
from tools.gt_volumetric_unity.original_switch_shadow_frontier import observe as previous_observe, capture_shadow
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, structural_row
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly, capture_unchanged_trace
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side
from tools.gt_volumetric_unity.compiled_reflection import reflect, members
from tools.gt_volumetric_unity.authored_private_reaching_definition import classify


# These are fixed source-authored labels, never exception messages from inputs.
GATE_LABELS=["frontier_receipt","prior_population","frontier_exact_replay","typed_index","baseline_exact","first_sites","first_scope","first_exact","second_sites","second_candidate_scope","storage_scope","combined_scope","baseline_edges_exact","first_edges_preserved","second_new_edge_scope","remaining_exact","opaque_wrapper_preserved","candidate_storage_preserved","certified_sites_not_barriers","original_unchanged","first_edge_population","second_edge_population","output","terminal_hook","terminal_unique","terminal_identity","terminal_counts","terminal_partition","terminal_transition","terminal_wrapper","observed_failed_gate","actual_receipt","actual_replay","authored_receipt","validated_original","classifier_domain","classifier_result","lane_scope","census_partition"]

class GateFailure(Exception):
    pass

def need(ok,code):
    if not ok:
        raise GateFailure(code if code in GATE_LABELS else "unclassified_gate")


def terminal_capture(raw,ref,targets,rows,view):
    """Record final per-lane reason, not just intermediate call events.
    Private lane identities never leave observe(). No tracer mutation.
    """
    lines,start=inspect.getsourcelines(same_block_memory_edges)
    loc=[start+i for i,s in enumerate(lines) if 'if not admitted:bump(reason);' in s]
    need(len(loc)==1,"terminal_hook")
    terminals={}
    def local(frame,event,arg):
        if event=="line" and frame.f_lineno==loc[0]:
            d=frame.f_locals
            if not d["admitted"]:
                key=(d["id_"],d["lane"])
                need(key not in terminals,"terminal_unique")
                terminals[key]=(d["sc"],d["reason"])
        return local
    def global_trace(frame,event,arg):
        if event=="call" and frame.f_code is same_block_memory_edges.__code__ and frame.f_locals.get("ins") is view:
            return local
        return None
    old=sys.gettrace()
    need(old is None,"terminal_hook")
    try:
        sys.settrace(global_trace)
        result=clone_trace(raw,ref,targets,rows,view)
    finally:
        sys.settrace(old)
    plain,events=capture_shadow(raw,ref,targets,rows,view)
    need(result==plain,"terminal_identity")
    reason_counts=Counter(reason for _,reason in terminals.values())
    sc_reason=Counter("storage_"+str(sc)+"_"+reason for sc,reason in terminals.values())
    counts=result[4]
    need(all(counts.get(k)==n for k,n in reason_counts.items()) and all(counts.get(k)==n for k,n in sc_reason.items()),"terminal_counts")
    return result,events,terminals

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
    second_result,residual,terminals=terminal_capture(raw,ref,targets,rows,second_view)
    second_trace,base,after,base_counts,after_counts=second_result
    need(base==b0 and base_counts==c0,"baseline_edges_exact")
    need(all(after.get(k)==v for k,v in b1.items()),"first_edges_preserved")
    new=set(after)-set(b1)
    need(new<=candidate.keys() and not(set(after)&opaque.keys()),"second_new_edge_scope")
    remaining={(id_,lane):(i,sc) for i,sc,id_,lane in residual}
    expected_remaining=(candidate.keys()|opaque.keys())-new
    # The old gate failed because call barriers are not all terminal reasons.
    # Keep its failure explicit, and prove a separate exhaustive partition.
    need(len(remaining)==len(residual),"terminal_partition")
    missing=expected_remaining-set(remaining)
    need(not (set(remaining)-expected_remaining) and set(remaining)==opaque.keys(),"terminal_wrapper")
    need(len(new)==12 and len(after)==40 and Counter(candidate[k] for k in new)=={7:12},"terminal_partition")
    need(len(missing)==8 and missing==candidate.keys()-new and Counter(candidate[k] for k in missing)=={6:8},"terminal_partition")
    need(all(remaining[k][1]==sc and remaining[k][0] in wrapper and terminals.get(k)==(sc,"opaque_barrier_57") for k,sc in opaque.items()),"terminal_wrapper")
    need(all(terminals.get(k)==(6,"no_prior_same_block_store") for k in missing),"terminal_transition")
    need(not(set(new)&terminals.keys()) and set(new)|missing|set(remaining)==candidate.keys()|opaque.keys(),"terminal_partition")
    need(not(remaining.keys()==expected_remaining),"observed_failed_gate")
    need(c1.get("storage_6_no_prior_same_block_store")==6 and after_counts.get("storage_6_no_prior_same_block_store")==14,"terminal_counts")
    need(not({i for i,_ in remaining.values()}&allowed),"certified_sites_not_barriers")
    need(trace_side(raw,ref,targets)==baseline and read(p,1024*1024)==raw,"original_unchanged")
    need((len(b0),len(b1),len(b1)-len(b0))==(4,28,24),"first_edge_population")
    need(second_trace["typed_memory_edges"]==len(after) and len(after)-len(b1)==len(new),"second_edge_population")
    def counts(keys,source):
        return dict(sorted(Counter(str(source[k]) for k in keys).items()))
    unresolved=set(candidate)-new
    historical = dict(status="OBSERVED_REFERENCE_SWITCH_SHADOW_TERMINAL_FRONTIER",selected_ordinal=12,
                frontier_run=48388787649,first_shadow_run=48386925765,
                prior_frontier_exact=True,first_shadow_exact=True,baseline_edges_exact=True,
                first_edges_preserved=True,original_replay_unchanged=True,
                first_certified_sites=6,new_certified_sites=2,total_certified_sites=8,
                first_restored_events=24,second_candidate_events=20,
                second_restored_events=len(new),second_unresolved_events=len(unresolved),
                total_restored_events=24+len(new),remaining_barrier_events=len(residual),
                remaining_sites=len({i for i,_ in remaining.values()}),
                original_second_gate_passed=False,terminal_partition_exact=True,
                terminal_reason_by_storage={"6":{"no_prior_same_block_store":len(missing)}},
                terminal_transition_events=len(missing),unresolved_total=len(missing)+len(remaining),
                terminal_hook_identity=True,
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

    # Reconcile the exact accepted historical aggregate before classifying
    # the private lane identities already present in this local invocation.
    actual=json.loads(read(a.terminal_actual,256*1024))
    cal=json.loads(read(a.authored_actual,256*1024))
    need(actual["run"]==48398527554 and actual["conclusion"]=="success" and actual["independent_aggregate_pass"] and actual["private_cleanup_pass"],"actual_receipt")
    need(actual["observed"]==historical,"actual_replay")
    need(cal["run"]==48400657353 and cal["conclusion"]=="success" and cal["independent_aggregate_pass"],"authored_receipt")
    co=cal["observed"]
    need((co["validated_vulkan11"],co["positive_cases"],co["positive_lanes"],co["blocked_cases"],co["max_hops"])==(18,5,8,13,4) and co["prior_receipt_partition_exact"] and not co["original_read"] and not co["original_edges_admitted"],"authored_receipt")
    validation=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
    need(validation.returncode==0,"validated_original")
    allowed_decisions={"admitted_cross_block","unsupported_target","unsupported_cfg","unreachable_cfg","cycle","unsupported_store_operands","unknown_store_pointer_or_type","store_type","same_block_store","opaque_call","unsupported_instruction","entry_without_store","multiple_predecessors","non_unconditional_predecessor","hop_bound","block_bound"}
    def bounded(view,id_):
        try:
            r=classify(view,id_)
        except ValueError as exc:
            if str(exc)=="block_bound":
                r=dict(decision="block_bound",hops=0,lanes=[])
            else:
                raise
        need(r["decision"] in allowed_decisions and type(r["hops"]) is int and 0<=r["hops"]<=4,"classifier_domain")
        ls=r["lanes"]
        need(isinstance(ls,list) and all(isinstance(x,list) and len(x)==3 and all(type(y) is int for y in x) for x in ls),"classifier_result")
        if r["decision"]=="admitted_cross_block":
            need(1<=r["hops"]<=4 and 1<=len(ls)<=4 and [x[0] for x in ls]==list(range(len(ls))) and all(x[2]==x[0] for x in ls) and len({x[1] for x in ls})==1,"classifier_result")
        else:
            need(not ls,"classifier_result")
        return r
    loads={k[0] for k in missing}
    need(1<=len(loads)<=8,"lane_scope")
    raw_results={i:bounded(rows,i) for i in loads}
    # The shadow is NOT validated or executable. Its classification is a
    # hypothetical diagnostic only, separately counted; no memory edge applied.
    shadow_results={i:bounded(second_view,i) for i in loads}
    paired=Counter()
    raw_counts=Counter()
    shadow_counts=Counter()
    for id_,lane in sorted(missing):
        r=raw_results[id_]
        s=shadow_results[id_]
        for q in (r,s):
            if q["decision"]=="admitted_cross_block":
                need(lane in {x[0] for x in q["lanes"]},"lane_scope")
        raw_counts[r["decision"]]+=1
        shadow_counts[s["decision"]]+=1
        paired[(r["decision"],r["hops"],s["decision"],s["hops"])]+=1
    need(sum(raw_counts.values())==sum(shadow_counts.values())==sum(paired.values())==8,"census_partition")
    need(trace_side(raw,ref,targets)==baseline and read(p,1024*1024)==raw,"original_unchanged")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_REACHING_DEFINITION_CENSUS",selected_ordinal=12,
                terminal_actual_run=48398527554,authored_actual_run=48400657353,
                terminal_actual_exact=True,authored_calibration_authenticated=True,
                validated_original_vulkan11=True,certified_shadow_sites=8,
                terminal_lanes=8,distinct_loads=len(loads),raw_decisions=dict(sorted(raw_counts.items())),
                shadow_hypothetical_decisions=dict(sorted(shadow_counts.items())),
                paired_decisions=[dict(raw_decision=k[0],raw_hops=k[1],shadow_decision=k[2],shadow_hops=k[3],lanes=n) for k,n in sorted(paired.items())],
                raw_admitted_candidates=raw_counts["admitted_cross_block"],
                shadow_hypothetical_candidates=shadow_counts["admitted_cross_block"],
                baseline_edges=4,previous_shadow_edges=40,opaque_wrapper_lanes=6,
                original_second_gate_passed=False,original_replay_unchanged=True,
                shadow_validated_or_executable=False,additional_edges_applied=0,
                original_edges_admitted=False,original_tracer_changed=False,executable_binary_changed=False,
                call_return_edges_added=False,original_production_gate_changed=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior","terminal-actual","authored-actual","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except GateFailure as exc:
        code=exc.args[0]
        print("GT_ORIGINAL_PRIVATE_REACHING_DEFINITION_CENSUS_FAILED gate="+(code if code in GATE_LABELS else "unclassified_gate"),file=sys.stderr)
        raise SystemExit(1) from None
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_REACHING_DEFINITION_CENSUS_FAILED upstream="+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_REACHING_DEFINITION_CENSUS "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
