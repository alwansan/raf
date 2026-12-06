"""Audit only the eight historical structural route4 endpoints.

The fully verified Transform frontier is preserved by immutable receipt; no
repeat of its 6430-pair stream solely for this residual check. Same-run
nonchild aggregate, reconstructed first-discovery paths and original export
hashes remain mandatory. Publish only bounded, non-identifying counts.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
import yaml
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import (
    reconstruct,scan,inspect,DIRECT,bucket,sort_rows,capture_pins,pairs,relative,
    fingerprint,read_json,need,safe_code,bounded_endpoint_scan,parse_document,pointers,LABELS,
)
from scripts.gt_original_scene_frontier_residual import (
    audit_residual,MAX_RESIDUAL,FAMILIES,SHAPES,SCHEMA,OUTCOMES,
)

def scene(path,rows,targets,script_guid,old_rows,stream_rows):
    by=defaultdict(list)
    for r in rows:by[r["scene_local_id"]].append(r)
    guids=set(targets);headers,docs=scan(path,set(by),guids);direct=[0]*len(DIRECT)
    for local,body in docs.items():
        need(headers[local]==(114,False),"consumer_identity")
        _,links,_=inspect(body,local,by[local],guids,script_guid)
        for target,cat in links:
            if cat=="other_local":direct[bucket(headers.get(target))]+=1
    refs={}
    def load(ids):
        h,d=scan(path,ids,guids);need(h==headers,"header_replay")
        need(not (ids&set(refs)),"capture_partition")
        for i,b in d.items():
            try:refs[i]=pointers(parse_document(b,LABELS[headers[i][0]]))
            except (ValueError,UnicodeError,yaml.YAMLError,RecursionError):refs[i]=None
        return d
    prior,frontier,candidates,selected,other=reconstruct(headers,set(by),load)
    prior["direct_other_local_partition"]=direct
    replay={"prior":prior,**frontier}
    matches=[r for r in old_rows if r["frontier_replay"]==replay]
    streams=[r for r in stream_rows if r["frontier_replay"]==replay]
    need(len(matches)==len(streams)==1,"prior_frontier")
    old=matches[0];s=streams[0]["stream"]
    need(len(candidates)==old["candidate_pairs"]==s["pairs"] and
         s["outcomes"]==[0]*7+[len(candidates)] and
         len(selected)==old["prior_sample_pairs"],"prior_population")
    remaining=[r for r in other if r[0]==4]
    need(not any(r[0]==5 for r in other) and
         len(remaining)==old["nonchild"]["retained_unadmitted"][0],"residual_partition")
    def endpoint_load(ids):
        h,d=bounded_endpoint_scan(path,ids,guids);need(h==headers,"header_replay");return d
    residual=audit_residual(remaining,headers,refs,endpoint_load)
    need(residual["target_kind_partition"]==frontier["frontier_route_kind_matrix"][4],"residual_partition")
    return dict(frontier_replay=replay,prior_transform_pairs=len(candidates),
                prior_nonchild_reciprocal=sum(r[7] for r in old["nonchild"]["outcomes"]),
                prior_nonchild_unavailable=old["nonchild"]["unavailable_endpoint_documents"],
                residual=residual)

def observe(a):
    stage="receipts"
    try:
        p=read_json(a.prior_receipt,65536);old=p["observed"]
        s=read_json(a.stream_receipt,65536);stream=s["observed"]
        c=read_json(a.controls_receipt,65536)
        need(p["run"]==47630846536 and p["conclusion"]=="success" and
             p["independent_aggregate_pass"] is True and p["cleanup_pass"] is True and
             read_json(a.replay,65536)==old,"prior_frontier")
        need(s["run"]==47634344962 and s["conclusion"]=="success" and
             s["independent_aggregate_pass"] is True and s["cleanup_pass"] is True and
             stream["all_explicit_transform_pairs_reciprocal"] is True and
             stream["totals"]["outcomes"]==[0]*7+[6430] and
             stream["totals"]["remaining_outcomes"]==[0]*7+[6357] and
             s["totals"]["combined_classified_reciprocal"]==6511 and
             s["totals"]["combined_frontier"]==6520,"prior_population")
        need(c["run"]==47637271097 and c["conclusion"]=="success" and
             c["controls_passed"]==17 and c["source_free_verified"] is True and
             c["pinned_public_schema_control_pass"] is True,"prior_population")
        stage="pins"
        q=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,q)
        stage="audit"
        results=[]
        for rel in sorted({r["scene_rel"] for r in q["rows"]}):
            rows=[r for r in q["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel)
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_pin")
            results.append(scene(src,rows,q["targets"],q["query"]["guid"],
                                 old["scene_aggregates"],stream["scene_aggregates"]))
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,q)==pins and pairs(q["rows"],q["query"],q["targets"])==pins,"pin_replay")
        need(len(results)==3 and sort_rows([r["frontier_replay"] for r in results])==
             sort_rows([r["frontier_replay"] for r in old["scene_aggregates"]]),"prior_frontier")
        rr=[r["residual"] for r in results]
        n=sum(r["residual_pairs"] for r in rr)
        counts=[sum(r["outcomes"][i] for r in rr) for i in range(8)]
        child=sum(r["prior_transform_pairs"] for r in results)
        nonchild=sum(r["prior_nonchild_reciprocal"] for r in results)
        unavailable=sum(r["prior_nonchild_unavailable"] for r in results)
        need((n,child,nonchild,unavailable)==(8,6430,81,1) and sum(counts)==n,"residual_partition")
        total=child+nonchild+counts[7]
        return dict(status="OBSERVED_ORIGINAL_FRONTIER_RESIDUAL_COMPONENT_ADMISSION",
            scene_count=3,max_residual_pairs=MAX_RESIDUAL,
            path_family_columns=list(FAMILIES),reason_columns=list(SHAPES),
            public_schema_columns=list(SCHEMA),outcome_columns=list(OUTCOMES),
            scene_aggregates=sort_rows(results),
            totals=dict(residual_pairs=n,residual_outcomes=counts,
                        prior_transform_pairs=child,prior_nonchild_reciprocal=nonchild,
                        prior_nonchild_unavailable=unavailable,
                        combined_frontier=6520,combined_reciprocal=total,
                        unresolved_frontier=6520-total),
            exact_prior_nonchild_aggregate_replayed=True,
            prior_full_transform_receipt_authenticated=True,full_transform_stream_repeated=False,
            original_export_unchanged=True,whole_frontier_verified=False,
            projection_authorized=False,script_callback_safety_verified=False,
            original_scene_loaded=False,external_resolution_verified=False,semantic_binding_verified=False,
            dispatch_executed=False,production=False,device=False,XAPK=False)
    except Exception as e:
        code=safe_code(e)
        allowed={"residual_bound","residual_identity","residual_source","residual_first_pointer",
                 "residual_family","residual_route","residual_partition","residual_schema",
                 "residual_load_partition","residual_outcome_partition"}
        if isinstance(e,ValueError) and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allowed:code=e.args[0]
        return dict(status="INCONCLUSIVE_ORIGINAL_FRONTIER_RESIDUAL_COMPONENT_ADMISSION",
                    failure_stage=stage,failure_code=code,projection_authorized=False,
                    original_scene_loaded=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","stream-receipt","controls-receipt","replay","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    q=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_G4_ORIGINAL_FRONTIER_RESIDUAL_COMPONENT_ADMISSION "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2

if __name__=="__main__":raise SystemExit(main())
