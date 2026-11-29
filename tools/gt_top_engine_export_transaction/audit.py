"""Bounded rank-one same-export candidate transaction, NO PLAYER.
Use the original Shader48 GUID from the same export trace. Verify all
855 previously proven graphs and 41 unique Materials before and during
the temporary replacement, then restore the dummy. The candidate still
has diagnostic discard for eight unpaired source vertex variants:
this is not permission to use it as a production installer.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from tools.gt_top_engine_full_candidate import audit as full
from tools.gt_top_material_pass_routes import audit as cohort
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_top_resource_closure import selected_original_draw as draw
from scripts import gt_restore_first_shader_priority as priority
from scripts.gt_install_original_particle108 import MAX_SHADER,read_bounded,traced_shader
from scripts.b45_install_original_blur import _atomic_replace_bytes,check_safe_ancestors
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts import t3_audit_exported_material_programs as quality

STATUS="OBSERVED_RANK_ONE_SAME_EXPORT_CANDIDATE_TRANSACTION"
need=full.need

def exact_graphs(project,candidates,sg):
    wanted=defaultdict(set)
    for _,_,keys,_ in candidates:
        for guid,fid in keys:wanted[guid].add(fid)
    actual=graph.actual_docs(project,wanted)
    good={};materials={};reject=Counter()
    for matkey,rkey,keys,source in candidates:
        try:
            need(all(k in actual and actual[k][0]==c for k,c in zip(keys,(23,33,21,43))),"typed_export_document")
            rk,fk,mk,xk=keys
            graph.check_links(actual[rk][1],actual[fk][1],actual[mk][1],rk[0],fk[0],mk,(sg,4800000),xk)
            need(graph.keywords(source)==graph.keywords(actual[mk][1]),"saved_keyword_union_changed")
        except (ValueError,KeyError,TypeError) as e:
            reject[type(e).__name__]+=1
            continue
        need(rkey not in good and (matkey not in materials or materials[matkey]==mk),"graph_collision")
        good[rkey]=(matkey,tuple(keys));materials[matkey]=mk
    counts=Counter(x[0] for x in good.values())
    need(len(good)==855 and len(materials)==41 and len(set(materials.values()))==41 and max(counts.values(),default=0)==118,"exact_graph_population")
    return good,materials,dict(reject)

def sha_file(path):
    path=check_safe_ancestors(path);need(path.is_file(),"cohort_file_missing")
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def file_snapshot(project,graphs):
    guids={g for _,keys in graphs.values() for g,_ in keys}
    idx=resources.file_index(project,guids)
    need(set(idx)==guids,"cohort_asset_index")
    paths={x[0] for x in idx.values()}
    need(len(paths)==len(guids),"cohort_asset_alias")
    metas={p.with_name(p.name+".meta") for p in paths}
    need(not paths&metas,"cohort_asset_meta_alias")
    return {p:sha_file(p) for p in sorted(paths|metas)}

def checked_candidate(previous,candidate):
    old=previous.decode("utf-8-sig");new=candidate.decode("utf-8")
    name=exported_shader_identity(old)
    need(name is not None and name==exported_shader_identity(new),"candidate_identity")
    need("DummyShaderTextExporter" in old and "DummyShaderTextExporter" not in new,"dummy_identity")
    profile=pass_coverage(new)
    need(profile["subshader_pass_counts"]==[4] and profile["passes_with_complete_program"]==4 and profile["pass_braces_balanced"],"candidate_four_passes")
    need("GT_ORIGINAL_921_" not in new and full.FALLTHROUGH in new,"diagnostic_candidate_contract")

def transact(target,meta,candidate,backup,observe):
    target,meta,backup=map(check_safe_ancestors,(target,meta,backup))
    need(target.suffix==".shader" and meta==target.with_name(target.name+".meta") and not backup.exists(),"transaction_paths")
    old=read_bounded(target,MAX_SHADER);old_meta=read_bounded(meta,65536)
    checked_candidate(old,candidate)
    backup.mkdir(mode=0o700)
    (backup/"original.shader").write_bytes(old);(backup/"original.shader.meta").write_bytes(old_meta)
    need(read_bounded(target,MAX_SHADER)==old and read_bounded(meta,65536)==old_meta,"pre_transaction_drift")
    try:
        _atomic_replace_bytes(target,candidate,".gt-diagnostic-export-")
        need(read_bounded(target,MAX_SHADER)==candidate and read_bounded(meta,65536)==old_meta,"transaction_identity")
        result=observe()
        need(read_bounded(target,MAX_SHADER)==candidate and read_bounded(meta,65536)==old_meta,"transaction_identity")
    finally:
        # The private transaction never leaves diagnostic discard installed.
        _atomic_replace_bytes(target,old,".gt-diagnostic-export-rollback-")
        need(read_bounded(target,MAX_SHADER)==old and read_bounded(meta,65536)==old_meta,"transaction_rollback")
    return result

def stage(a,out):
    full.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="same_export_graph_preflight")
    p=check_safe_ancestors(a.draw_private);project=check_safe_ancestors(a.project)
    need(not p.is_relative_to(project) and not project.is_relative_to(p) and
         project.name=="ExportedProject" and project.parent.name=="b21-private-export","disposable_export_scope")
    plan=json.loads(a.plan.read_text());shader=tuple(plan["shader"])
    cfg=json.loads((p/"expected.json").read_text());fc=json.loads((p/"full-candidate-config.json").read_text())
    raw=(p/fc["shader_blob"]).read_bytes()
    need(cfg["run_id"]==fc["run_id"]==a.run_id and draw.sha(raw)==fc["sha"] and fc["route_counts"]==list(full.COUNTS),"candidate_binding")
    w1,b02,rt=[json.loads(f.read_text()) for f in (a.w1,a.b02,a.renderer_trace)]
    need(all(t["schema_version"]==1 for t in (w1,b02,rt)) and graph.GUID.fullmatch(w1["export_instance"]) and
         w1["export_instance"]==b02["export_instance"]==rt["export_instance"],"same_export_instance")
    mt=graph.trace_map(w1,{21,48});rr=graph.trace_map(rt,{23,33,43});sg=cfg["shader_guid"]
    need(mt[(48,*shader)]==(4800000,sg,"3"),"shader_pointer")
    target,meta=traced_shader(project/"Assets",w1,shader)
    candidates,source_counts=graph.source_candidates(a.original,shader,mt,rr)
    before,mats,reject=exact_graphs(project,candidates,sg)
    out.update(exact_graphs_before=len(before),exact_materials_before=len(mats),rejected_categories_before=reject,
               original_renderer_slots=source_counts["original_mesh_renderer_slots_to_top_shader"])
    hashes=file_snapshot(project,before)
    need(target not in hashes and meta not in hashes,"candidate_cohort_alias")
    # A wider material census includes any extra references outside the exact
    # single-slot graph sample. Compare the complete reference multiset.
    entries=sorted((project/"Assets").rglob("*"))
    refs=Counter(quality._material_refs(entries));n=sum(v for k,v in refs.items() if k[0]==4800000 and k[1]==sg)
    need(n>=41,"complete_material_reference_census")
    out.update(cohort_files_and_metas_hashed=len(hashes),all_export_shader_reference_materials=n,
               all_export_material_documents=sum(refs.values()),phase="same_export_atomic_candidate_transaction")
    def observe():
        again,again_mats,again_reject=exact_graphs(project,candidates,sg)
        need((again,again_mats,again_reject)==(before,mats,reject),"renderer_graph_changed")
        need(file_snapshot(project,again)==hashes,"cohort_bytes_changed")
        need(Counter(quality._material_refs(entries))==refs,"material_reference_census_changed")
        profiles=quality._shader_profiles([target]);need(set(profiles)=={sg},"candidate_profile_guid")
        profile=profiles[sg]
        need(profile["dummy"] is False and profile["programmed"]==profile["pass_count"]==4 and not profile["unbalanced"],"actual_export_candidate_profile")
        return dict(exact_graphs_during=len(again),exact_materials_during=len(again_mats),cohort_files_and_metas_unchanged=len(hashes),
                    full_reference_census_unchanged=True,actual_export_shader_guid_preserved=True,
                    actual_export_shader_dummy_replaced_in_transaction=True,actual_export_programmed_passes=4)
    result=transact(target,meta,raw,p/"export-transaction-backup",observe)
    need(file_snapshot(project,before)==hashes,"cohort_rollback_drift")
    out.update(result)
    out.update(status="PREPARED_ONLY",phase="same_export_transaction_complete",
               original_dummy_restored_after_transaction=True,production_installation_performed=False,
               unresolved_vertex_only_routes=8,production_admission_blocked=True)
    private=dict(run_id=a.run_id,candidate_sha=draw.sha(raw),safe={k:out[k] for k in
        ("exact_graphs_before","exact_materials_before","cohort_files_and_metas_hashed","all_export_shader_reference_materials",
         "all_export_material_documents","exact_graphs_during","exact_materials_during","cohort_files_and_metas_unchanged",
         "full_reference_census_unchanged","actual_export_shader_guid_preserved","actual_export_shader_dummy_replaced_in_transaction",
         "actual_export_programmed_passes","original_dummy_restored_after_transaction","production_installation_performed",
         "unresolved_vertex_only_routes","production_admission_blocked")})
    draw.write_json(p/"export-transaction-private.json",private)

def verify(a,out):
    full.verify(a,out)
    need(out["status"]==full.STATUS,"same_candidate_editor_gate")
    p=a.draw_private;receipt=json.loads((p/"export-transaction-private.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text())
    need(receipt["run_id"]==fc["run_id"]==a.run_id and receipt["candidate_sha"]==fc["sha"]==draw.sha((p/fc["shader_blob"]).read_bytes()),"transaction_candidate_binding")
    x=receipt["safe"]
    need(x["exact_graphs_before"]==x["exact_graphs_during"]==855 and x["exact_materials_before"]==x["exact_materials_during"]==41 and
         x["cohort_files_and_metas_hashed"]==x["cohort_files_and_metas_unchanged"]>0 and x["all_export_shader_reference_materials"]>=41 and
         x["actual_export_programmed_passes"]==4 and x["unresolved_vertex_only_routes"]==8 and
         x["production_installation_performed"] is False and all(x[k] is True for k in
         ("full_reference_census_unchanged","actual_export_shader_guid_preserved","actual_export_shader_dummy_replaced_in_transaction",
          "original_dummy_restored_after_transaction","production_admission_blocked")),"transaction_receipt")
    out.update(x,status=STATUS,same_candidate_isolated_Unity_import_verified=True,production=False,
               original_game_runtime_verified=False,white_mesh_repair_verified=False,android_device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,original_game_runtime_verified=False,
                             white_mesh_repair_verified=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("graph_collision","exact_graph_population","cohort_file_missing","cohort_asset_index","cohort_asset_alias",
                      "cohort_asset_meta_alias","candidate_identity","dummy_identity","candidate_four_passes","diagnostic_candidate_contract",
                      "transaction_paths","pre_transaction_drift","transaction_identity","transaction_rollback","disposable_export_scope",
                      "candidate_binding","same_export_instance","shader_pointer","candidate_cohort_alias","complete_material_reference_census",
                      "renderer_graph_changed","cohort_bytes_changed","material_reference_census_changed","candidate_profile_guid",
                      "actual_export_candidate_profile","cohort_rollback_drift","same_candidate_editor_gate","transaction_candidate_binding","transaction_receipt"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_EXPORT_TRANSACTION "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
