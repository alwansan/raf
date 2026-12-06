"""Candidate G4 same-export join with fixed, non-identifying failure stages.
The historical checker stays pinned. No stage is an admission override.
Only the trial query predicate is refined to reflect the authenticated edit path.
"""
import argparse
import json
from pathlib import Path
from scripts.gt_original_script_scene_destination_join import (
    prior,pairs,relative,fingerprint,read_json,need,verify_trial,header_census,scene_rows,script_rows,
)

STAGES=("prior","capture","row_partition","export_population","export_pins",
        "trace_pin","trial_query","editor","loaded_assembly","suffix",
        "scene_replay","final_export_pins","final_trace_pin")
def sha(v):
    return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def valid_pin(v):
    return type(v) is list and len(v)==2 and type(v[0]) is int and v[0]>0 and sha(v[1])
def query_join(a,q):
    # The deterministic installer updates the query sha iff its own file was edited.
    b=a.backup/"private";p=a.private
    baseline=read_json(b/"query.json");trial=read_json(p/"query.json")
    s=read_json(b/"stage-state.json",16*1024*1024);t=read_json(p/"trial-state.json")
    need(baseline==q and set(trial)==set(q) and
         all(trial[k]==q[k] for k in q if k!="sha"),"query_shape")
    need(q["runId"]==s["run"]==t["run"]==a.run and type(t["edits"]) is int and
         t["edits"]==2 and t["baseline_query_unchanged"] is True,"query_run")
    need(valid_pin(s["query_pin"]) and valid_pin(t["trial_query_pin"]) and
         fingerprint(b/"query.json")==tuple(s["query_pin"]) and
         fingerprint(p/"query.json")==tuple(t["trial_query_pin"]),"query_pins")
    edit=relative(t["path"]);target=relative(q["path"])
    need(edit.endswith(".cs") and target.endswith(".cs") and
         valid_pin(t["original_pin"]) and valid_pin(t["trial_pin"]) and
         t["original_pin"]!=t["trial_pin"] and t["original_pin"][1]!=t["trial_pin"][1],"edit_pins")
    inp=s["inputs"]
    need(valid_pin(inp[edit]) and valid_pin(inp[target]) and
         valid_pin(inp[edit+".meta"]) and valid_pin(inp[target+".meta"]) and
         inp[edit]==t["original_pin"] and q["sha"]==inp[target][1] and
         q["metaSha"]==inp[target+".meta"][1],"baseline_inputs")
    need(fingerprint(a.project/edit)==tuple(t["original_pin"]) and
         fingerprint(a.stage/edit)==tuple(t["trial_pin"]) and
         fingerprint(b/"surgical-candidate.cs")==tuple(t["trial_pin"]),"edit_bytes")
    want=t["trial_pin"] if edit==target else inp[target]
    need(trial["sha"]==want[1] and fingerprint(a.project/target)==tuple(inp[target]) and
         fingerprint(a.stage/target)==tuple(want),"target_bytes")
    for rel in {edit+".meta",target+".meta"}:
        need(fingerprint(a.project/rel)==fingerprint(a.stage/rel)==tuple(inp[rel]),"meta_bytes")
    return 1 if edit==target else 2

def actual(a,mark):
    mark("prior")
    old=prior()
    mark("capture")
    p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536)
    need(set(p)=={"run","query","rows","targets","files","trace_pin"} and p["run"]==a.run,"join_capture")
    mark("row_partition")
    q=p["query"];rows=p["rows"];targets=p["targets"];wanted=pairs(rows,q,targets)
    mark("export_population")
    expected={r["scene_rel"] for r in rows}|{q["path"],q["path"]+".meta"}|set(targets.values())|{v+".meta" for v in targets.values()}
    need(set(p["files"])==expected and len(expected)==19,"join_files")
    mark("export_pins")
    for rel,v in p["files"].items():
        relative(rel);need(fingerprint(a.project/rel)==tuple(v),"join_after_pin")
    mark("trace_pin")
    need(fingerprint(a.trace)==tuple(p["trace_pin"]),"join_trace_pin")
    mark("trial_query")
    query_join(a,q)
    mark("editor")
    check=verify_trial(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)
    need(check["trial_script_identity_observed"] is True and all(check["editor_flags"]) and check["editor_counts"]==[9]*4 and check["trial_code_and_meta_pins_exact"] is True,"join_editor")
    mark("loaded_assembly")
    loaded=read_json(a.private/"compiled-assembly-pin.json",2048)
    need(loaded["runId"]==a.run and fingerprint(a.stage/"Library/ScriptAssemblies"/(q["assembly"]+".dll"))==(loaded["bytes"],loaded["sha256"]),"join_loaded_pin")
    mark("suffix")
    suffix=read_json(a.suffix,65536)
    need(suffix==old,"join_suffix_replay")
    mark("scene_replay")
    seen=[]
    for rel in sorted({r["scene_rel"] for r in rows}):
        path=a.project/rel;h=header_census(path,set(targets))
        need(h["duplicate_headers"]==0 and h["target_rows"]==3,"join_scene_header")
        extracted=script_rows(path,scene_rows(path,set(targets),2,max_documents=h["headers"]),set(targets))
        seen.extend(dict(r,scene_rel=rel) for r in extracted)
        need(fingerprint(path)==tuple(p["files"][rel]),"join_scene_drift")
    need(pairs(seen,q,targets)==wanted,"join_scene_replay")
    mark("final_export_pins")
    for rel,v in p["files"].items():need(fingerprint(a.project/rel)==tuple(v),"join_final_pin")
    mark("final_trace_pin")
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

def observe(a):
    stage="prior"
    def mark(s):
        nonlocal stage
        need(s in STAGES,"stage")
        stage=s
    try:
        return actual(a,mark)
    except Exception:
        # No exception messages, original identifiers, paths, values or traceback.
        return dict(status="INCONCLUSIVE_SAME_EXPORT_SCENE_DESTINATION_SCRIPT_TUPLE_JOIN",
                    failure_stage=stage,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","backup","scratch","trace","suffix","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--outcome",required=True)
    a=p.parse_args();r=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True)
    print("GT_SCRIPT_SCENE_DESTINATION_JOIN "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
