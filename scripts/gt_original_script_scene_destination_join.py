"""Private same-export join from 9 original scene rows to staged compiled script.
No scene load, compute dispatch, identifiers or original asset bytes are published.
"""
import argparse,json,re
from collections import Counter
from pathlib import Path,PurePosixPath
from scripts.gt_full_nonfft_consumer_census import fingerprint,safe,text_file
from scripts.gt_full_nonfft_scene_documents import scene_rows,header_census
from scripts.gt_full_nonfft_scene_script_lineage import script_rows,lineage_index
from scripts.gt_original_script_base_forward import read_json,need
from scripts.gt_original_script_base_forward_surgical_trial import verify as verify_trial
from scripts.gt_original_script_editor_projection import assembly_name
PRIOR=Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-constructor-suffix-actual-47595139469.json")
def relative(s):
    need(type(s) is str and 0<len(s)<=1024 and not PurePosixPath(s).is_absolute() and
         ".." not in PurePosixPath(s).parts and "\\" not in s and s.startswith("Assets/"),"join_path")
    return s
def key(r):
    return (r["scene_rel"],r["scene_local_id"],r["field"],tuple(r["field_path"]),r["target_guid"],tuple(r["script_pointer"]))
def pairs(rows,query,targets):
    need(type(rows) is list and len(rows)==9 and len({key(r) for r in rows})==9,"join_rows")
    need(len({relative(r["scene_rel"]) for r in rows})==3 and all(n==3 for n in Counter(r["scene_rel"] for r in rows).values()),"join_scenes")
    need(all(type(r["scene_local_id"]) is int and r["scene_local_id"]!=0 and r["field_shape"]=="direct" and tuple(r["field_path"])==("MonoBehaviour",r["field"]) for r in rows),"join_fields")
    need(type(query["fields"]) is list and len(query["fields"])==9 and Counter(query["fields"])==Counter(r["field"] for r in rows),"join_query_fields")
    need(re.fullmatch(r"[0-9a-f]{32}",query["guid"]) is not None and int(query["guid"],16)!=0,"join_guid")
    need(all(tuple(r["script_pointer"])==(query["guid"],11500000,3) for r in rows),"join_script_tuple")
    need(type(targets) is dict and len(targets)==7 and len(set(targets.values()))==7,"join_target_population")
    need(all(re.fullmatch(r"[0-9a-f]{32}",g) and int(g,16)!=0 and relative(p).endswith(".asset") for g,p in targets.items()),"join_target_shape")
    need(len({r["target_guid"] for r in rows})==1 and all(r["target_guid"] in targets for r in rows),"join_target")
    return sorted(key(r) for r in rows)
def prior():
    q=read_json(PRIOR)
    need(q["run"]==47595139469 and q["conclusion"]=="success" and q["csharp_controls_passed"]==12 and q["schema_controls_passed"]==7,"join_prior")
    o=q["observed"]
    need(o["strict_prefix_replayed"] is True and o["exact_prefix_and_base_call_sites"]==2 and o["suffix_outcome_counts"]==[0,0,0,0,0,2] and o["same_run_loaded_assembly_pin_verified"] is True and o["whole_method_equivalence_verified"] is False,"join_prior_suffix")
    return o
def selftest():
    from copy import deepcopy
    from unittest import TestCase
    t=TestCase();g="a"*32;gs=[str(i)*32 for i in range(1,8)]
    targets={x:"Assets/Compute/c"+str(i)+".asset" for i,x in enumerate(gs)}
    rows=[dict(scene_rel="Assets/Scene"+str(i//3)+".unity",scene_local_id=i+1,field="f"+str(i%3),field_path=["MonoBehaviour","f"+str(i%3)],target_guid=gs[0],script_pointer=[g,11500000,3],field_shape="direct") for i in range(9)]
    q=dict(guid=g,fields=[r["field"] for r in rows])
    pairs(rows,q,targets)
    for field,value in (("script_pointer",[g,11500001,3]),("script_pointer",[g,11500000,2]),("target_guid",gs[1]),("field_shape","nested"),("scene_rel","../scene.unity"),("scene_local_id",True),("field_path",["MonoBehaviour","other"])):
        bad=deepcopy(rows);bad[0][field]=value
        with t.assertRaises(ValueError):pairs(bad,q,targets)
    with t.assertRaises(ValueError):pairs(rows[:-1]+rows[:1],q,targets)
    with t.assertRaises(ValueError):pairs(rows,dict(q,fields=q["fields"][:-1]+["other"]),targets)
    with t.assertRaises(ValueError):pairs(rows,q,{**targets,gs[0]:targets[gs[1]]})
    prior()
    print("GT_SCRIPT_SCENE_DESTINATION_JOIN_CONTROLS_PASS=11")
def pin(project,before,rel):
    relative(rel);p=project/rel;need(rel in before[0] and fingerprint(p)==before[0][rel],"join_export_pin")
    return list(before[0][rel])
def capture(a,rows,resolved,metadata,targets,before,trace,receipt):
    # Called only after the authenticated original-source roundtrip and projection.
    need(receipt["tools_full_exact_named_pointer_rows"]==9 and receipt["tools_full_phase_counts"]==[0]*11+[9] and
         receipt["original_consumer_join_categories"]==[0,0,0,0,9] and receipt["original_consumer_named_field_categories"]==[9,0,0,0,0],"join_source_replay")
    q=read_json(a.private/"query.json");state=read_json(a.private/"stage-state.json",16*1024*1024)
    need(q["runId"]==state["run"]==a.run and fingerprint(a.private/"query.json")==tuple(state["query_pin"]),"join_query_pin")
    need(q["assembly"]==assembly_name(metadata[0]) and q["fullName"]==((metadata[1]+".") if metadata[1] else "")+metadata[2],"join_source_type")
    need(sorted(key(r) for r in resolved)==pairs(rows,q,targets),"join_resolved_rows")
    need(len({(r["source_owner"],r["source_path_id"]) for r in resolved})==1,"join_original_script_source")
    ix=lineage_index(trace)
    for guid in {r["target_guid"] for r in rows}:
        hits=ix.get((guid,7200000,2),[])
        need(len(hits)==1 and hits[0]["class_id"]==72 and hits[0]["exportable"] is True,"join_compute_trace")
    files={r["scene_rel"] for r in rows}|{q["path"],q["path"]+".meta"}|set(targets.values())|{p+".meta" for p in targets.values()}
    p=a.scratch/"gt-private-scene-destination-join.json"
    need(not p.exists(),"join_capture_exists")
    payload=dict(run=a.run,query=q,rows=rows,targets=targets,files={r:pin(a.project,before,r) for r in sorted(files)},trace_pin=list(fingerprint(a.trace)))
    with p.open("x",encoding="utf-8") as f:json.dump(payload,f,sort_keys=True)
    need(p.stat().st_size<=65536,"join_capture_bound")
def actual(a):
    old=prior()
    p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
    need(set(p)=={"run","query","rows","targets","files","trace_pin"} and p["run"]==a.run,"join_capture")
    q=p["query"];rows=p["rows"];targets=p["targets"];wanted=pairs(rows,q,targets)
    expected={r["scene_rel"] for r in rows}|{q["path"],q["path"]+".meta"}|set(targets.values())|{v+".meta" for v in targets.values()}
    need(set(p["files"])==expected and len(expected)==19,"join_files")
    for rel,v in p["files"].items():
        relative(rel);need(fingerprint(a.project/rel)==tuple(v),"join_after_pin")
    need(fingerprint(a.trace)==tuple(p["trace_pin"]),"join_trace_pin")
    baseline=read_json(a.backup/"private/query.json");trial=read_json(a.private/"query.json")
    need(baseline==q and set(trial)==set(q) and all(trial[k]==q[k] for k in q if k!="sha") and trial["sha"]!=q["sha"],"join_trial_query")
    check=verify_trial(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)
    need(check["trial_script_identity_observed"] is True and all(check["editor_flags"]) and check["editor_counts"]==[9]*4 and check["trial_code_and_meta_pins_exact"] is True,"join_editor")
    loaded=read_json(a.private/"compiled-assembly-pin.json",2048)
    need(loaded["runId"]==a.run and fingerprint(a.stage/"Library/ScriptAssemblies"/(q["assembly"]+".dll"))==(loaded["bytes"],loaded["sha256"]),"join_loaded_pin")
    suffix=read_json(a.suffix,65536)
    need(suffix==old,"join_suffix_replay")
    seen=[]
    for rel in sorted({r["scene_rel"] for r in rows}):
        path=a.project/rel;h=header_census(path,set(targets))
        need(h["duplicate_headers"]==0 and h["target_rows"]==3,"join_scene_header")
        extracted=script_rows(path,scene_rows(path,set(targets),2,max_documents=h["headers"]),set(targets))
        seen.extend(dict(r,scene_rel=rel) for r in extracted)
        need(fingerprint(path)==tuple(p["files"][rel]),"join_scene_drift")
    need(pairs(seen,q,targets)==wanted,"join_scene_replay")
    for rel,v in p["files"].items():need(fingerprint(a.project/rel)==tuple(v),"join_final_pin")
    need(fingerprint(a.trace)==tuple(p["trace_pin"]),"join_final_trace")
    return dict(status="OBSERVED_SAME_EXPORT_SCENE_DESTINATION_SCRIPT_TUPLE_JOIN",
        original_roundtrip_rows=9,scene_pointer_replayed_rows=9,scene_count=3,
        exact_compiled_script_tuple_rows=9,exact_declared_compute_field_rows=9,
        exact_source_compute_tuple_rows=9,distinct_referenced_compute_targets=1,authenticated_target_candidates=7,
        pinned_export_files=19,loaded_assembly_pin_verified=True,strict_suffix_replayed_sites=2,
        source_export_unchanged=True,projected_editor_only=True,full_export_editor_import_verified=False,
        scene_loaded=False,actual_compute_resource_import_in_same_run=False,semantic_binding_verified=False,
        original_runtime_binding_verified=False,whole_method_equivalence_verified=False,
        production=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","backup","scratch","trace","suffix","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--outcome",required=True);a=p.parse_args()
    try:r=actual(a)
    except Exception:r=dict(status="INCONCLUSIVE_SAME_EXPORT_SCENE_DESTINATION_SCRIPT_TUPLE_JOIN",production=False,device=False,XAPK=False)
    with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True)
    print("GT_SCRIPT_SCENE_DESTINATION_JOIN "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
