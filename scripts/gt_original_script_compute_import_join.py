"""Same-export G4 evidence join, no scene loading or runtime binding claim.

The caller must run the pinned script and projected-resource editor verifiers
in the same workflow. This adapter replays their exact private capture, input
pins, aggregate editor predicates, and the type-2 -> type-3 scene edit on
private copies only. No original identifiers or bytes are published.
"""
import argparse,json,shutil,tempfile
from pathlib import Path
from scripts.gt_original_script_scene_destination_join import pairs,relative,fingerprint,read_json,need,header_census,scene_rows,script_rows
from scripts.gt_full_nonfft_projected_resource_editor import editor_results
from scripts.gt_full_nonfft_private_install import offsets,projected_hash
from scripts.gt_full_nonfft_consumer_census import patterns,safe
from scripts.gt_nonfft_same_export_importer import importer_meta
from scripts.gt_nonfft_singleton_editor import RUN

PRIOR=Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-scene-destination-join-actual-47600990269.json")
COUNTS=dict(original_roundtrip_rows=9,scene_pointer_replayed_rows=9,scene_count=3,
    exact_compiled_script_tuple_rows=9,exact_declared_compute_field_rows=9,exact_source_compute_tuple_rows=9,
    distinct_referenced_compute_targets=1,authenticated_target_candidates=7,pinned_export_files=19,strict_suffix_replayed_sites=2)
YES=("loaded_assembly_pin_verified","source_export_unchanged","projected_editor_only")
NO=("full_export_editor_import_verified","scene_loaded","actual_compute_resource_import_in_same_run","semantic_binding_verified","original_runtime_binding_verified","whole_method_equivalence_verified","production","device","XAPK")
STAGES=("prior","capture","script_receipt","resource_state","resource_query","resource_editor","scene_remap","final_pins")
def script_receipt(q):
    need(set(q)=={"status",*COUNTS,*YES,*NO} and q["status"]=="OBSERVED_SAME_EXPORT_SCENE_DESTINATION_SCRIPT_TUPLE_JOIN","script_receipt")
    need(all(type(q[k]) is int and q[k]==v for k,v in COUNTS.items()),"script_counts")
    need(all(q[k] is True for k in YES) and all(q[k] is False for k in NO),"script_flags")
def prior():
    p=read_json(PRIOR)
    need(p["run"]==47600990269 and p["conclusion"]=="success" and p["private_cleanup_success"] is True,"prior")
    script_receipt(p["observed"])
    need(p["admission"]["edit_is_query_file"] is False and p["admission"]["old_query_sha_change_predicate_satisfied"] is False,"prior_admission")
    return p["observed"]
def capture_pins(a,p):
    need(set(p)=={"run","query","rows","targets","files","trace_pin"} and p["run"]==a.run,"capture")
    q=p["query"];need(q["runId"]==a.run,"capture_query")
    expected={r["scene_rel"] for r in p["rows"]}|{q["path"],q["path"]+".meta"}|set(p["targets"].values())|{v+".meta" for v in p["targets"].values()}
    need(len(expected)==19 and set(p["files"])==expected,"capture_files")
    for rel,v in p["files"].items():
        relative(rel);need(fingerprint(a.project/rel)==tuple(v),"capture_pin")
    need(fingerprint(a.trace)==tuple(p["trace_pin"]),"trace_pin")
    return pairs(p["rows"],q,p["targets"])
def resource_state(a):
    s=read_json(a.resource_state,65536)
    need(s["run"]==a.run and RUN.fullmatch(a.run),"resource_run")
    inputs=s["inputs"]
    need(set(inputs)=={"query.json",*(str(i)+ext for i in range(7) for ext in (".compute",".compute.meta"))},"resource_inputs")
    for n,v in inputs.items():need(fingerprint(a.resource_private/n)==tuple(v),"resource_pin")
    return s
def resource_query(a,p,s):
    q=read_json(a.resource_private/"query.json",65536)
    need(set(q)=={"objects"} and type(q["objects"]) is list and len(q["objects"])==7,"resource_query")
    rows=q["objects"];seen=set()
    for i,r in enumerate(rows):
        g=r["guid"];f=str(i)+".compute"
        need(g in p["targets"] and g not in seen and r["file"]==f,"resource_guid")
        seen.add(g);old=Path(relative(p["targets"][g]))
        need(old.suffix==".asset" and r["target"]==old.with_suffix(".compute").name,"resource_target")
        need(r["sha"]==s["inputs"][f][1] and r["metaSha"]==s["inputs"][f+".meta"][1],"resource_digest")
        expected=importer_meta((a.project/(old.as_posix()+".meta")).read_bytes(),g)
        need((a.resource_private/(f+".meta")).read_bytes()==expected,"resource_meta")
        need(type(r["kernels"]) is list and len(r["kernels"])>0 and type(r["keyJoined"]) is bool,"resource_shape")
        need((r["keyJoined"] and bool(r["sourceKey"]) and bool(r["exportedKey"])) or
             (not r["keyJoined"] and r["sourceKey"]==r["exportedKey"]==""),"resource_keys")
    need(seen==set(p["targets"]) and sum(len(r["kernels"]) for r in rows)==10 and sum(r["keyJoined"] for r in rows)==5,"resource_population")
    need({r["target_guid"] for r in p["rows"]}<=seen,"resource_coverage")
    return rows
def editor(a):
    need(a.resource_outcome==a.restart_outcome=="success","resource_outcome")
    need((a.resource_private/"editor-output-private").read_text().strip()==a.run,"resource_guard")
    r=read_json(a.resource_private/"result.json",8192);z=read_json(a.resource_private/"cleanup-result.json",8192)
    editor_results(r,z,a.run)
    assets=a.resource_editor/"Assets"
    need(assets.is_dir() and all(not (assets/n).exists() for n in ("Probe","Probe.meta","Resources","Resources.meta"))
        and not any(assets.rglob("*.compute")) and not any(assets.rglob("*.compute.meta")),"resource_cleanup")
def remap(a,p,wanted):
    pats=patterns(set(p["targets"]));observed=[];changed=0
    with tempfile.TemporaryDirectory(prefix="gt-compute-join-",dir=a.scratch) as tmp:
        for i,rel in enumerate(sorted({r["scene_rel"] for r in p["rows"]})):
            src=a.project/rel;dst=Path(tmp)/(str(i)+".unity")
            v=tuple(p["files"][rel]);need(fingerprint(src)==v,"scene_source")
            h=header_census(src,set(p["targets"]));need(h["duplicate_headers"]==0 and h["target_rows"]==3,"scene_header")
            rows=script_rows(src,scene_rows(src,set(p["targets"]),2,max_documents=h["headers"]),set(p["targets"]))
            before=[dict(r,scene_rel=rel) for r in rows]
            need(len(before)==3,"scene_rows")
            pos,already=offsets(src,pats);need(len(pos)==3 and already==0,"scene_offsets")
            expected=projected_hash(src,pos)
            shutil.copyfile(src,dst);need(fingerprint(dst)==v,"scene_copy")
            with dst.open("r+b") as f:
                for n in pos:
                    f.seek(n);need(f.read(1)==b"2","scene_byte")
                    f.seek(n);need(f.write(b"3")==1,"scene_byte")
            need(fingerprint(dst)==expected and offsets(dst,pats)==([],3),"scene_exact_bytes")
            hh=header_census(dst,set(p["targets"]));need(hh==h,"scene_header_replay")
            rows=script_rows(dst,scene_rows(dst,set(p["targets"]),3,max_documents=h["headers"]),set(p["targets"]),expected_type=3)
            after=[dict(r,scene_rel=rel) for r in rows]
            need(before==after and fingerprint(src)==v,"scene_structural_replay")
            observed.extend(after);changed+=len(pos)
    need(changed==9 and pairs(observed,p["query"],p["targets"])==wanted,"scene_join")
    return changed
def actual(a,mark):
    mark("prior");old=prior()
    mark("capture");p=read_json(a.scratch/"gt-private-scene-destination-join.json",65536);wanted=capture_pins(a,p)
    mark("script_receipt");q=read_json(a.script_result,65536);script_receipt(q);need(q==old,"script_replay")
    mark("resource_state")
    for x in (a.project,a.scratch,a.resource_private,a.resource_editor,a.resource_state,a.script_result,a.trace):safe(x)
    need(all(not x.resolve().is_relative_to(a.project.resolve()) for x in (a.scratch,a.resource_private,a.resource_editor,a.resource_state,a.script_result)),"private_scope")
    s=resource_state(a)
    mark("resource_query");rows=resource_query(a,p,s)
    mark("resource_editor");editor(a)
    mark("scene_remap");n=remap(a,p,wanted)
    mark("final_pins");need(capture_pins(a,p)==wanted and resource_state(a)==s,"final_pins")
    return dict(status="OBSERVED_SAME_EXPORT_SCRIPT_COMPUTE_IMPORT_REMAP_JOIN",scene_rows=n,scene_count=3,imported_candidates=len(rows),referenced_targets=1,
        exact_type2_to_type3_bytes=n,exact_type3_script_and_field_rows=n,source_export_unchanged=True,private_candidate_pins_unchanged=True,
        isolated_same_run_compute_import_verified=True,projected_editor_only=True,scene_loaded=False,dispatch_executed=False,
        full_export_editor_import_verified=False,original_runtime_binding_verified=False,semantic_binding_verified=False,production=False,device=False,XAPK=False)
def observe(a):
    stage="prior"
    def mark(s):
        nonlocal stage
        need(s in STAGES,"stage");stage=s
    try:return actual(a,mark)
    except Exception:return dict(status="INCONCLUSIVE_SAME_EXPORT_SCRIPT_COMPUTE_IMPORT_REMAP_JOIN",failure_stage=stage,production=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser()
    for n in ("project","scratch","trace","script-result","resource-private","resource-state","resource-editor","output"):
        p.add_argument("--"+n,type=Path,required=True)
    for n in ("run","resource-outcome","restart-outcome"):p.add_argument("--"+n,required=True)
    a=p.parse_args();r=observe(a)
    with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True)
    print("GT_SCRIPT_COMPUTE_IMPORT_REMAP_JOIN "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
