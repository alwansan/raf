"""Read-only sample of original frontier parent/child pairs.

No scene loading, modification, dependency removal, or runtime inference.
Only fixed aggregate counts leave the private runner.
"""
import argparse
import json
from collections import Counter, defaultdict, deque
from pathlib import Path
import yaml
from scripts.gt_original_scene_dependency_frontier import (
    attribute, route, kind, KINDS, ROUTES, LABELS, DIRECT, MAX_NODES, MAX_DEPTH,
    bucket, scan, inspect, parse_document, pointers, capture_pins, pairs,
    relative, fingerprint, read_json, need,
)
from scripts.gt_original_scene_hierarchy_reciprocity import audit, MAX_PAIRS

def select_pairs(candidates,limit=MAX_PAIRS):
    need(type(limit) is int and 1<=limit<=MAX_PAIRS,"sample_bound")
    need(len(candidates)==len(set(candidates)) and
         len({c for _,c in candidates})==len(candidates),"candidate_identity")
    by=defaultdict(list)
    for parent,child in sorted(candidates):
        need(parent!=child,"candidate_self")
        by[parent].append(child)
    queues={p:deque(ids) for p,ids in by.items()}
    parents=deque(sorted(queues))
    out=[]
    while parents and len(out)<limit:
        p=parents.popleft();out.append((p,queues[p].popleft()))
        if queues[p]:parents.append(p)
    need(len(out)==min(limit,len(candidates)),"sample_partition")
    return out

def discover(headers,seeds,load,max_nodes=MAX_NODES,max_depth=MAX_DEPTH):
    cached={}
    def capture(ids):
        docs=load(ids)
        need(set(docs)==ids and not (set(cached)&ids),"capture_partition")
        for i,body in docs.items():
            try:cached[i]=pointers(parse_document(body,LABELS[headers[i][0]]))
            except (ValueError,UnicodeError,yaml.YAMLError,RecursionError):cached[i]=None
        return docs
    prior,frontier=attribute(headers,seeds,capture,max_nodes,max_depth)
    visited=set();known=set(seeds);pending=set(seeds);parents={};routes={}
    for depth in range(max_depth+1):
        batch=set(sorted(pending)[:max_nodes-len(visited)])
        if not batch:break
        new=set()
        for parent in sorted(batch):
            visited.add(parent)
            for path,(child,g,t) in cached.get(parent) or ():
                if g is not None or child==0 or child not in headers or child in known:continue
                k=route(headers[parent][0],path,headers[child][0])
                known.add(child);new.add(child);parents[child]=parent;routes[child]=k
        pending=(pending-batch)|new
        need(pending==known-visited,"frontier_partition")
    need(len(visited)==prior["visited"] and len(known)==prior["discovered"]
         and set(parents)==set(routes)==known-set(seeds),"discovery_partition")
    matrix=[[0]*len(KINDS) for _ in ROUTES]
    for i in pending:matrix[routes[i]][kind(headers[i])]+=1
    need(matrix==frontier["frontier_route_kind_matrix"],"matrix_replay")
    candidates=[(parents[c],c) for c in pending if routes[c]==3]
    need(len(candidates)==frontier["frontier_origin_counts"][3],"candidate_population")
    selected=select_pairs(candidates)
    need(all(p in visited and c in pending for p,c in selected),"sample_boundary")
    return prior,frontier,candidates,selected

def scene(path,rows,targets,script_guid):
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
    prior,frontier,candidates,selected=discover(headers,set(by),load)
    prior["direct_other_local_partition"]=direct
    need(candidates and len(selected)==MAX_PAIRS,"sample_population")
    result=audit(selected,headers,load)
    counts=Counter(headers[c][0] for _,c in selected)
    return dict(frontier_replay={"prior":prior,**frontier},
        candidate_pairs=len(candidates),candidate_parents=len({p for p,_ in candidates}),
        selected_pairs=len(selected),selected_parents=len({p for p,_ in selected}),
        selected_child_header_counts=[counts[4],counts[224]],
        untested_candidate_pairs=len(candidates)-len(selected),
        sample=result)

def sort_rows(rows):return sorted(rows,key=lambda q:json.dumps(q,sort_keys=True))

def observe(a):
    stage="prior"
    try:
        p=read_json(a.prior_receipt,65536);old=p["observed"]
        need(p["run"]==47618283395 and p["conclusion"]=="success" and
             p["independent_aggregate_pass"] is True and p["cleanup_pass"] is True and
             read_json(a.replay,65536)==old,"prior_frontier_replay")
        stage="controls"
        c=read_json(a.controls_receipt,65536)
        need(c["run"]==47619923626 and c["conclusion"]=="success" and
             c["controls_passed"]==20 and c["source_free_verified"] is True,"controls_receipt")
        stage="pins"
        q=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,q)
        stage="sample"
        results=[]
        for rel in sorted({r["scene_rel"] for r in q["rows"]}):
            rows=[r for r in q["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel)
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_pin")
            results.append(scene(src,rows,q["targets"],q["query"]["guid"]))
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,q)==pins and pairs(q["rows"],q["query"],q["targets"])==pins,"pin_replay")
        need(len(results)==3 and sort_rows([r["frontier_replay"] for r in results])==old["scene_aggregates"],"exact_frontier_replay")
        return dict(status="OBSERVED_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE",
            scene_count=3,max_pairs_per_scene=MAX_PAIRS,scene_aggregates=sort_rows(results),
            exact_prior_frontier_replayed=True,original_export_unchanged=True,
            whole_frontier_verified=False,projection_authorized=False,
            script_callback_safety_verified=False,original_scene_loaded=False,
            external_resolution_verified=False,semantic_binding_verified=False,
            dispatch_executed=False,production=False,device=False,XAPK=False)
    except Exception:
        return dict(status="INCONCLUSIVE_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE",
            failure_stage=stage,projection_authorized=False,original_scene_loaded=False,
            production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","controls-receipt","replay","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    q=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_ORIGINAL_SCENE_HIERARCHY_RECIPROCITY "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2

if __name__=="__main__":raise SystemExit(main())
