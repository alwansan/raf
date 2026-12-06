"""Read-only, bounded original non-child frontier audit and omitted-parent sample.

Replay the existing sample population exactly. Never expand from new endpoints.
Only aggregate counts leave the private runner.
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import yaml
from scripts.gt_original_scene_hierarchy_original_audit import (
    discover, sort_rows, scan, inspect, DIRECT, bucket, capture_pins, pairs,
    relative, fingerprint, read_json, need, parse_document, pointers, LABELS,
    ROUTES, KINDS, route, kind, MAX_NODES, MAX_DEPTH,
)
from scripts.gt_original_scene_hierarchy_frontier_gap import (
    uncovered_parent_pairs, classify_nonchild, OUTCOMES, COMPONENTS,
)
from scripts.gt_original_scene_hierarchy_reciprocity import (
    audit, OUTCOMES as HIERARCHY_OUTCOMES, MAX_PAIRS, TRANSFORM_CLASSES,
)
MAX_NONCHILD=90

def reconstruct(headers,seeds,load,max_nodes=MAX_NODES,max_depth=MAX_DEPTH):
    """Independent replay of origin IDs, retaining only already admitted bodies."""
    cache={}
    def capture(ids):
        d=load(ids)
        need(set(d)==ids and not (set(cache)&ids),"capture")
        for i,b in d.items():
            try:cache[i]=pointers(parse_document(b,LABELS[headers[i][0]]))
            except (ValueError,UnicodeError,yaml.YAMLError,RecursionError):cache[i]=None
        return d
    prior,frontier,candidates,selected=discover(headers,seeds,capture,max_nodes,max_depth)
    known=set(seeds);pending=set(seeds);visited=set();origin={}
    for depth in range(max_depth+1):
        batch=set(sorted(pending)[:max_nodes-len(visited)])
        if not batch:break
        new=set()
        for src in sorted(batch):
            visited.add(src)
            for path,(dst,g,t) in cache.get(src) or ():
                if g is not None or dst==0 or dst not in headers or dst in known:continue
                known.add(dst);new.add(dst)
                origin[dst]=(route(headers[src][0],path,headers[dst][0]),src,dst)
        pending=(pending-batch)|new
        need(pending==known-visited,"partition")
    need(len(visited)==prior["visited"] and len(known)==prior["discovered"],"counts")
    need(set(origin)==known-set(seeds),"origin_partition")
    matrix=[[0]*len(KINDS) for _ in ROUTES]
    for dst in pending:
        k,src,_=origin[dst]
        need(src in visited,"source_visited")
        matrix[k][kind(headers[dst])]+=1
    need(matrix==frontier["frontier_route_kind_matrix"],"matrix")
    need(sorted((src,dst) for k,src,dst in (origin[i] for i in pending) if k==3)==sorted(candidates),"child_identity")
    nonchild=sorted(origin[i] for i in pending if origin[i][0]!=3)
    need(len(nonchild)<=MAX_NONCHILD,"nonchild_bound")
    return prior,frontier,candidates,selected,nonchild

def audit_nonchild(rows,headers,load):
    need(len(rows)<=MAX_NONCHILD and len(rows)==len(set(rows))
         and len({d for _,_,d in rows})==len(rows),"nonchild_partition")
    need(all(k in (0,1,2,4,5) and type(s) is int and type(d) is int and s!=0 and d!=0 and s!=d
             for k,s,d in rows),"nonchild_shape")
    outcomes=[[0]*8 for _ in range(3)]
    retained=[0,0];loaded=set();batches=[]
    admitted=[]
    for k,s,d in sorted(rows):
        if k in (4,5):retained[k-4]+=1
        else:admitted.append((k,s,d))
    for offset in range(0,len(admitted),MAX_PAIRS):
        batch=admitted[offset:offset+MAX_PAIRS];batches.append(len(batch))
        wanted=set()
        for k,s,d in batch:
            if s not in headers or d not in headers or headers[s][1] or headers[d][1]:continue
            a,b=headers[s][0],headers[d][0]
            ok=(a in COMPONENTS and b==1) if k==0 else ((a==1 and b in COMPONENTS) if k==1 else (a in TRANSFORM_CLASSES and b in TRANSFORM_CLASSES))
            if ok:wanted.update((s,d))
        docs=load(wanted) if wanted else {}
        need(set(docs)==wanted,"batch_load_partition")
        loaded.update(wanted)
        for k,s,d in batch:
            label,i=classify_nonchild(k,s,d,headers,docs)
            need(label==("hierarchy" if k==2 else "ownership") and type(i) is int and 0<=i<8,"classification")
            outcomes[k][i]+=1
    return dict(route_counts=[sum(r) for r in outcomes],outcomes=outcomes,
                retained_unadmitted=retained,batch_sizes=batches,
                distinct_endpoint_documents_loaded=len(loaded))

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
    prior,frontier,candidates,selected,other=reconstruct(headers,set(by),load)
    prior["direct_other_local_partition"]=direct
    gap=uncovered_parent_pairs(candidates,selected)
    g=audit(gap,headers,load) if gap else None
    nc=audit_nonchild(other,headers,load)
    need(nc["route_counts"]==frontier["frontier_origin_counts"][:3] and
         nc["retained_unadmitted"]==frontier["frontier_origin_counts"][4:],"route_partition")
    return dict(frontier_replay={"prior":prior,**frontier},
                candidate_pairs=len(candidates),candidate_parents=len({p for p,_ in candidates}),
                prior_sample_pairs=len(selected),prior_sample_parents=len({p for p,_ in selected}),
                new_gap_pairs=len(gap),new_gap_outcomes=g["outcomes"] if g else [0]*8,
                new_gap_endpoint_documents_loaded=g["distinct_documents_loaded"] if g else 0,
                untested_child_pairs=len(candidates)-len(selected)-len(gap),
                nonchild=nc)

def observe(a):
    stage="prior"
    try:
        p=read_json(a.prior_receipt,65536);old=p["observed"]
        need(p["run"]==47620687331 and p["conclusion"]=="success" and
             p["independent_aggregate_pass"] is True and p["cleanup_pass"] is True and
             p["totals"]["outcomes"]==[0]*7+[72] and read_json(a.replay,65536)==old,"prior_sample")
        stage="controls"
        c=read_json(a.controls_receipt,65536)
        need(c["run"]==47627371281 and c["conclusion"]=="success" and
             c["controls_passed"]==20 and c["source_free_verified"] is True,"controls")
        stage="pins"
        q=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
        pins=capture_pins(a,q)
        stage="audit"
        results=[]
        for rel in sorted({r["scene_rel"] for r in q["rows"]}):
            rows=[r for r in q["rows"] if r["scene_rel"]==rel]
            src=a.project/relative(rel)
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_pin")
            results.append(scene(src,rows,q["targets"],q["query"]["guid"]))
            need(fingerprint(src)==tuple(q["files"][rel]),"scene_rehash")
        stage="final_pins"
        need(capture_pins(a,q)==pins and pairs(q["rows"],q["query"],q["targets"])==pins,"pin_replay")
        need(len(results)==3,"scene_count")
        for r in results:
            matches=[x for x in old["scene_aggregates"] if x["frontier_replay"]==r["frontier_replay"]]
            need(len(matches)==1,"prior_frontier")
            x=matches[0]
            need((r["candidate_pairs"],r["candidate_parents"],r["prior_sample_pairs"],r["prior_sample_parents"])==
                 (x["candidate_pairs"],x["candidate_parents"],x["selected_pairs"],x["selected_parents"]),"prior_population")
        return dict(status="OBSERVED_BOUNDED_ORIGINAL_NONCHILD_AND_PARENT_GAP",
            scene_count=3,max_batch_pairs=MAX_PAIRS,
            ownership_outcome_columns=list(OUTCOMES),hierarchy_outcome_columns=list(HIERARCHY_OUTCOMES),
            scene_aggregates=sort_rows(results),exact_prior_sample_replayed=True,original_export_unchanged=True,
            whole_frontier_verified=False,projection_authorized=False,script_callback_safety_verified=False,
            original_scene_loaded=False,external_resolution_verified=False,semantic_binding_verified=False,
            dispatch_executed=False,production=False,device=False,XAPK=False)
    except Exception:
        return dict(status="INCONCLUSIVE_BOUNDED_ORIGINAL_NONCHILD_AND_PARENT_GAP",failure_stage=stage,
                    projection_authorized=False,original_scene_loaded=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","trace","script-result","prior-receipt","controls-receipt","replay","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    q=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
    print("GT_G4_ORIGINAL_NONCHILD_AND_PARENT_GAP "+json.dumps(q,sort_keys=True))
    return 0 if q["status"].startswith("OBSERVED_") else 2

if __name__=="__main__":raise SystemExit(main())
