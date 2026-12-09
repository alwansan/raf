"""Reference-only switch accessor census. No original IDs or lanes exported."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule, classify
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.original_pointer_call_structure import (
    observe as previous_observe, index_roots, structural_row)
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly, capture_unchanged_trace
from tools.gt_volumetric_unity.compiled_reflection import reflect, members


def observe(a):
    prior=json.loads(read(a.structure_prior,256*1024))
    cal=json.loads(read(a.switch_prior,256*1024))
    need(prior["run"]==48374771337 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"],"structure_prior")
    need(cal["run"]==48376951031 and cal["conclusion"]=="success" and cal["independent_aggregate_pass"],"switch_prior")
    q=cal["observed"]
    need((q["valid_calls"],q["malformed_controls"],q["read_only_structure_admitted"],q["rejected"],q["selected_provenance_admitted"])==(15,5,9,6,5),"switch_calibration")
    need(not q["original_read"] and not q["original_tracer_changed"] and not q["barrier_relaxation"],"calibration_scope")
    historical=previous_observe(a)
    need(historical==prior["observed"],"prior_structure_exact")
    p=a.private/"1/named.spv";raw=read(p,1024*1024);ref=reflect(p,0)
    rows=instructions(raw);m=SwitchModule(rows)
    indexed=typed_disassembly(p,rows)
    need(all(indexed.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(indexed)
    roots,chains,callers=index_roots(m,rows)
    expected,_=members(ref,True)
    targets=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(expected.items())]
    _,events=capture_unchanged_trace(raw,ref,targets)
    need(len(events)==50 and len({i for i,_,_,_ in events})==7,"event_population")
    counts=Counter(i for i,_,_,_ in events);storage={}
    for i,sc,_,_ in events:storage.setdefault(i,Counter())[str(sc)]+=1
    grouped={};opaque_sites=opaque_events=0
    for i,n in counts.items():
        need(i in callers,"site_owner")
        owner,call=callers[i]
        s=structural_row(m,roots,chains,owner,call)
        if s["terminators"].get("251")!=1:
            opaque_sites+=1;opaque_events+=n
            continue
        need(s["blocks"] in (7,24),"switch_population")
        c=classify(m,owner,call);o=c["observation"]
        row=dict(blocks=s["blocks"],classification=c["classification"],
                 structural_uniform_reads=s["direct_memory_operations"].get("read:2:global_chain",0),
                 structural_admitted=o is not None)
        if o is not None:
            need(o["callee_memory_write_free_in_whitelist"] and o["block_count"]==s["blocks"],"admitted_structure")
            need(o["uniform_load_count"]==row["structural_uniform_reads"],"load_population")
            lanes=o["selected_return_lanes"]
            row.update(selector_evidence=o["selector_evidence"],selected_kind=o["selected_kind"],
                       selected_provenance_admitted=o["selected_return_provenance_admitted"],
                       all_switch_targets_return=o["all_switch_targets_return"],
                       case_count=o["case_count"],selected_lane_count=len(lanes or []),
                       selected_uniform_lane_count=sum(x[0]=="uniform" for x in lanes or []),
                       selected_constant_lane_count=sum(x[0]=="constant" for x in lanes or []))
            need(row["selected_uniform_lane_count"]+row["selected_constant_lane_count"]==row["selected_lane_count"],"lane_kind")
        else:
            row.update(selector_evidence="not_classified",selected_kind="not_classified",
                       selected_provenance_admitted=False,selected_lane_count=0,
                       selected_uniform_lane_count=0,selected_constant_lane_count=0)
        key=json.dumps(row,sort_keys=True)
        g=grouped.setdefault(key,dict(structure=row,sites=0,barrier_events=0,barrier_events_by_storage={}))
        g["sites"]+=1;g["barrier_events"]+=n
        g["barrier_events_by_storage"]=dict(Counter(g["barrier_events_by_storage"])+storage[i])
    groups=[grouped[k] for k in sorted(grouped)]
    need((opaque_sites,opaque_events)==(1,6),"opaque_wrapper")
    need(sum(g["sites"] for g in groups)==6 and sum(g["barrier_events"] for g in groups)==44,"switch_totals")
    by_class=Counter();by_selector=Counter();by_shape=Counter()
    for g in groups:
        s=g["structure"];n=g["barrier_events"]
        by_class[s["classification"]]+=n;by_selector[s["selector_evidence"]]+=n;by_shape[str(s["blocks"])]+=n
    need(by_shape=={"7":20,"24":24},"shape_population")
    admitted=sum(g["barrier_events"] for g in groups if g["structure"]["structural_admitted"])
    selected=sum(g["barrier_events"] for g in groups if g["structure"]["selected_provenance_admitted"])
    need(0<=selected<=admitted<=44,"admission_totals")
    return dict(status="OBSERVED_REFERENCE_SWITCH_UNIFORM_ACCESSOR",selected_ordinal=12,
                prior_structure_run=48374771337,switch_calibration_run=48376951031,
                prior_structure_exact=True,validated_reference_modules=2,
                barrier_sites=7,barrier_events=50,switch_sites=6,switch_events=44,
                opaque_wrapper_sites=opaque_sites,opaque_wrapper_events=opaque_events,
                structural_admitted_events=admitted,selected_provenance_events=selected,
                unadmitted_switch_events=44-admitted,groups=groups,
                events_by_classification=dict(by_class),events_by_selector_evidence=dict(by_selector),
                events_by_block_count=dict(by_shape),barrier_relaxation_applied=False,
                original_tracer_changed=False,original_dataflow_verified=False,
                negative_nonuse_proven=False,original_numeric_visual_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    try:o=observe(a)
    except Exception as exc:
        print("GT_REFERENCE_SWITCH_UNIFORM_ACCESSOR_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_REFERENCE_SWITCH_UNIFORM_ACCESSOR "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
