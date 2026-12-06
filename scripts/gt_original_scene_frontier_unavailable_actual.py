"""Pin previous residual receipt and count only the unavailable route1 endpoint."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import (
    reconstruct,scan,inspect,DIRECT,bucket,capture_pins,pairs,relative,
    fingerprint,read_json,need,safe_code,bounded_endpoint_scan,LIMIT,
)
from scripts.gt_original_scene_frontier_unavailable import size_census,select_missing

def observe(a):
    stage="receipts"
    try:
        p=read_json(a.prior_receipt,65536)
        old=p["observed"]
        need(p["run"]==47630846536 and p["conclusion"]=="success" and
             p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True and
             read_json(a.replay,65536)==old,"prior_frontier")
        r=read_json(a.residual_receipt,65536)
        need(r["run"]==47637911306 and r["conclusion"]=="success" and
             r["cleanup_pass"] is True and r["independent_aggregate_pass"] is True and
             r["totals"]["combined_reciprocal"]==6519 and
             r["totals"]["unresolved_frontier"]==1,"prior_population")
        prior=[x for x in old["scene_aggregates"] if x["nonchild"]["unavailable_endpoint_documents"]]
        prev=[x for x in r["observed"]["scene_aggregates"] if x["prior_nonchild_unavailable"]]
        need(len(prior)==len(prev)==1 and prior[0]["nonchild"]["unavailable_endpoint_documents"]==1 and
             prior[0]["nonchild"]["outcomes"][1][3]==1 and
             prior[0]["frontier_replay"]==prev[0]["frontier_replay"],"prior_population")
        stage="pins"
        q=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,q)
        results=[];matched=0
        stage="select"
        for rel in sorted({x["scene_rel"] for x in q["rows"]}):
            rows=[x for x in q["rows"] if x["scene_rel"]==rel]
            path=a.project/relative(rel)
            need(fingerprint(path)==tuple(q["files"][rel]),"scene_pin")
            by=defaultdict(list)
            for x in rows:by[x["scene_local_id"]].append(x)
            guids=set(q["targets"])
            headers,docs=scan(path,set(by),guids)
            direct=[0]*len(DIRECT)
            for local,body in docs.items():
                need(headers[local]==(114,False),"consumer_identity")
                _,links,_=inspect(body,local,by[local],guids,q["query"]["guid"])
                for target,cat in links:
                    if cat=="other_local":direct[bucket(headers.get(target))]+=1
            def load(ids):
                h,d=scan(path,ids,guids)
                need(h==headers,"header_replay")
                return d
            closure,frontier,candidates,selected,other=reconstruct(headers,set(by),load)
            closure["direct_other_local_partition"]=direct
            replay={"prior":closure,**frontier}
            rows_old=[x for x in old["scene_aggregates"] if x["frontier_replay"]==replay]
            need(len(rows_old)==1,"prior_frontier")
            matched+=1
            if rows_old[0]["nonchild"]["unavailable_endpoint_documents"]:
                need(rows_old[0]==prior[0],"prior_population")
                def endpoint_load(ids):
                    h,d=bounded_endpoint_scan(path,ids,guids)
                    need(h==headers,"header_replay")
                    return d
                endpoint=select_missing(other,headers,endpoint_load)
                h,census=size_census(path,{endpoint},guids)
                need(h==headers,"header_replay")
                x=census[endpoint]
                need(x["reason"] in (0,1,2),"bounded_scan_partition")
                results.append(x)
            need(fingerprint(path)==tuple(q["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(matched==3 and len(results)==1,"prior_population")
        need(capture_pins(a,q)==pins and pairs(q["rows"],q["query"],q["targets"])==pins,"pin_replay")
        return dict(status="OBSERVED_ORIGINAL_FRONTIER_UNAVAILABLE_SIZE_CENSUS",
                    scene_count=3,selected_endpoints=1,route=1,byte_limit=LIMIT,
                    reason_columns=["empty","cumulative_overflow","long_line","available"],
                    census=results[0],prior_reciprocal=6519,frontier=6520,unresolved=1,
                    original_export_unchanged=True,exact_prior_nonchild_aggregate_replayed=True,
                    full_transform_stream_repeated=False,residual_component_audit_repeated=False,
                    whole_frontier_verified=False,projection_authorized=False,
                    original_scene_loaded=False,production=False,device=False,XAPK=False)
    except Exception as e:
        return dict(status="INCONCLUSIVE_ORIGINAL_FRONTIER_UNAVAILABLE_SIZE_CENSUS",
                    failure_stage=stage,failure_code=safe_code(e),
                    projection_authorized=False,original_scene_loaded=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","residual-receipt","replay","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True)
    q=observe(a:=p.parse_args())
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_G4_ORIGINAL_FRONTIER_UNAVAILABLE_CENSUS "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
