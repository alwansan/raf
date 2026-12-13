#!/usr/bin/env python3
"""P05: reversible same-export installation of the admitted native shader candidate.
A full raw export is not a post-restorer export; no production or player claims.
Only the exact original Shader48 .shader may differ during the B arm.
"""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_same_export_material as same
from scripts import gt_p05_top_weighted_residual_native_routes as native
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts.b45_install_original_blur import _atomic_replace_bytes,check_safe_ancestors
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.w1_audit_export_material_shaders import GUID
need=raw.need
NATIVE=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-native-routes-actual-49090239032.json")
SAME=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-same-export-material-actual-49084754602.json")
DUMMY="material_docs_using_dummy_Shader"
NON="material_docs_using_non_dummy_Shader"
ROOTS="distinct_dummy_Shader_targets_referenced"

def admission():
    n=json.loads(NATIVE.read_text());s=json.loads(SAME.read_text())
    q=n["observed"];p=s["observed"]
    need(n["run"]==49090239032 and n["head"]=="db58ec0620607ce1120979e6094abe2f2e4a2e7d" and n["conclusion"]=="success" and n["independent_aggregate_pass"] and n["cleanup_pass"],"native_receipt")
    need(q["both_full_exact"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==58 and q["different_debug_stripped_module_sets"]==0 and len(q["arms"])==2 and all(x["compiled"] and x["errors"]==0 for x in q["arms"]),"native_scope")
    st=q["source_stage"]
    need(st["exact_named_replay"] and st["exact_prior_shader_bytes"] and st["expected_routes"]==[16,5,8] and st["source_exact_pairs"]==21 and st["projected_pairs"]==8 and st["unmapped_routes_fail_closed"],"stage_scope")
    need(s["run"]==49084754602 and s["conclusion"]=="success" and s["cleanup_pass"] and s["independent_aggregate_pass"] and p["exact_same_raw_export_shader48_guid_verified"] and p["exact_selected_material_trace_yaml_joins"]==p["selected_serialized_keyword_pass_parity"]==3 and p["selected_source_scene_slots"]==10721,"same_export_scope")
    return st,p

def rename_only(candidate,name):
    text=candidate.decode("utf-8")
    old=native.NAMES[1]
    need(exported_shader_identity(text)==old and re.fullmatch(r'[^"\r\n]+',name) is not None and name!=old and "DummyShaderTextExporter" not in text,"candidate_name")
    # Exact declaration line only, with a reversible byte comparison.
    pattern=r'(?m)^Shader "'+re.escape(old)+r'" \{[ \t]*$'
    match=list(re.finditer(pattern,text));need(len(match)==1,"candidate_header")
    first=match[0];line=first.group();replacement=line.replace('"'+old+'"','"'+name+'"',1)
    renamed=text[:first.start()]+replacement+text[first.end():]
    need(exported_shader_identity(renamed)==name and renamed[:first.start()]+line+renamed[first.start()+len(replacement):]==text,"rename_roundtrip")
    return renamed.encode("utf-8")

def assert_delta(before,after):
    need(before["material_documents"]==after["material_documents"]==1536 and before[DUMMY]==786 and before[ROOTS]==64,"raw_baseline")
    need(after[DUMMY]==783 and after[ROOTS]==63 and after[NON]==before[NON]+3,"dummy_delta")
    for k in ("material_docs_using_Unity_builtin_Shader","material_docs_using_local_custom_Shader","material_docs_with_null_Shader","material_docs_with_unknown_or_broken_Shader","distinct_custom_Shader_targets_referenced","shader_files"):
        need(before[k]==after[k],"unchanged_population")

def only_target(before,after,relative):
    a,ad=before;b,bd=after
    need(ad==bd and a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={relative},"sole_shader_delta")

def selftest():
    admission()
    old=native.NAMES[1];test=('Shader "'+old+'" {\n// fixture\n}\n').encode()
    need(rename_only(test,"Fixture/Original").decode()=='Shader "Fixture/Original" {\n// fixture\n}\n',"rename_control")
    for bad in (b'// comment only',test+b'\nShader "Other" { }',test+b'\n//DummyShaderTextExporter'):
        try:rename_only(bad,"Fixture/Original")
        except ValueError:pass
        else:raise AssertionError("invalid_candidate_admitted")
    only_target(({"Assets/a.shader":1,"Assets/a.shader.meta":2},set()),({"Assets/a.shader":3,"Assets/a.shader.meta":2},set()),"Assets/a.shader")
    try:only_target(({"a.shader":1,"a.shader.meta":2},set()),({"a.shader":3,"a.shader.meta":4},set()),"a.shader")
    except ValueError:pass
    else:raise AssertionError("meta_mutation_admitted")
    print("GT_P05_RAW_INSTALL_CONTROLS_PASS")

def actual(a):
    st,prior=admission()
    need(json.loads(a.staged.read_text())==st,"stage_replay")
    candidate=a.candidate.read_bytes()
    need(0<len(candidate)<=raw.quality.MAX_SHADER and native.old.sha(candidate)==st["shader_sha256"][1],"candidate_sha")
    captured=[]
    original=same.audit_target
    def capture(args,cap,prior_raw,groups):
        report=original(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][0],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        pointer=cap["shaders"][raw.short(target)]
        need(pointer[0]==4800000 and pointer[2]=="3" and cap["shader_counts"][pointer]==1 and sum(p==pointer for p in cap["actual"].values())==3,"target_identity")
        captured.append((pointer[1],cap["names"][target]))
        return report
    with patch.object(same,"audit_target",side_effect=capture):
        result=same.actual(a)
    need(result==prior and len(captured)==1,"same_export_replay")
    guid,name=captured[0]
    project=check_safe_ancestors(a.project)
    entries=sorted((project/"Assets").rglob("*"))
    need(len(entries)<=raw.quality.MAX_INVENTORY and all(not p.is_symlink() for p in entries),"asset_tree")
    # Resolve the private GUID from actual .meta, including non-shader collision controls.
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
    restored=rename_only(candidate,name)
    p=pass_coverage(restored.decode("utf-8"))
    need(p["pass_braces_balanced"] and p["pass_count"]==p["passes_with_complete_program"]==3 and p["all_subshaders_programmed"],"restored_pass_structure")
    before=raw.full.inventory(project);base=raw.quality.audit(project)["counts"]
    relative=target.relative_to(project).as_posix()
    need(target.read_bytes()==old and meta.read_bytes()==metadata,"prewrite_drift")
    # Reversible private A/B/A transaction. No material or meta writes.
    try:
        _atomic_replace_bytes(target,restored,".gt-p05-install-")
        need(target.read_bytes()==restored and meta.read_bytes()==metadata,"installed_bytes")
        after=raw.full.inventory(project);only_target(before,after,relative)
        changed=raw.quality.audit(project)["counts"]
        assert_delta(base,changed)
        prof=raw.quality._shader_profiles(entries)[guid]
        need(not prof["dummy"] and prof["identity"]==name and prof["pass_count"]==prof["programmed"]==3 and not prof["partial_subshader_coverage"],"installed_profile")
    finally:
        _atomic_replace_bytes(target,old,".gt-p05-revert-")
    need(raw.full.inventory(project)==before and target.read_bytes()==old and meta.read_bytes()==metadata and raw.quality.audit(project)["counts"]==base,"revert_exact")
    return dict(status="OBSERVED_P05_RAW_SAME_EXPORT_INSTALL_ABA",prior_native_run=49090239032,prior_same_export_run=49084754602,exact_native_stage_replay=True,exact_same_export_replay=True,original_guid_preserved=True,declaration_only_rename=True,changed_asset_files=1,all_other_assets_and_metas_unchanged=True,material_documents=1536,selected_original_materials=3,source_scene_slots=10721,source_all_owner_slots=10724,raw_dummy_before=base[DUMMY],raw_dummy_after=changed[DUMMY],raw_dummy_reverted=base[DUMMY],raw_dummy_roots_before=base[ROOTS],raw_dummy_roots_after=changed[ROOTS],raw_dummy_roots_reverted=base[ROOTS],source_pass_structure_complete=True,rollback_entire_asset_inventory_exact=True,raw_export_only=True,postrestorer_dummy_status_verified=False,renamed_candidate_unity_compile_verified=False,runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out","candidate","staged"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out,a.candidate,a.staged):
            need(x.is_absolute(),"paths");raw.dep.zip2.safe(x)
        need(not a.out.exists() and not a.out.is_relative_to(a.project) and not a.candidate.is_relative_to(a.project),"paths")
        with (a.out.parent/"gt-p05-raw-install-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            report=actual(a)
        with a.out.open("x") as f:json.dump(report,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RAW_INSTALL_SAFE "+json.dumps(report,sort_keys=True,separators=(",",":")))
    except Exception as e:
        # No private exception strings or paths.
        print("GT_P05_RAW_INSTALL_BLOCKED type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
