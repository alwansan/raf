"""Exact admitted rank2 shader on a fresh private postvendor export, A/B/A.
No native texture installation, production build, or original payload publication.
"""
import argparse,contextlib,hashlib,json,tempfile
from pathlib import Path
from tools.gt_distinct_rank_android_bundle import audit as bundle
from tools.gt_distinct_rank_extra_texture_refs import audit as extra
from tools.gt_distinct_rank_shared_texture_export import audit as shared
from tools.gt_distinct_rank_integration_scope import audit as scope
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_shader_fanout import audit as fanout
from scripts.gt_install_recovered_model_shader import install
from scripts.gt_next23b_unity_receipt import read_snapshot,strict_json,MAX_RECEIPT_BYTES
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b45_install_original_blur import check_safe_ancestors

HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46615723314.json")
STATUS="OBSERVED_RANK2_ADMITTED_SHADER_POSTVENDOR_ABA"
need=adm.need
def digest(b):return hashlib.sha256(b).digest()

def validate_history(h):
    r=h["actual_report"];s=h["stage_report"]
    need(h["run"]==46615723314 and h["head"]=="d277ba2241218416f6cfef6aab4adfa780e29c6c"
         and h["conclusion"]==h["runner_guard_conclusion"]==h["documentation_plan_guard_conclusion"]=="success"
         and h["controls_passed"]==31 and r["status"]=="OBSERVED_RANK2_ANDROID_VULKAN_CANDIDATE_BUNDLE"
         and s["source_candidate_sha256"]==r["candidate_sha256"]==bundle.DIAGNOSTIC_SHA
         and s["source_owner_SHA_verified"] is True and s["source_programs"]==58 and s["source_paired_routes"]==33
         and s["recovered_candidate_parameter_records"]==74 and r["editor_child_exit"]==r["editor_error_count"]==0
         and r["editor_byte_commitments_verified"] is True and r["android_vulkan_candidate_sha_bound_bundle_verified"] is True
         and r["engine_keywords_verified"] is True and r["exact_source_to_engine_route_bijection_verified"] is True
         and r["exact_compiled_serialized_route_sets_verified"] is True and r["compiled_program_table_verified"] is True
         and r["vertex_and_fragment_entrypoints_verified"] is True and r["vulkan_platform_only"] is True
         and r["vertex_routes_by_pass"]==r["fragment_routes_by_pass"]==[8,13,8,4]
         and r["used_keyword_flags_checked"]==12 and r["used_keyword_flag_mismatches"]==0
         and r["bundle_serialized_pass_modes_exact"]==4 and r["compiler_filter_route_coverage_exact"] is True
         and r["integration_install_performed"] is False,"android_bundle_history")
    return r

def history():
    bundle.history()
    return validate_history(strict_json(read_snapshot(HISTORY,MAX_RECEIPT_BYTES)))

def consumer_scope(r):
    need(r["shared_source_texenv_plan_exact"] is True and r["shared_source_texenv_occurrences"]==42
         and r["typed_importer_pptrs"]==57 and r["additional_typed_occurrences"]==15
         and r["additional_distinct_targets"]==12 and r["additional_consumer_source_status"]=={"source_texenv_exact":15}
         and r["unclassified_ascii_occurrences"]==0 and r["own_meta_declarations"]==42,"consumer_scope_drift")

def check_snapshot(project,snapshot,changed=None):
    files,_=fanout.registry.physical_entries(project/"Assets")
    need(set(files)==set(snapshot),"protected_file_population")
    for p,sha in snapshot.items():
        wanted=changed[1] if changed and p==changed[0] else sha
        need(digest(fanout.snapshot(p,shared.FILE_CAP))==wanted,"protected_file_bytes")

def fanout_delta(before,groups,after,newgroups,guid):
    group=dict(groups).get(guid)
    need(group is not None and (group["material_documents"],group["renderer_slots"],group["scene_slots"],group["prefab_slots"],group["other_slots"])==(14,254,121,133,0),
         "consumer_shader_fanout")
    need(guid not in dict(newgroups) and candidate.same_other_groups(groups,newgroups,guid),"unrelated_fanout_drift")
    need(before["counts"]["material_dummy"]-after["counts"]["material_dummy"]==14
         and before["counts"]["slot_dummy"]-after["counts"]["slot_dummy"]==254
         and before["material_documents"]==after["material_documents"]
         and before["renderer_documents"]==after["renderer_documents"]
         and before["counts"]["renderer_slots"]==after["counts"]["renderer_slots"]
         and before["dummy_shader_guid_targets"]-after["dummy_shader_guid_targets"]==1,"consumer_fanout_delta")
    return group

def transaction(project,trace,sh,shader,guid,target,snapshot,raw,receipt,out):
    need(target in snapshot and target.with_name(target.name+".meta") in snapshot,"shader_target_snapshot")
    old=fanout.snapshot(target,8*1024*1024)
    need(digest(old)==snapshot[target] and "//DummyShaderTextExporter" in old.decode("utf-8-sig")
         and "//DummyShaderTextExporter" not in raw.decode()
         and exported_shader_identity(old.decode("utf-8-sig"))==exported_shader_identity(raw.decode()) is not None
         and hashlib.sha256(raw).hexdigest()==receipt["candidate_sha256"]==bundle.DIAGNOSTIC_SHA,"admitted_candidate_identity")
    check_snapshot(project,snapshot)
    before,groups=fanout.scan(project)
    need(dict(groups).get(guid,{}).get("material_documents")==14 and dict(groups).get(guid,{}).get("renderer_slots")==254,
         "consumer_shader_fanout")
    with tempfile.TemporaryDirectory(prefix="gt-admission-backup-",dir=project.parent) as tmp:
        backup=Path(tmp)/"backup"
        try:
            result=install(project,trace,sh,raw,receipt,backup)
            need(result=={"original_export_guid_preserved":True,"vulkan_routes_installed":33}
                 and (backup/"original.shader").read_bytes()==old,"shader_install_receipt")
            check_snapshot(project,snapshot,(target,digest(raw)))
            after,newgroups=fanout.scan(project)
            group=fanout_delta(before,groups,after,newgroups,guid)
            out.update(admitted_shader_temporary_install=True,shader_guid_preserved=True,all_other_assets_exact=True,
                dummy_material_documents_before=before["counts"]["material_dummy"],
                dummy_material_documents_after=after["counts"]["material_dummy"],
                dummy_renderer_slots_before=before["counts"]["slot_dummy"],
                dummy_renderer_slots_after=after["counts"]["slot_dummy"],
                affected_material_documents=group["material_documents"],affected_renderer_slots=group["renderer_slots"],
                affected_scene_slots=group["scene_slots"],affected_prefab_slots=group["prefab_slots"],
                protected_assets_except_shader=len(snapshot)-1,unrelated_dummy_groups_exact=True)
        finally:
            # Restore only the one transaction-owned target; never overwrite other changes.
            if target.read_bytes()!=old:
                candidate.replace_bytes(target,old)
            check_snapshot(project,snapshot)
            restored,restored_groups=fanout.scan(project)
            need(restored==before and restored_groups==groups,"shader_rollback_fanout")
            out["rollback_all_assets_and_fanout_exact"]=True

def run(a,out):
    out["phase"]="android_bundle_receipt";receipt=history()
    a.project=check_safe_ancestors(a.project)
    need(a.project.is_dir() and a.project.name=="ExportedProject","private_export_required")
    pre=json.loads(a.pre_receipt.read_text());plan=json.loads(a.plan.read_text())
    need(pre["status"]==shared.PRE and pre["source_targets"]==42,"prestage_receipt")
    src,sh,mat,tree,rows,source_docs,targets,known,plans,recomputed=shared.population(a,acquire=False)
    need(plan==recomputed,"source_stage_identity")
    out["phase"]="fresh_same_export_identity"
    w,b,rt=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    exp.trace_contract.check(w,b,rt)
    mt=graph.trace_map(w,{21,48});tx=graph.trace_map(b,{28})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    mapped,mk,sg2,_,_=exp.check_trace(a,sh,mat,rows,tree,out)
    need(sg==sg2 and len(mapped)==92,"renderer_trace_identity")
    files,_=fanout.registry.physical_entries(a.project/"Assets")
    docs=scope.shader_materials(a.project,files,sg)
    need(len(docs)==14 and mk in docs,"material_census")
    linked,approved,mats,exact,errors=shared.identities(docs,src,sh,mt,tx,known,source_docs,targets)
    need(exact and errors==0,"same_export_identity_join")
    idx=resources.file_index(a.project,{v[0] for v in linked.values()}|{sg})
    need(len(idx)==43 and idx[sg][0].suffix==".shader" and all(idx[v[0]][0].suffix.lower()==".png" for v in linked.values()),"export_storage")
    colors=0
    for k,(g,fid) in linked.items():
        t=src.obj(k,"Texture2D").read_typetree(check_read=False)
        _,value=extra.srgb(idx[g][1])
        colors+=int(value is not None and value==t.get("m_ColorSpace") and value in (0,1))
    need(colors==42,"source_color_space")
    out["phase"]="fresh_typed_consumer_closure"
    refs,snapshot=extra.audit_refs(files,{v[0]:idx[v[0]][0] for v in linked.values()},approved,docs,src,mt,tx,linked)
    consumer_scope(refs)
    out.update(source_materials=14,exact_source_texenv_slots=56,exact_texture_targets=42,exact_srgb_importers=42,
        exact_typed_texture_links=57,preserved_additional_consumer_edges=15,original_png_guids_retained=True,
        original_export_files_protected=len(snapshot),original_export_bytes_protected=refs["physical_bytes_scanned"],
        binary_reference_observations=refs["binary_reference_observations"],source_export_membership_exact=True)
    out["phase"]="regenerate_admitted_candidate"
    with tempfile.TemporaryDirectory(prefix="gt-rank2-admission-",dir=a.out.parent) as tmp:
        raw,spec=adm.recover(a,sh,src.file,Path(tmp),out)
    need(hashlib.sha256(raw).hexdigest()==receipt["candidate_sha256"],"admitted_candidate_identity")
    out["admitted_candidate_byte_identity_exact"]=True
    out["phase"]="bounded_shader_transaction"
    transaction(a.project,w,sh,receipt["candidate_sha256"],sg,idx[sg][0],snapshot,raw,receipt,out)
    out.update(status=STATUS,phase="complete",native_texture_install_performed=False,
               shader_filter_production_wired=False,original_shader_program_installed=False)

SAFE={"android_bundle_history","private_export_required","prestage_receipt","source_stage_identity","shader_identity",
      "renderer_trace_identity","material_census","same_export_identity_join","export_storage","source_color_space","consumer_scope_drift",
      "protected_file_population","protected_file_bytes","consumer_shader_fanout","unrelated_fanout_drift","consumer_fanout_delta",
      "shader_target_snapshot","admitted_candidate_identity","shader_install_receipt","shader_rollback_fanout"}
def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","out"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,
        original_shader_program_installed=False,integration_install_performed=False,native_texture_install_performed=False,
        shader_filter_production_wired=False,binary_or_runtime_reference_closure_verified=False,
        original_shader_full_equivalence_verified=False,original_runtime_keyword_selection_verified=False,
        original_renderer_draw_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,
        original_identifiers_exported=False,geometry_payloads_replayed=False,texture_payloads_replayed=False)
    try:
        with (a.out.parent/"gt-rank2-postvendor-private.log").open("w") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            run(a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_RANK2_POSTVENDOR_ADMISSION "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
