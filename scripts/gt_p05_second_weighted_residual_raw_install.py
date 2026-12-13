#!/usr/bin/env python3
"""Rank-two original-name Vulkan candidate: exact private raw export install A/B/A.
No post-restorer, runtime, player or production claim. Preserve every meta and
Material byte. The only B-arm asset delta may be one authenticated Shader48 body.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_same_export_material as same
from scripts import gt_p05_second_weighted_residual_original_name as native
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts.b45_install_original_blur import _atomic_replace_bytes,check_safe_ancestors
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.w1_audit_export_material_shaders import GUID

need=raw.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PROOF=BASE/"p05-second-weighted-residual-original-name-actual-49112746319.json"
SAME=BASE/"p05-second-weighted-residual-same-export-material-actual-49100478626.json"
DUMMY="material_docs_using_dummy_Shader"
NON="material_docs_using_non_dummy_Shader"
ROOTS="distinct_dummy_Shader_targets_referenced"
UNCHANGED=("material_docs_using_Unity_builtin_Shader","material_docs_using_local_custom_Shader","material_docs_with_null_Shader","material_docs_with_unknown_or_broken_Shader","distinct_custom_Shader_targets_referenced","shader_files")

def admission():
    native.previous();same.admission()
    r=json.loads(PROOF.read_text());s=json.loads(SAME.read_text());q=r["observed"];p=s["observed"];st=q["source_stage"]
    need(r["run"]==49112746319 and r["head"]=="659ae2383c3e1bab16bc94ede2669dbb477b4932" and s["run"]==49100478626 and all(x["conclusion"]=="success" and x["independent_aggregate_pass"] and x["cleanup_pass"] for x in (r,s)),"prior_receipts")
    need(q["both_full_exact"] and q["original_name_compile_verified"] and q["declaration_only_module_parity"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==82 and q["different_debug_stripped_module_sets"]==0 and not q["original_runtime_keyword_mapping_verified"],"native_scope")
    need(st["original_source_name_verified"] and st["declaration_only_difference"] and st["exact_fixed_stage_replay"] and st["expected_routes"]==[16,13,8,4] and st["source_exact_pairs"]==33 and st["source_projected_pairs"]==8,"stage_scope")
    need(p["exact_same_raw_export_shader48_guid_verified"] and p["selected_source_material_documents"]==p["exact_selected_material_trace_yaml_joins"]==p["selected_serialized_keyword_pass_parity"]==5 and p["selected_source_scene_slots"]==p["selected_source_all_owner_slots"]==1772,"same_export_scope")
    return st,p

def assert_delta(before,after):
    required=set(UNCHANGED)|{"material_documents",DUMMY,NON,ROOTS}
    need(required<=set(raw.quality.COUNT_KEYS),"audit_counter_schema")
    need(required<=set(before) and required<=set(after),"audit_counter_missing")
    need(before["material_documents"]==after["material_documents"]==1536 and before[DUMMY]==786 and before[ROOTS]==64,"raw_baseline")
    need(after[DUMMY]==781 and after[ROOTS]==63 and after[NON]==before[NON]+5,"dummy_delta")
    need(all(before[k]==after[k] for k in UNCHANGED),"unchanged_population")

def only_target(before,after,relative):
    a,ad=before;b,bd=after
    need(ad==bd and a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={relative},"sole_shader_delta")

def selftest():
    admission();same.selftest();native.selftest()
    # Fixture uses the actual exporter audit schema, not our own consumer keys.
    need(set(UNCHANGED)|{"material_documents",DUMMY,NON,ROOTS}<=set(raw.quality.COUNT_KEYS),"audit_counter_schema")
    before={k:1 for k in raw.quality.COUNT_KEYS};before.update({"material_documents":1536,DUMMY:786,NON:100,ROOTS:64})
    after=dict(before);after.update({DUMMY:781,NON:105,ROOTS:63});assert_delta(before,after)
    for missing in ("material_docs_with_null_Shader","material_docs_with_unknown_or_broken_Shader"):
        bad=dict(after);del bad[missing]
        try:assert_delta(before,bad)
        except ValueError as e:need(str(e)=="audit_counter_missing","audit_schema_control")
        else:raise AssertionError("missing audit counter admitted")
    for bad in (dict(after,**{DUMMY:782}),dict(after,**{ROOTS:62}),dict(after,**{UNCHANGED[0]:2})):
        try:assert_delta(before,bad)
        except ValueError:pass
        else:raise AssertionError("bad_population_admitted")
    a=({"Assets/a.shader":1,"Assets/a.shader.meta":2,"Assets/a.mat":3},set())
    b=({"Assets/a.shader":4,"Assets/a.shader.meta":2,"Assets/a.mat":3},set())
    only_target(a,b,"Assets/a.shader")
    for bad in (({"Assets/a.shader":4,"Assets/a.shader.meta":5,"Assets/a.mat":3},set()),({"Assets/a.shader":4,"Assets/a.shader.meta":2,"Assets/a.mat":5},set())):
        try:only_target(a,bad,"Assets/a.shader")
        except ValueError:pass
        else:raise AssertionError("extra_asset_mutation_admitted")
    print("GT_P05_SECOND_RAW_INSTALL_CONTROLS_PASS")

def actual(a):
    st,prior=admission()
    need(json.loads(a.staged.read_text())==st,"stage_replay")
    candidate=a.candidate.read_bytes()
    need(0<len(candidate)<=raw.quality.MAX_SHADER and native.sha(candidate)==st["shader_sha256"][0] and b"//DummyShaderTextExporter" not in candidate,"candidate_sha")
    captured=[];original=same.audit_target
    def capture(args,cap,prior_raw,groups):
        report=original(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][1],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        pointer=cap["shaders"][raw.short(target)]
        need(pointer[0]==4800000 and pointer[2]=="3" and cap["shader_counts"][pointer]==1 and sum(p==pointer for p in cap["actual"].values())==5,"target_identity")
        captured.append((pointer[1],cap["names"][target]))
        return report
    with patch.object(same,"audit_target",side_effect=capture):
        replay=same.actual(a)
    need(replay==prior and len(captured)==1,"same_export_replay")
    guid,name=captured[0]
    need(exported_shader_identity(candidate.decode("utf-8"))==name,"candidate_original_name")
    project=check_safe_ancestors(a.project)
    entries=sorted((project/"Assets").rglob("*"))
    need(len(entries)<=raw.quality.MAX_INVENTORY and all(not p.is_symlink() for p in entries),"asset_tree")
    hits=[]
    for p in entries:
        if p.is_file() and p.suffix==".meta":
            need(p.stat().st_size<=8*1024*1024,"meta_budget")
            if guid in {v.lower() for v in GUID.findall(p.read_text(encoding="utf-8-sig"))}:hits.append(p)
    need(len(hits)==1 and hits[0].name.endswith(".shader.meta"),"unique_meta")
    meta=hits[0];target=meta.with_suffix("")
    old=target.read_bytes();metadata=meta.read_bytes()
    need(0<len(old)<=raw.quality.MAX_SHADER and exported_shader_identity(old.decode("utf-8-sig"))==name and b"//DummyShaderTextExporter" in old,"original_dummy")
    profiles=raw.quality._shader_profiles(entries)
    need(sum(p["identity"]==name for p in profiles.values())==1 and profiles[guid]["dummy"],"unique_original_name")
    p=pass_coverage(candidate.decode("utf-8"))
    need(p["pass_braces_balanced"] and p["pass_count"]==p["passes_with_complete_program"]==4 and p["all_subshaders_programmed"],"restored_pass_structure")
    before=raw.full.inventory(project);base=raw.quality.audit(project)["counts"]
    relative=target.relative_to(project).as_posix()
    need(target.read_bytes()==old and meta.read_bytes()==metadata,"prewrite_drift")
    try:
        _atomic_replace_bytes(target,candidate,".gt-p05-second-install-")
        need(target.read_bytes()==candidate and meta.read_bytes()==metadata,"installed_bytes")
        after=raw.full.inventory(project);only_target(before,after,relative)
        changed=raw.quality.audit(project)["counts"];assert_delta(base,changed)
        prof=raw.quality._shader_profiles(entries)[guid]
        need(not prof["dummy"] and prof["identity"]==name and prof["pass_count"]==prof["programmed"]==4 and not prof["partial_subshader_coverage"],"installed_profile")
    finally:
        _atomic_replace_bytes(target,old,".gt-p05-second-revert-")
    need(raw.full.inventory(project)==before and target.read_bytes()==old and meta.read_bytes()==metadata and raw.quality.audit(project)["counts"]==base,"revert_exact")
    return dict(status="OBSERVED_P05_SECOND_RAW_INSTALL_ABA",prior_original_name_run=49112746319,prior_same_export_run=49100478626,exact_original_name_stage_replay=True,exact_same_export_replay=True,original_guid_preserved=True,exact_compiled_candidate_bytes_installed=True,changed_asset_files=1,all_other_assets_and_metas_unchanged=True,material_documents=1536,selected_original_materials=5,source_scene_slots=1772,source_all_owner_slots=1772,raw_dummy_before=base[DUMMY],raw_dummy_after=changed[DUMMY],raw_dummy_reverted=base[DUMMY],raw_dummy_roots_before=base[ROOTS],raw_dummy_roots_after=changed[ROOTS],raw_dummy_roots_reverted=base[ROOTS],source_pass_structure_complete=True,source_pass_count=4,rollback_entire_asset_inventory_exact=True,raw_export_only=True,postrestorer_dummy_status_verified=False,original_materials_imported_here=False,original_runtime_keyword_mapping_verified=False,original_shadow_serialized_keyword_identity_verified=False,original_stage_sharing_verified=False,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out","candidate","staged"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out,a.candidate,a.staged):
            need(x.is_absolute(),"paths");raw.dep.zip2.safe(x)
        need(not a.out.exists() and not a.out.is_relative_to(a.project) and not a.candidate.is_relative_to(a.project),"paths")
        with (a.out.parent/"gt-p05-second-raw-install-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_RAW_INSTALL_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipts","native_scope","stage_scope","same_export_scope","audit_counter_schema","audit_counter_missing","audit_schema_control","raw_baseline","dummy_delta","unchanged_population","sole_shader_delta","stage_replay","candidate_sha","target_identity","same_export_replay","candidate_original_name","asset_tree","meta_budget","unique_meta","original_dummy","unique_original_name","restored_pass_structure","prewrite_drift","installed_bytes","installed_profile","revert_exact","paths"}
        print("GT_P05_SECOND_RAW_INSTALL_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
