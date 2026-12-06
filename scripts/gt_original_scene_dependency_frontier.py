"""Private bounded frontier attribution. No additional document expansion."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import yaml
from scripts.gt_original_scene_dependency_closure import (
    LABELS, DIRECT, OUTCOMES, MAX_NODES, MAX_DEPTH, bucket, closure,
    scan, inspect, parse_document, pointers, capture_pins, pairs, relative,
    fingerprint, read_json, need,
)

KINDS=("gameobject","transform","monobehaviour","mesh_renderer_filter",
       "other_supported","unsupported","stripped")
ROUTES=("component_owner","gameobject_component","transform_parent",
        "transform_child","structural_shape_or_target_unadmitted","other_local")
COMPONENTS=set(LABELS)-{1,1001}

def kind(hit):
    cls,stripped=hit
    if stripped:return 6
    b=bucket(hit)
    if b<4:return b
    return 4 if cls in LABELS else 5

def route(src,path,dst):
    """Exact serialized path and header classes, not runtime ownership."""
    if src in COMPONENTS and path and path[0]=="m_GameObject":
        return 0 if path==("m_GameObject",) and dst==1 else 4
    if src==1 and path and path[0]=="m_Component":
        return 1 if (len(path)==3 and type(path[1]) is int and path[1]>=0
                     and path[2]=="component" and dst in COMPONENTS) else 4
    if src in (4,224) and path and path[0]=="m_Father":
        return 2 if path==("m_Father",) and dst in (4,224) else 4
    if src in (4,224) and path and path[0]=="m_Children":
        return 3 if (len(path)==2 and type(path[1]) is int and path[1]>=0
                     and dst in (4,224)) else 4
    return 5

def attribute(headers,seeds,load,max_nodes=MAX_NODES,max_depth=MAX_DEPTH):
    # Use the unchanged historical closure for the authoritative count.
    # Cache only the references of documents it was already allowed to read.
    # Reconstruct the exact BFS independently, without loading frontier bodies.
    cached={}; batches=[]
    def capture(ids):
        docs=load(ids)
        need(set(docs)==ids and not (ids&set(cached)),"capture_partition")
        batches.append(set(ids))
        for local,body in docs.items():
            try:cached[local]=pointers(parse_document(body,LABELS[headers[local][0]]))
            except (ValueError,UnicodeError,yaml.YAMLError,RecursionError):cached[local]=None
        return docs
    old=closure(headers,seeds,capture,max_nodes,max_depth)
    known=set(seeds);pending=set(seeds);visited=set();origins={}
    local_counts=Counter();first_counts=Counter();out=Counter()
    missing=set();external=set();edges=Counter();depths=[];batch_i=0
    for depth in range(max_depth+1):
        batch=set(sorted(pending)[:max_nodes-len(visited)])
        if not batch:break
        expandable={i for i in batch if not headers[i][1] and headers[i][0] in LABELS}
        if expandable:
            need(batch_i<len(batches) and batches[batch_i]==expandable,"batch_replay")
            batch_i+=1
        new=set()
        for local in sorted(batch):
            cls,stripped=headers[local];visited.add(local)
            if stripped:out["stripped"]+=1;continue
            if cls not in LABELS:out["unsupported_class"]+=1;continue
            refs=cached[local]
            if refs is None:out["invalid_document"]+=1;continue
            out["parsed"]+=1
            for path,(target,g,t) in refs:
                if g is not None:
                    edges["external_type"+str(t)]+=1;external.add((target,g,t));continue
                if target==0:edges["null"]+=1;continue
                if target not in headers:
                    edges["missing"]+=1;missing.add(target);continue
                k=route(cls,path,headers[target][0])
                local_counts[k]+=1
                if target in known:edges["known"]+=1;continue
                known.add(target);new.add(target);origins[target]=k;first_counts[k]+=1
        pending=(pending-batch)|new;depths.append(len(batch))
        need(pending==known-visited,"frontier_replay")
    need(batch_i==len(batches) and set(origins)==known-set(seeds),"discovery_replay")
    need(old["visited"]==len(visited) and old["discovered"]==len(known)
         and old["frontier"]==len(pending) and old["depth_counts"]==depths
         and old["outcomes"]==[out[k] for k in OUTCOMES]
         and old["local_edges"]==sum(local_counts.values())
         and old["already_discovered_local_edges"]==edges["known"]
         and old["missing_local_edges"]==edges["missing"]
         and old["distinct_missing_local"]==len(missing)
         and old["external_edges"]==[edges["external_type2"],edges["external_type3"]]
         and old["distinct_external"]==len(external) and old["null_edges"]==edges["null"],
         "closure_replay")
    # Matrix rows are first-discovery route; columns are exact header buckets.
    matrix=[[0]*len(KINDS) for _ in ROUTES]
    for i in pending:matrix[origins[i]][kind(headers[i])]+=1
    return old,dict(local_route_counts=[local_counts[i] for i in range(len(ROUTES))],
        first_discovery_route_counts=[first_counts[i] for i in range(len(ROUTES))],
        frontier_route_kind_matrix=matrix,
        frontier_kind_counts=[sum(row[i] for row in matrix) for i in range(len(KINDS))],
        frontier_origin_counts=[sum(row) for row in matrix],
        frontier_bodies_loaded=0)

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
    old,q=attribute(headers,set(by),load)
    old["direct_other_local_partition"]=direct
    return {"prior":old,**q}

def observe(a):
    stage="prior"
    try:
        receipt=read_json(a.prior_receipt,65536);old=receipt["observed"]
        need(receipt["run"]==47615118116 and receipt["conclusion"]=="success"
             and receipt["cleanup_pass"] is True and receipt["independent_aggregate_pass"] is True
             and old["status"]=="OBSERVED_BOUNDED_ORIGINAL_SCENE_DEPENDENCY_CLOSURE"
             and old["max_nodes"]==MAX_NODES and old["max_depth"]==MAX_DEPTH
             and old["projection_authorized"] is False,"prior_receipt")
        # Compare the existing independently produced same-run closure receipt.
        need(read_json(a.replay,65536)==old,"same_run_closure_replay")
        stage="pins"
        p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,p)
        stage="frontier"
        results=[]
        for rel in sorted({r["scene_rel"] for r in p["rows"]}):
            rows=[r for r in p["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel);need(fingerprint(src)==tuple(p["files"][rel]),"scene_pin")
            results.append(scene(src,rows,p["targets"],p["query"]["guid"]))
            need(fingerprint(src)==tuple(p["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,p)==pins and pairs(p["rows"],p["query"],p["targets"])==pins,"pin_replay")
        need(sorted((q["prior"] for q in results),key=lambda q:json.dumps(q,sort_keys=True))==old["scene_aggregates"],"per_scene_replay")
        return dict(status="OBSERVED_BOUNDED_ORIGINAL_FRONTIER_ATTRIBUTION",
            scene_count=3,reference_rows=9,max_nodes=MAX_NODES,max_depth=MAX_DEPTH,
            route_columns=list(ROUTES),kind_columns=list(KINDS),
            scene_aggregates=sorted(results,key=lambda q:json.dumps(q,sort_keys=True)),
            exact_prior_aggregate_replayed=True,original_export_unchanged=True,
            external_resolution_verified=False,projection_authorized=False,
            script_callback_safety_verified=False,original_scene_loaded=False,
            semantic_binding_verified=False,dispatch_executed=False,
            production=False,device=False,XAPK=False)
    except Exception:
        return dict(status="INCONCLUSIVE_BOUNDED_ORIGINAL_FRONTIER_ATTRIBUTION",
            failure_stage=stage,projection_authorized=False,original_scene_loaded=False,
            production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","replay","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    q=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_ORIGINAL_SCENE_DEPENDENCY_FRONTIER "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2

if __name__=="__main__":raise SystemExit(main())
