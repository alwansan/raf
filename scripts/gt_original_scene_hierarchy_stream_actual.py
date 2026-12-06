"""Original Transform frontier audit: bounded selected bodies, one streaming pass.

The previously accepted original aggregate is reauthenticated, the same-run
nonchild/sample pipeline is compared exactly, and no scene is loaded or modified.
Only fixed aggregate counts leave the private runner.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import (
    reconstruct,scan,inspect,DIRECT,bucket,sort_rows,capture_pins,pairs,relative,
    fingerprint,read_json,need,uncovered_parent_pairs,safe_code,
)
from scripts.gt_original_scene_hierarchy_stream import audit_stream,MAX_STREAM_PAIRS
from scripts.gt_original_scene_hierarchy_reciprocity import OUTCOMES
from scripts.gt_original_scene_consumer_admission import LIMIT

def scene(path,rows,targets,script_guid,prior_rows):
    by=defaultdict(list)
    for r in rows:by[r["scene_local_id"]].append(r)
    guids=set(targets);headers,docs=scan(path,set(by),guids);direct=[0]*len(DIRECT)
    for local,body in docs.items():
        need(headers[local]==(114,False),"consumer_identity")
        _,links,_=inspect(body,local,by[local],guids,script_guid)
        for target,cat in links:
            if cat=="other_local":direct[bucket(headers.get(target))]+=1
    def load(ids):
        h,d=scan(path,ids,guids);need(h==headers,"header_replay");return d
    prior,frontier,candidates,selected,other=reconstruct(headers,set(by),load)
    prior["direct_other_local_partition"]=direct
    replay={"prior":prior,**frontier}
    matches=[r for r in prior_rows if r["frontier_replay"]==replay]
    need(len(matches)==1,"prior_frontier")
    old=matches[0]
    gap=uncovered_parent_pairs(candidates,selected)
    sample=selected+gap
    need(len(sample)==len(set(sample)) and len({p for p,_ in sample})==old["candidate_parents"],"sample_partition")
    need((len(candidates),len({p for p,_ in candidates}),len(selected),len(gap),len(candidates)-len(sample))==
         (old["candidate_pairs"],old["candidate_parents"],old["prior_sample_pairs"],old["new_gap_pairs"],old["untested_child_pairs"]),"prior_population")
    need(old["new_gap_outcomes"]==[0]*7+[len(gap)],"prior_population")
    r=audit_stream(path,candidates,headers,guids,sample_pairs=sample)
    need(r["sample_outcomes"]==[0]*7+[len(sample)],"sample_partition")
    need(r["pairs"]==old["candidate_pairs"] and r["remaining_pairs"]==old["untested_child_pairs"],"prior_population")
    return dict(frontier_replay=replay,stream=r)

def observe(a):
    stage="prior"
    try:
        p=read_json(a.prior_receipt,65536);old=p["observed"]
        need(p["run"]==47630846536 and p["conclusion"]=="success" and
             p["independent_aggregate_pass"] is True and p["cleanup_pass"] is True and
             p["authored_controls_passed"]==41 and read_json(a.replay,65536)==old,"prior_frontier")
        t=p["totals"]
        need((t["child_candidate_pairs"],t["child_sample_pairs_proven"],t["child_candidate_parents_represented"],
              t["untested_child_pairs"],t["unavailable_endpoint_documents"],t["retained_unadmitted"])==
              (6430,73,57,6357,1,8),"prior_population")
        stage="controls"
        c=read_json(a.controls_receipt,65536)
        need(c["run"]==47633542674 and c["conclusion"]=="success" and
             c["controls_passed"]==19 and c["synthetic_scaling_pairs_verified"]==1000 and
             c["source_free_verified"] is True,"prior_population")
        stage="pins"
        q=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,q)
        stage="stream"
        results=[]
        for rel in sorted({r["scene_rel"] for r in q["rows"]}):
            rows=[r for r in q["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel)
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_pin")
            results.append(scene(src,rows,q["targets"],q["query"]["guid"],old["scene_aggregates"]))
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,q)==pins and pairs(q["rows"],q["query"],q["targets"])==pins,"pin_replay")
        need(len(results)==3 and sort_rows([r["frontier_replay"] for r in results])==
             sort_rows([r["frontier_replay"] for r in old["scene_aggregates"]]),"prior_frontier")
        streams=[r["stream"] for r in results]
        total=[sum(r["outcomes"][i] for r in streams) for i in range(8)]
        sample=[sum(r["sample_outcomes"][i] for r in streams) for i in range(8)]
        remaining=[sum(r["remaining_outcomes"][i] for r in streams) for i in range(8)]
        need(sum(total)==6430 and sample==[0]*7+[73] and sum(remaining)==6357
             and total==[x+y for x,y in zip(sample,remaining)],"sample_partition")
        return dict(status="OBSERVED_ORIGINAL_FULL_EXPLICIT_TRANSFORM_FRONTIER",
            scene_count=3,max_pairs_per_scene=MAX_STREAM_PAIRS,document_byte_bound=LIMIT,
            outcome_columns=list(OUTCOMES),scene_aggregates=sort_rows(results),
            totals=dict(candidate_pairs=6430,candidate_parents=57,sample_pairs=73,
                        remaining_pairs=6357,outcomes=total,sample_outcomes=sample,
                        remaining_outcomes=remaining,retained_nonchild_unavailable=1,retained_unadmitted=8),
            exact_prior_nonchild_aggregate_replayed=True,original_export_unchanged=True,
            explicit_transform_frontier_classified=True,
            all_explicit_transform_pairs_reciprocal=total==[0]*7+[6430],
            whole_frontier_verified=False,projection_authorized=False,script_callback_safety_verified=False,
            original_scene_loaded=False,external_resolution_verified=False,semantic_binding_verified=False,
            dispatch_executed=False,production=False,device=False,XAPK=False)
    except Exception as e:
        code=safe_code(e)
        # Stream-specific failures also use a fixed allowlist; no private values.
        allow={"stream_bound","stream_pair_shape","stream_pair_duplicate","stream_sample",
               "stream_args","stream_duplicate_body","stream_header_replay","stream_header",
               "stream_endpoint_partition","stream_outcome_partition"}
        if isinstance(e,ValueError) and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allow:
            code=e.args[0]
        return dict(status="INCONCLUSIVE_ORIGINAL_FULL_EXPLICIT_TRANSFORM_FRONTIER",
                    failure_stage=stage,failure_code=code,projection_authorized=False,
                    original_scene_loaded=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","controls-receipt","replay","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    q=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_G4_ORIGINAL_FULL_EXPLICIT_TRANSFORM_FRONTIER "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2

if __name__=="__main__":raise SystemExit(main())
