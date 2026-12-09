"""Private census of the exact call barriers remaining after certified shadow replay.

No additional shadow sites are admitted. The historical analyzer and reference
binary are unchanged; candidate decisions are diagnostic only.
"""
import argparse
import inspect
import json
import sys
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule, classify
from tools.gt_volumetric_unity.authored_switch_shadow_memory import shadow_view
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges
from tools.gt_volumetric_unity.original_switch_shadow_memory import observe as previous_observe, clone_trace
from tools.gt_volumetric_unity.original_pointer_call_structure import index_roots, structural_row
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly, capture_unchanged_trace
from tools.gt_volumetric_unity.compiled_reflection import reflect, members


def capture_shadow(raw,ref,targets,rows,view):
    code=same_block_memory_edges.__code__
    lines,start=inspect.getsourcelines(same_block_memory_edges)
    loc=[start+i for i,s in enumerate(lines) if 'reason="opaque_barrier_"+str(op2);break' in s]
    need(len(loc)==1,"opaque_barrier_line")
    events=[]
    def local(frame,event,arg):
        if event=="line" and frame.f_lineno==loc[0]:
            d=frame.f_locals
            if d["op2"]==57:
                need(len(d["a2"])>=3,"barrier_call")
                events.append((d["a2"][1],d["sc"],d["id_"],d["lane"]))
        return local
    def global_trace(frame,event,arg):
        if event=="call" and frame.f_code is code and frame.f_locals.get("ins") is view:
            return local
        return None
    old=sys.gettrace()
    need(old is None,"existing_trace_hook")
    try:
        sys.settrace(global_trace)
        result=clone_trace(raw,ref,targets,rows,view)
    finally:
        sys.settrace(old)
    need(result==clone_trace(raw,ref,targets,rows,view),"instrumentation_changed_result")
    need(len(events)==len(set(events)),"duplicate_events")
    return result,events


def observe(a):
    prior=json.loads(read(a.reference_shadow_prior,256*1024))
    need(prior["run"]==48386925765 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"],"prior_receipt")
    expected=prior["observed"]
    need((expected["restored_candidate_events"],expected["unresolved_candidate_events"],expected["opaque_wrapper_events"])==(24,20,6),"prior_population")
    historical=previous_observe(a)
    need(historical==expected,"prior_shadow_exact")
    p=a.private/"1/named.spv";raw=read(p,1024*1024);ref=reflect(p,0)
    rows=instructions(raw);m=SwitchModule(rows)
    indexed=typed_disassembly(p,rows)
    need(all(indexed.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(indexed)
    roots,chains,callers=index_roots(m,rows)
    exp,_=members(ref,True)
    targets=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(exp.items())]
    baseline,old_events=capture_unchanged_trace(raw,ref,targets)
    need(baseline==expected["baseline"] and len(old_events)==50,"baseline_exact")
    requested=set();wrapper=set()
    for i in {i for i,_,_,_ in old_events}:
        need(i in callers,"site_owner")
        owner,call=callers[i];s=structural_row(m,roots,chains,owner,call)
        (requested if s["terminators"].get("251")==1 else wrapper).add(i)
    need(len(requested)==6 and len(wrapper)==1,"site_population")
    view,_,allowed=shadow_view(rows,m,requested)
    need(allowed==requested,"certified_scope")
    result,events=capture_shadow(raw,ref,targets,rows,view)
    after,before_edges,after_edges,before_counts,after_counts=result
    need(after==expected["shadow"] and before_counts==baseline["memory_diagnostics"] and after_counts==after["memory_diagnostics"],"shadow_exact")
    old={(id_,lane):(i,sc) for i,sc,id_,lane in old_events}
    frontier={(id_,lane):(i,sc) for i,sc,id_,lane in events}
    new=set(after_edges)-set(before_edges)
    need(len(old)==50 and len(new)==24 and new<=old.keys(),"new_edge_scope")
    need(len(events)==len(frontier)==26 and set(frontier)==set(old)-new,"frontier_exact")
    need(all(frontier[k][1]==old[k][1] for k in frontier),"storage_preserved")
    need(all(after_edges.get(k)==v for k,v in before_edges.items()),"baseline_preserved")
    current={i for i,_ in frontier.values()}
    need(not current&allowed and current<=callers.keys(),"remaining_site_scope")
    # Candidate view is classified but deliberately never scanned.
    _,decisions,potential=shadow_view(rows,m,current)
    grouped={};by_origin=Counter();by_storage=Counter();by_decision=Counter()
    same=0
    for i in current:
        owner,call=callers[i];s=structural_row(m,roots,chains,owner,call)
        c=classify(m,owner,call);o=c["observation"]
        row=dict(site_origin="historical_wrapper" if i in wrapper else "newly_exposed_site",
                 strict_switch_classification=c["classification"],
                 shadow_candidate_decision=decisions[i],potentially_certified=i in potential,
                 selector_evidence=(o or {}).get("selector_evidence","not_classified"),
                 selected_kind=(o or {}).get("selected_kind","not_classified"),
                 selected_lane_count=len((o or {}).get("selected_return_lanes") or []),
                 structure=s)
        key=json.dumps(row,sort_keys=True)
        g=grouped.setdefault(key,dict(structure=row,sites=0,events=0,same_site_events=0,events_by_storage={},events_by_prior_origin={}))
        g["sites"]+=1
        stor=Counter();orig=Counter()
        for k,(current_id,sc) in frontier.items():
            if current_id!=i:continue
            previous,previous_sc=old[k]
            kind="prior_switch_candidate" if previous in requested else "prior_wrapper"
            need(previous in requested or previous in wrapper,"prior_origin")
            stor[str(sc)]+=1;orig[kind]+=1
            if previous==current_id:g["same_site_events"]+=1;same+=1
        n=sum(stor.values());g["events"]+=n
        g["events_by_storage"]=dict(Counter(g["events_by_storage"])+stor)
        g["events_by_prior_origin"]=dict(Counter(g["events_by_prior_origin"])+orig)
        by_origin.update(orig);by_storage.update(stor);by_decision[decisions[i]]+=n
    groups=[grouped[k] for k in sorted(grouped)]
    need(sum(x["sites"] for x in groups)==len(current) and sum(x["events"] for x in groups)==26,"group_population")
    need(by_origin=={"prior_switch_candidate":20,"prior_wrapper":6} and by_storage=={"6":14,"7":12},"frontier_population")
    admitted=sum(g["events"] for g in groups if g["structure"]["potentially_certified"])
    need(0<=admitted<=26 and read(p,1024*1024)==raw,"candidate_scope")
    return dict(status="OBSERVED_REFERENCE_SWITCH_SHADOW_FRONTIER",selected_ordinal=12,
                prior_reference_shadow_run=48386925765,prior_shadow_exact=True,
                baseline_exact=True,shadow_exact=True,frontier_exact=True,
                original_certified_sites=6,restored_events=24,remaining_events=26,
                remaining_sites=len(current),newly_exposed_sites=len(current-wrapper),
                same_site_events=same,changed_site_events=26-same,
                potential_certified_sites=len(potential),potential_certified_events=admitted,
                unadmitted_remaining_events=26-admitted,groups=groups,
                events_by_storage=dict(by_storage),events_by_prior_origin=dict(by_origin),
                events_by_candidate_decision=dict(by_decision),additional_sites_applied=False,
                original_tracer_changed=False,executable_binary_changed=False,
                call_return_edges_added=False,original_production_gate_changed=False,
                negative_nonuse_proven=False,numeric_equivalence_verified=False,
                final_output_verified=False,private_names_or_payload_exported=False,
                production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except Exception as exc:
        print("GT_REFERENCE_SWITCH_SHADOW_FRONTIER_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_REFERENCE_SWITCH_SHADOW_FRONTIER "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
