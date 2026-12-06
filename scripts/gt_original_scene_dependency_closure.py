"""Bounded read-only local closure; no projection or external resolution."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import yaml
from scripts.gt_original_scene_consumer_admission import (
    scan, inspect, parse_document, pointers, observe as prior_observe,
    capture_pins, pairs, relative, fingerprint, read_json, need,
)

LABELS={1:"GameObject",4:"Transform",224:"RectTransform",114:"MonoBehaviour",
        23:"MeshRenderer",33:"MeshFilter",137:"SkinnedMeshRenderer",
        20:"Camera",108:"Light",65:"BoxCollider",135:"SphereCollider",
        136:"CapsuleCollider",64:"MeshCollider",54:"Rigidbody",81:"AudioListener",
        82:"AudioSource",95:"Animator",212:"SpriteRenderer",198:"ParticleSystem",
        199:"ParticleSystemRenderer",120:"LineRenderer",96:"TrailRenderer",
        1001:"PrefabInstance"}
DIRECT=("gameobject","transform","monobehaviour","mesh_renderer_filter",
        "other","stripped","missing")
OUTCOMES=("parsed","stripped","unsupported_class","invalid_document")
MAX_NODES=64
MAX_DEPTH=3

def bucket(hit):
    if hit is None:return 6
    cls,stripped=hit
    if stripped:return 5
    if cls==1:return 0
    if cls in (4,224):return 1
    if cls==114:return 2
    if cls in (23,33,137):return 3
    return 4

def closure(headers,seeds,load,max_nodes=MAX_NODES,max_depth=MAX_DEPTH):
    need(type(max_nodes) is int and 1<=max_nodes<=MAX_NODES and
         type(max_depth) is int and 0<=max_depth<=MAX_DEPTH and
         0<len(seeds)<=max_nodes and set(seeds)<=set(headers),"closure_args")
    known=set(seeds);visited=set();missing=set();external=set()
    pending=set(seeds);out=Counter();edges=Counter();depths=[]
    for depth in range(max_depth+1):
        batch=set(sorted(pending)[:max_nodes-len(visited)])
        if not batch:break
        need(not batch&visited and batch<=set(headers),"batch")
        expandable={k for k in batch if not headers[k][1] and headers[k][0] in LABELS}
        docs=load(expandable) if expandable else {}
        need(set(docs)==expandable,"load_partition")
        next_ids=set()
        for local in sorted(batch):
            cls,stripped=headers[local];visited.add(local)
            if stripped:out["stripped"]+=1;continue
            if cls not in LABELS:out["unsupported_class"]+=1;continue
            try:
                refs=pointers(parse_document(docs[local],LABELS[cls]))
            except (ValueError,UnicodeError,yaml.YAMLError,RecursionError):
                out["invalid_document"]+=1;continue
            out["parsed"]+=1
            for _,(file,g,t) in refs:
                if g is not None:
                    edges["external_type"+str(t)]+=1;external.add((file,g,t));continue
                if file==0:edges["null"]+=1;continue
                if file not in headers:
                    edges["missing"]+=1;missing.add(file);continue
                edges["local"]+=1
                if file in known:edges["known_local"]+=1
                else:known.add(file);next_ids.add(file)
        depths.append(len(batch))
        # Retain every unvisited discovered node, including cap overflow.
        pending=(pending-batch)|next_ids
        need(pending==known-visited,"frontier_partition")
    return dict(seeds=len(seeds),visited=len(visited),discovered=len(known),
        frontier=len(known-visited),depth_counts=depths,
        outcomes=[out[k] for k in OUTCOMES],
        local_edges=edges["local"],already_discovered_local_edges=edges["known_local"],
        missing_local_edges=edges["missing"],distinct_missing_local=len(missing),
        external_edges=[edges["external_type2"],edges["external_type3"]],
        distinct_external=len(external),null_edges=edges["null"],
        local_closure_complete=not (known-visited or missing or out["stripped"] or
            out["unsupported_class"] or out["invalid_document"]))

def census_scene(path,rows,targets,script_guid):
    by=defaultdict(list)
    for r in rows:by[r["scene_local_id"]].append(r)
    guids=set(targets);headers,docs=scan(path,set(by),guids)
    direct=[0]*len(DIRECT)
    for local,body in docs.items():
        need(headers[local]==(114,False),"consumer_identity")
        _,links,_=inspect(body,local,by[local],guids,script_guid)
        for target,cat in links:
            if cat=="other_local":direct[bucket(headers.get(target))]+=1
    def load(ids):
        h,d=scan(path,ids,guids);need(h==headers,"header_replay");return d
    q=closure(headers,set(by),load)
    q["direct_other_local_partition"]=direct
    return q

def observe(a,prior_path):
    stage="prior"
    try:
        old=read_json(prior_path,65536)
        need(old["run"]==47611978951 and old["conclusion"]=="success" and old["cleanup_pass"] is True,"prior")
        replay=prior_observe(a)
        need(replay==old["observed"],"exact_admission_replay")
        stage="pins"
        p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,p)
        stage="closure"
        results=[]
        for rel in sorted({r["scene_rel"] for r in p["rows"]}):
            rows=[r for r in p["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel);need(fingerprint(src)==tuple(p["files"][rel]),"scene_pin")
            results.append(census_scene(src,rows,p["targets"],p["query"]["guid"]))
            need(fingerprint(src)==tuple(p["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,p)==pins and pairs(p["rows"],p["query"],p["targets"])==pins,"pin_replay")
        need(len(results)==3 and sorted(sum(q["direct_other_local_partition"]) for q in results)==[13,28,29],"direct_replay")
        return dict(status="OBSERVED_BOUNDED_ORIGINAL_SCENE_DEPENDENCY_CLOSURE",
            scene_count=3,reference_rows=9,max_nodes=MAX_NODES,max_depth=MAX_DEPTH,
            direct_columns=list(DIRECT),outcome_columns=list(OUTCOMES),
            scene_aggregates=sorted(results,key=lambda q:json.dumps(q,sort_keys=True)),
            exact_prior_admission_replay=True,original_export_unchanged=True,
            external_resolution_verified=False,projection_authorized=False,script_callback_safety_verified=False,
            original_scene_loaded=False,semantic_binding_verified=False,dispatch_executed=False,
            production=False,device=False,XAPK=False)
    except Exception:
        return dict(status="INCONCLUSIVE_BOUNDED_ORIGINAL_SCENE_DEPENDENCY_CLOSURE",failure_stage=stage,
            projection_authorized=False,original_scene_loaded=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    q=observe(a,a.prior_receipt)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_ORIGINAL_SCENE_DEPENDENCY_CLOSURE "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
