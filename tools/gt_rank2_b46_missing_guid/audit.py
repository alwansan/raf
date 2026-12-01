"""Compare exact missing external texture reference identities in a private A/B/A.

Reuse the previous exact native installation prerequisites and transaction.
No standalone source/GPU/mip/white draw replay; no guard relaxation.
The prior private export and native outputs were removed, so reacquisition
is limited to the inputs needed to compare the installed state.
"""
import argparse,contextlib,json
from pathlib import Path
from tools.gt_rank2_native_transfer import audit as transfer
from tools.gt_rank2_b46_native_admission import audit as admission
from tools.gt_rank2_b46_missing_guid import census as diagnostic

HERE=Path(__file__).parent
adapter=transfer.adapter
registry=transfer.registry
need=transfer.need
read=transfer.read
digest=transfer.digest
STATUS="OBSERVED_RANK2_B46_MISSING_GUID_ABA"
HISTORY=transfer.SESSION/"actual-46642774465.json"

def history():
    h=adapter.load(HISTORY);r=h["actual_report"]
    need(h["run"]==46642774465 and h["job"]==142625973546
         and h["head"]=="6e43062a467c27148defbcee0d152ebe8aa20375"
         and h["conclusion"]==h["runner_guard_conclusion"]==h["plan_guard_conclusion"]==h["guard_conclusion"]==h["classification_conclusion"]=="success"
         and h["fixture_controls_passed"]==41 and h["admission_controls_passed"]==4
         and r["status"]==admission.STATUS and r["actual_b46_native_targets_accepted"]==42
         and r["actual_b46_oversized_native_targets_accepted"]==4
         and r["generic_text_limit_bytes"]==4194304 and r["native_texture2d_limit_bytes"]==16777216
         and r["selected_materials_b46_accepted"]==14 and r["selected_native_pptrs_b46_accepted"]==42
         and r["full_original_export_rollback_exact"] is True
         and r["full_export_b46_pass"] is False
         and all(r[k]=={"status":"REJECTED","error_code":"missing_texture_guid"} for k in
             ("full_export_b46_before","full_export_b46_installed","full_export_b46_restored"))
         and r["production_wiring"] is False,"prior_b46_missing_guid")
    return admission.history()

# Only constants emitted by the generic guard are reported; never exception
# paths, original names, YAML or texture bytes.
GUARD_CODES={"symlinked_project_root","missing_assets_root","unsafe_or_excessive_export",
    "noncanonical_meta_suffix","duplicate_or_reserved_meta_guid","folder_meta_flag_required","folder_meta_targets_file",
    "meta_targets_meta","orphan_asset_meta","missing_exported_materials","missing_material_meta","missing_yaml_headers",
    "duplicate_or_zero_object_id","missing_material_records","invalid_saved_properties","missing_or_duplicate_texenv",
    "unexpected_texenv_content","mixed_texenv_slot_encodings","empty_or_unrecognized_texenv","unrecognized_texenv_prefix",
    "missing_or_duplicate_texture_pointer","orphan_texture_pointer","bad_texture_pointer","invalid_null_texture_pointer",
    "negative_texture_file_id","unresolved_local_texture","invalid_builtin_texture_type","invalid_external_texture_type",
    "missing_texture_guid","reference_target_not_verified_texture","expected_material_count_mismatch",
    "unsafe_or_missing_asset","oversized_asset","invalid_utf8","missing_or_duplicate_meta_guid","invalid_folder_meta_flag",
    "missing_serialized_texture_headers","malformed_serialized_texture_header","invalid_serialized_texture_object_id",
    "duplicate_serialized_texture_object_id","large_native_texture2d_document"}
def guard(project,expected=None):
    try:return {"status":"PASS",**registry.audit(project,expected)}
    except registry.GuardError as e:
        return {"status":"REJECTED","error_code":str(e) if str(e) in GUARD_CODES else "other_guard_failure"}
    except OSError:return {"status":"REJECTED","error_code":"unreadable_export"}

def stage(a,out):
    history();transfer.stage(a,out)

def verify(a,out):
    admitted=history();out["phase"]="verify_actual_editor_saved_targets"
    cfg=adapter.load(a.private/"input.json");w=adapter.load(a.private/"transfer.json")
    need(w["run_id"]==cfg["run_id"]==a.run_id and w["input_sha"]==digest(read(a.private/"input.json")),"transfer_input")
    expected=cfg["protected"];transfer.snapshot(a.project,expected)
    additions=transfer.editor_assets(a,cfg,w,out)
    large=[len(v) for k,v in additions.items() if k.endswith(".asset") and len(v)>registry.TEXT_LIMIT]
    need(registry.TEXT_LIMIT==4*1024**2 and registry.NATIVE_TEXTURE2D_LIMIT==16*1024**2,"guard_bounds")
    out.update(actual_larger_native_targets=len(large),largest_actual_native_asset_bytes=max(large,default=0),
        generic_text_limit_bytes=registry.TEXT_LIMIT,native_texture2d_limit_bytes=registry.NATIVE_TEXTURE2D_LIMIT,
        previous_38_4_size_boundary_reproduced=len(large)==4)
    need(len(large)==4 and max(large)==11185926 and out["existing_b46_selected_target_results"]=={"accepted":42},"actual_large_target_admission")
    out["phase"]="verify_selected_material_guard"
    selected=guard(a.unity_project,14);out["selected_editor_project_b46"]=selected
    need(selected["status"]=="PASS" and selected["material_objects"]==14
         and selected["texture_slots"]==56 and selected["resolved_local_texture_refs"]==42
         and selected["null_slots"]==14,"selected_material_guard")
    out["phase"]="verify_full_private_export_b46"
    shader=cfg["shader"];p=transfer.safe_path(a.project,w["shader_path"])
    before=read(p);candidate=read(a.private/shader["blob"])
    need(digest(candidate)==adapter.CANDIDATE==admitted["candidate_sha256"]==shader["sha256"]
         and b"//DummyShaderTextExporter" in before
         and transfer.exported_shader_identity(before.decode("utf-8-sig"))==transfer.exported_shader_identity(candidate.decode()) is not None,"candidate_identity")
    replacements={w["shader_path"]:(before,candidate)}
    need(len(w["material_paths"])==14 and len(set(w["material_paths"]))==14,"transfer_material_paths")
    for name,m,f in zip(w["material_paths"],cfg["materials"],cfg["fixed_files"],strict=True):
        old=read(transfer.safe_path(a.project,name));new=transfer.clones.patch_clones(old,transfer.material_mapping(cfg,m))
        need(digest(old)==m["material"]["sha256"] and new==read(a.private/f)
             and digest(new)==m["fixed_sha256"],"transfer_material_patch")
        replacements[name]=(old,new)
    need(len(replacements)==15 and len(additions)==85,"transfer_mutation_population")
    selected_paths=set(w["material_paths"])
    a_guard=guard(a.project);out["full_export_b46_before"]=a_guard
    a_missing=diagnostic.census(a.project,selected_paths)
    out["missing_before"]=diagnostic.summary(a_missing,selected_paths)
    def observe():
        b_guard=guard(a.project)
        out["full_export_b46_installed"]=b_guard
        b_missing=diagnostic.census(a.project,selected_paths)
        out["missing_installed"]=diagnostic.summary(b_missing,selected_paths)
        if a_guard["status"]=="PASS" and b_guard["status"]=="PASS":
            need(all(a_guard[k]==b_guard[k] for k in ("material_files","material_objects","texture_slots","null_slots",
                "resolved_local_texture_refs","local_embedded_texture_refs","builtin_unverified_refs"))
                and b_guard["registered_asset_guids"]-a_guard["registered_asset_guids"]==42
                and b_guard["registered_folder_guids"]-a_guard["registered_folder_guids"]==1,"full_guard_count_drift")
        return b_guard,b_missing
    b_guard,b_missing=transfer.transaction(a.project,expected,replacements,additions,observe)
    restored=guard(a.project);out["full_export_b46_restored"]=restored
    r_missing=diagnostic.census(a.project,selected_paths)
    out["missing_guid_comparison"]=diagnostic.compare(a_missing,b_missing,r_missing,selected_paths)
    out["full_original_export_rollback_exact"]=True
    need(restored==a_guard,"full_guard_rollback")
    need(a_guard==b_guard==restored=={"status":"REJECTED","error_code":"missing_texture_guid"},
        "full_guard_missing_code_not_reproduced")
    need(out["missing_guid_comparison"]["outside_selected_baseline_only"],
        "missing_guid_identity_delta_or_selected_missing")
    out.update(status=STATUS,phase="complete",actual_b46_native_targets_accepted=42,
        actual_b46_oversized_native_targets_accepted=4,selected_materials_b46_accepted=14,
        selected_native_pptrs_b46_accepted=42,full_export_b46_pass=b_guard["status"]=="PASS",
        full_export_b46_before_after_pass=a_guard["status"]==b_guard["status"]=="PASS",
        full_export_guard_same_failure_code=a_guard["status"]==b_guard["status"]=="REJECTED"
            and a_guard.get("error_code")==b_guard.get("error_code"),
        full_original_export_rollback_exact=True,original_pngs_preserved=42,
        original_extra_consumer_edges_preserved=15,production_wiring=False)

SAFE=admission.SAFE|admission.GUARD_CODES|{"prior_b46_missing_guid","missing_selected_material",
    "missing_guid_census_slot_bound","full_guard_missing_code_not_reproduced",
    "missing_guid_identity_delta_or_selected_missing"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","private","unity-project","out"):
        p.add_argument("--"+k,type=Path,required=k in ("private","unity-project","project","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,production_native_wiring=False,android_device=False,
        XAPK=False,full_original_project_imported=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,original_payload_exported=False,original_identifiers_exported=False,
        binary_or_runtime_reference_closure_verified=False,standalone_gpu_mip_test_replayed=False)
    try:
        with (a.out.parent/("gt-rank2-b46-missing-"+a.mode+"-private.log")).open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE|transfer.clones.SAFE|transfer.post.SAFE else "private_failure")
    transfer.clones.base.dump(a.out,out);print("GT_RANK2_B46_MISSING_GUID "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (transfer.PRE,STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
