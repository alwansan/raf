#!/usr/bin/env python3
"""Full original graphics export: native arrays, V2 and source-bound B46, no player."""
import argparse
import contextlib
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_p03_source_bound_b46 as bound
from scripts import gt_native_array_contract_v2 as v2
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_zip2_export_resources as resources
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
PROOF=ROOT/"p03-source-bound-b46-traversal-actual-49051656881.json"
GRAPHICS_BYTES=7532909297
CONTRACT=v2.RELATIVE
# Public classification only. No original names or raw exception messages.
SAFE_CODES=frozenset((
    "oversized_asset","large_native_texture2d_document","reference_target_not_verified_texture",
    "missing_texture_guid","unresolved_local_texture","invalid_external_texture_type",
    "invalid_builtin_texture_type","duplicate_or_reserved_meta_guid","orphan_asset_meta",
    "folder_meta_flag_required","folder_meta_targets_file","meta_targets_meta",
    "missing_or_duplicate_meta_guid","missing_material_meta","missing_exported_materials",
    "noncanonical_meta_suffix","invalid_null_texture_pointer","negative_texture_file_id",
    "invalid_saved_properties","missing_or_duplicate_texenv","unexpected_texenv_content",
    "mixed_texenv_slot_encodings","empty_or_unrecognized_texenv","unrecognized_texenv_prefix",
    "missing_or_duplicate_texture_pointer","orphan_texture_pointer","invalid_utf8",
    "unsafe_or_excessive_export","unsafe_or_missing_asset","expected_material_count_mismatch",
    "bound_unexpected_embedded_array","bound_unknown_array_guid","bound_pointer","bound_identity",
    "bound_candidate","bound_population","bound_extra_slot","bound_asset_drift",
    "full_source_scope","full_source_pin","full_managed_population","full_asset_drift",
    "full_source_receipt","full_contract_gate","full_color_gate","full_contract_collision",
    "full_paths","full_source_after","full_source_before","full_source_free_prior",
    "full_export_receipt","full_legacy_result","full_bound_result",
))
def need(ok,reason):
    if not ok:raise ValueError(reason)
def read(path,limit=1024**2):
    return json.loads(pixels.bounded_snapshot(path,limit))
def safe_reason(e):
    s=str(e)
    return s if s in SAFE_CODES or re.fullmatch(r"(?:bound|contract|array_target|native|provider|range)_[a-z_]{1,80}",s) else type(e).__name__
def admission():
    r=read(PROOF);q=r["observed"]
    need(r["run"]==49051656881 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"]
         and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and r["source_free_no_original_checkout_verified"]
         and r["controls_passed"]==28 and prior.canonical(q)==r["canonical_observed_json_digest"]
         and q["source_free"] and q["authored_controls"]==14 and not q["actual_original_full_export_audited"],"full_source_free_prior")
    bound.admission();bound.legacy_pin()
def source_snapshot(root,checkout):
    pins=zip2.manifest(checkout)
    names=resources.choose(pins,"full")
    need(len(names)==134 and sum(pins[n][1] for n in names)==GRAPHICS_BYTES,"full_source_scope")
    managed_dir=root/"Managed"
    zip2.safe(managed_dir)
    managed=sorted(managed_dir.glob("*.dll"))
    need(len(managed)==151 and all(p.name!="PlayFab_o.dll" for p in managed),"full_managed_population")
    managed_names=["Raft_Data/Managed/"+p.name for p in managed]
    snap={}
    for n in names+managed_names:
        need(n in pins,"full_source_pin")
        p=root.parent/n
        zip2.safe(p)
        fp=zip2.fingerprint(p)
        need(fp==pins[n][1:],"full_source_pin")
        snap[n]=list(fp)
    need(len(snap)==285,"full_source_scope")
    return snap
def source_report(snap):
    return dict(status="OBSERVED_P03_FULL_NATIVE_EXPORT_INPUT_SHA",graphics_files=134,graphics_bytes=GRAPHICS_BYTES,
                managed_files=151,total_files=len(snap),all_pinned_source_files_verified=True,
                source_manifest_immutable=True,original_payloads_published=False,original_identifiers_published=False,
                game=False,device=False,production=False,XAPK=False)
def inventory(project):
    files,dirs=bound.reg.physical_entries(project/"Assets")
    return ({p.relative_to(project).as_posix():zip2.fingerprint(p) for p in sorted(files)},
            {p.relative_to(project).as_posix() for p in dirs})
def unchanged_except_contract(before,after):
    old,old_dirs=before;new,new_dirs=after
    added=set(new)-set(old)
    expected=CONTRACT.as_posix()
    allowed_dirs={p.as_posix() for p in CONTRACT.parents if p!=Path(".") and p!=Path("Assets")}
    return (added=={expected} and not (set(old)-set(new)) and all(new[k]==v for k,v in old.items())
            and old_dirs<=new_dirs and new_dirs-old_dirs<=allowed_dirs)
def attempt_legacy(project):
    try:
        q=bound.reg.audit(project)
        return dict(passed=True,reason="",guard=q)
    except Exception as e:
        return dict(passed=False,reason=safe_reason(e))
def run(a,out):
    admission()
    need(all(x is not None and x.is_absolute() for x in (a.source,a.checkout,a.project,a.trace,a.source_receipt,a.out)) and not a.out.is_relative_to(a.project),"full_paths")
    need(a.source.name=="Raft_Data" and not a.project.is_relative_to(a.source) and not a.source.is_relative_to(a.project),"full_paths")
    out["phase"]="post_export_source_authentication"
    snap=source_snapshot(a.source,a.checkout)
    expected=source_report(snap)
    need(read(a.source_receipt)==expected,"full_source_receipt")
    out.update(source_graphics_files=134,source_graphics_bytes=GRAPHICS_BYTES,managed_files=151,
               full_source_before_and_after_export_authenticated=True)
    out["phase"]="asset_snapshot"
    before=inventory(a.project)
    need(CONTRACT.as_posix() not in before[0],"full_contract_collision")
    settings=a.project/"ProjectSettings/ProjectSettings.asset"
    original_settings=a.source/"globalgamemanagers"
    raw=pixels.bounded_snapshot(settings,v2.color.MAX_PROJECT_SETTINGS_BYTES)
    exact,previous=v2.color.patch_settings_bytes(raw,1)
    out["phase"]="v2_contract"
    produce=SimpleNamespace(zip2_checkout=a.checkout,source=a.source,stream_source=a.source,
        original_settings=original_settings,trace=a.trace,project=a.project)
    contract={}
    v2.produce(produce,contract)
    need(contract["status"]=="OBSERVED_P03_NATIVE_ARRAY_CONTRACT_V2" and contract["exact_native_target_admissions"]==9
         and contract["exact_source_slots"]==28 and contract["subresources"]==572 and contract["total_bytes"]==72702656
         and contract["native_assets_and_metas_unchanged"] and contract["source_color_space"]==1,"full_contract_gate")
    out["v2_contract"]=contract
    out["phase"]="b04_linear"
    color=v2.color.restore_color_space(a.project,v2.color.original_color_space(original_settings),apply=True)
    need(color["parity_after"] and color["other_bytes_preserved"] and pixels.bounded_snapshot(settings,v2.color.MAX_PROJECT_SETTINGS_BYTES)==exact
         and color["exported_color_space_before"]==previous,"full_color_gate")
    out["b04"]=color
    out["phase"]="source_bound_authority"
    authority=bound.real_authority(a.project,a.source,a.checkout,a.trace)
    need(len(authority.entries)==9 and sum(e.expected_slots for e in authority.entries.values())==28
         and sum(len(e.payload) for e in authority.entries.values())==72702656,"full_bound_result")
    out["authority_arrays"]=9;out["authority_slots"]=28;out["authority_bytes"]=72702656
    out["phase"]="legacy_and_bound_whole_tree"
    out["legacy"]=attempt_legacy(a.project)
    try:
        guard=bound.audit_bound(a.project,authority=authority)
        need(authority.finished and guard["export_texture_guid_target_integrity_verified"] and not guard["ready_for_build"]
             and not guard["device_render_verified"],"full_bound_result")
        out["bound_guard"]=guard
        out["full_bound_guard_pass"]=True
    except Exception as e:
        out["bound_failure_reason"]=safe_reason(e)
    out["bound_traversal_accepted_arrays"]=len(authority.accepted)
    out["bound_traversal_observed_array_slots"]=sum(authority.counts.values())
    out["phase"]="final_invariants"
    after=inventory(a.project)
    need(unchanged_except_contract(before,after),"full_asset_drift")
    need(source_snapshot(a.source,a.checkout)==snap,"full_source_after")
    need(pixels.bounded_snapshot(settings,v2.color.MAX_PROJECT_SETTINGS_BYTES)==exact,"full_color_gate")
    out.update(original_export_asset_files_unchanged=True,private_contract_only_asset_addition=True,
               original_source_files_unchanged=True,assets_before=len(before[0]),assets_after=len(after[0]),
               source_linear_applied=True,source_linear_single_scalar_only=True,
               all_original_array_source_slots_exact=True,actual_full_source_export_audited=True)
    if out["full_bound_guard_pass"]:
        need(out["bound_traversal_accepted_arrays"]==9 and out["bound_traversal_observed_array_slots"]==28,"full_bound_result")
        out["status"]="OBSERVED_P03_FULL_NATIVE_EXPORT_SOURCE_BOUND_B46_PASS"
        out["phase"]="complete"
    else:
        out["status"]="OBSERVED_P03_FULL_NATIVE_EXPORT_SOURCE_BOUND_B46_BLOCKED"
        out["phase"]="whole_tree_b46_blocked"
def selftest():
    admission()
    p=CONTRACT.as_posix();old={"Assets/a.asset":(1,"a")}
    dirs={"Assets/A"}
    add_dirs={str(CONTRACT.parent),str(CONTRACT.parent.parent)}
    good=({**old,p:(1,"b")},dirs|add_dirs)
    need(unchanged_except_contract((old,dirs),good),"full_control_add")
    for after in ((old,dirs),({**old,p:(1,"b"),"Assets/extra":(1,"c")},dirs),
                  ({p:(1,"b")},dirs),({**good[0],"Assets/a.asset":(2,"c")},good[1]),
                  (good[0],dirs|{"Assets/unexpected"}),(good[0],set())):
        need(not unchanged_except_contract((old,dirs),after),"full_control_drift")
    need(safe_reason(ValueError("missing_texture_guid"))=="missing_texture_guid" and safe_reason(ValueError("Assets/private-original.asset"))=="ValueError","full_control_safe_reason")
    print("GT_P03_FULL_NATIVE_EXPORT_CONTROLS_PASS=8")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    p.add_argument("--phase",choices=("source","audit"))
    for k in ("source","checkout","project","trace","source-receipt","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE_P03_FULL_NATIVE_EXPORT",phase="admission",full_bound_guard_pass=False,
             actual_full_source_export_audited=False,original_payloads_published=False,original_identifiers_published=False,
             unity_executed=False,player_built=False,game=False,device=False,production=False,XAPK=False)
    try:
        need(a.out is not None and a.out.is_absolute() and a.source is not None and a.source.is_absolute()
             and a.checkout is not None and a.checkout.is_absolute() and a.source.name=="Raft_Data" and a.phase is not None,"full_paths")
        with (a.out.parent/("gt-p03-full-native-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            if a.phase=="source":
                admission();out=source_report(source_snapshot(a.source,a.checkout))
            else:run(a,out)
    except Exception as e:
        out["failure_reason"]=safe_reason(e)
        out["full_bound_guard_pass"]=False
        out["status"]="INCONCLUSIVE_P03_FULL_NATIVE_EXPORT"
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_FULL_NATIVE_EXPORT_SAFE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("OBSERVED_P03_FULL_NATIVE_EXPORT_INPUT_SHA","OBSERVED_P03_FULL_NATIVE_EXPORT_SOURCE_BOUND_B46_PASS") else 2
if __name__=="__main__":raise SystemExit(main())
