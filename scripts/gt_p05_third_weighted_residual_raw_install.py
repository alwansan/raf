#!/usr/bin/env python3
"""Rank-three original-name Vulkan candidate: exact private raw export install A/B/A.
No post-restorer, runtime, player or production claim. Preserve every meta and
Material byte. The only B-arm asset delta may be one authenticated Shader48 body.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_third_weighted_residual_same_export_material as same
from scripts import gt_p05_third_weighted_residual_native_original_name as native
from collections import Counter,defaultdict
from scripts.gt_p05_second_weighted_residual_material_import import values,external,colors,scalars,tex,map_delta,rgba_equal,uv_equal,classify_pointer
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts.b45_install_original_blur import _atomic_replace_bytes,check_safe_ancestors
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.w1_audit_export_material_shaders import GUID

need=raw.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-third-weighted-residual-native-original-name-actual-49118830308.json")
PROPERTY=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-third-weighted-residual-property-join-actual-49120786405.json")
DUMMY="material_docs_using_dummy_Shader"
NON="material_docs_using_non_dummy_Shader"
ROOTS="distinct_dummy_Shader_targets_referenced"
UNCHANGED=("material_docs_using_Unity_builtin_Shader","material_docs_using_local_custom_Shader","material_docs_with_null_Shader","material_docs_with_unknown_or_broken_Shader","distinct_custom_Shader_targets_referenced","shader_files")

def admission():
    native.previous();same.admission()
    r=json.loads(PROOF.read_text());s=json.loads(PROPERTY.read_text());q=r["observed"];p=s["observed"];st=q["source_stage"]
    need(r["run"]==49118830308 and r["head"]=="df4b15cc7e54e6f4e6b26beb0758eaf9bef8bdc4" and s["run"]==49120786405 and all(x["conclusion"]=="success" and x["independent_aggregate_pass"] and x["cleanup_pass"] for x in (r,s)),"prior_receipts")
    need(q["both_full_exact"] and q["original_name_compile_verified"] and q["all_four_native_passes_module_parity"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==82 and q["different_debug_stripped_module_sets"]==0 and not q["original_runtime_keyword_mapping_verified"],"native_scope")
    need(st["original_source_name_verified"] and st["exact_source_translation_route_replay"] and st["expected_routes"]==[16,13,8,4] and st["source_exact_pairs"]==33 and st["source_projected_pairs"]==8 and st["source_shadow_public_masks_direct"] and st["source_shadow_fixed_bit_count"]==0,"stage_scope")
    need(p["selected_source_materials"]==1 and p["source_scene_slots"]==919 and p["source_all_owner_slots"]==923 and p["material_declared_partition"]["matched"]==13,"property_scope")
    return st,p

def assert_delta(before,after):
    required=set(UNCHANGED)|{"material_documents",DUMMY,NON,ROOTS}
    need(required<=set(raw.quality.COUNT_KEYS),"audit_counter_schema")
    need(required<=set(before) and required<=set(after),"audit_counter_missing")
    need(before["material_documents"]==after["material_documents"]==1536 and before[DUMMY]==786 and before[ROOTS]==64,"raw_baseline")
    need(after[DUMMY]==785 and after[ROOTS]==63 and after[NON]==before[NON]+1,"dummy_delta")
    need(all(before[k]==after[k] for k in UNCHANGED),"unchanged_population")

def only_target(before,after,relative):
    a,ad=before;b,bd=after
    need(ad==bd and a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={relative},"sole_shader_delta")

def selftest():
    admission();same.selftest();native.selftest()
    # Fixture uses the actual exporter audit schema, not our own consumer keys.
    need(set(UNCHANGED)|{"material_documents",DUMMY,NON,ROOTS}<=set(raw.quality.COUNT_KEYS),"audit_counter_schema")
    before={k:1 for k in raw.quality.COUNT_KEYS};before.update({"material_documents":1536,DUMMY:786,NON:100,ROOTS:64})
    after=dict(before);after.update({DUMMY:785,NON:101,ROOTS:63});assert_delta(before,after)
    for missing in ("material_docs_with_null_Shader","material_docs_with_unknown_or_broken_Shader"):
        bad=dict(after);del bad[missing]
        try:assert_delta(before,bad)
        except ValueError as e:need(str(e)=="audit_counter_missing","audit_schema_control")
        else:raise AssertionError("missing audit counter admitted")
    for bad in (dict(after,**{DUMMY:784}),dict(after,**{ROOTS:62}),dict(after,**{UNCHANGED[0]:2})):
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
    print("GT_P05_THIRD_RAW_INSTALL_CONTROLS_PASS")

def selected_values(a,cap,prior_raw,groups):
    import UnityPy
    target=same.top.select_target(same.top.previous()["anonymous_priority"][2],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
    chosen={k:cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
    need(len(chosen)==1 and len(set(chosen.values()))==1 and all(k is not None for k in chosen.values()),"selected_join")
    mats,local,metas=values.private_docs(a.project,set(chosen.values()))
    pins=raw.dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in raw.dep.OWNERS};paths.update({o:a.supplemental/o for o in raw.dep.SUPPLEMENTAL})
    trace=json.loads(raw.pixels.bounded_snapshot(a.trace,64*1024**2));trace_mats,texture_trace=external.trace_targets(trace)
    verified_types={}
    rows=[];totals=defaultdict(Counter);pointers=Counter()
    def source_texture(key):
        if key is None or key[0] not in paths:return None
        if key in verified_types:return verified_types[key]
        path=paths[key[0]];need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"texture_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1])
        cls=external.TYPES.get(obj.type.name) if obj is not None else None
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"texture_owner_changed")
        verified_types[key]=cls;return cls
    for key,dst in sorted(chosen.items()):
        need(trace_mats.get(raw.short(key),())[:2]==dst,"selected_material_trace")
        path=paths[key[0]];need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"material_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Material","source_material_class")
        before=obj.read_typetree(check_read=False)["m_SavedProperties"];after=mats[dst]["m_SavedProperties"]
        tables={key[0]:[x.path for x in env.file.externals]}
        src_color=colors.normalize_colors(before["m_Colors"]);dst_color=colors.normalize_colors(after["m_Colors"],exported=True)
        numeric=scalars.normalize(before)
        numeric_after=scalars.normalize({k:list(after[k].items()) if isinstance(after[k],dict) else after[k] for k in ("m_Floats","m_Ints")},exported=True)
        src_tex=tex.normalize_texenvs(before["m_TexEnvs"]);dst_tex=tex.normalize_texenvs(after["m_TexEnvs"],exported=True)
        need(all(len(x)<=4096 for x in (src_color,numeric["m_Floats"],numeric["m_Ints"],src_tex)),"source_value_population")
        q={"color":map_delta(src_color,dst_color,rgba_equal),"float32":map_delta(numeric["m_Floats"],numeric_after["m_Floats"],lambda x,y:x==y),"int32":map_delta(numeric["m_Ints"],numeric_after["m_Ints"],lambda x,y:x==y),"texture_uv":map_delta(src_tex,dst_tex,lambda x,y:uv_equal(x[1],y[1]))}
        pc=Counter()
        for name,(ptr,uv) in src_tex.items():
            if name not in dst_tex:pc["missing_slot"]+=1;continue
            actual,_=dst_tex[name]
            target_key,_=raw.dep.resolve(key[0],ptr,tables)
            cls=source_texture(target_key) if ptr[1] else None
            rec=texture_trace.get(raw.short(target_key)) if target_key is not None else None
            if ptr[1] and (cls is None or rec is None or rec[0]!=cls):
                pc["unproven_source_class_or_trace"]+=1;continue
            expected=rec[1] if rec else None
            meta_exists=bool(expected and len(metas.get(expected[1],()))==1 and metas[expected[1]][0].with_suffix("").is_file())
            pc[classify_pointer(ptr,actual,dst[1],expected,local.get((actual[0],dst[1])),cls,meta_exists)]+=1
        pc["extra_slot"]=len(dst_tex.keys()-src_tex.keys())
        need(sum(v for k,v in pc.items() if k!="extra_slot")==len(src_tex),"texture_partition")
        for k,v in q.items():totals[k].update(v)
        pointers.update(pc)
        rows.append(dict(**q,texture_pointer_partition=dict(pc)))
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"material_owner_changed")
    return dict(status="OBSERVED_P05_THIRD_MATERIAL_VALUE_AND_TEXTURE_TRACE",selected_source_materials=1,source_scene_slots=919,source_all_owner_slots=923,saved_value_totals={k:dict(v) for k,v in totals.items()},texture_pointer_partition=dict(pointers),anonymous_material_observations=sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)),
        color_tolerance="rel2e-6_abs2e-5",uv_tolerance="rel1e-6_abs1e-6",float32_bits_compared=True,texture_pointer_trace_and_physical_meta_only=True,texture_payload_or_imported_object_identity_verified=False,source_default_texture_evaluated=False,original_runtime_keyword_mapping_verified=False,postrestorer_dummy_status_verified=False,raw_export_only=True,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def actual(a):
    st,property_proof=admission()
    need(json.loads(a.staged.read_text())==st,"stage_replay")
    candidate=a.candidate.read_bytes()
    need(0<len(candidate)<=raw.quality.MAX_SHADER and native.sha(candidate)==st["shader_sha256"][0] and b"//DummyShaderTextExporter" not in candidate,"candidate_sha")
    captured=[];original=same.audit_target
    def capture(args,cap,prior_raw,groups):
        report=original(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][2],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        pointer=cap["shaders"][raw.short(target)]
        need(pointer[0]==4800000 and pointer[2]=="3" and cap["shader_counts"][pointer]==1 and sum(p==pointer for p in cap["actual"].values())==1,"target_identity")
        before=raw.full.inventory(args.project)
        value_audit=selected_values(args,cap,prior_raw,groups)
        need(raw.full.inventory(args.project)==before,"value_audit_mutation")
        captured.append((pointer[1],cap["names"][target],value_audit))
        return report
    with patch.object(same,"audit_target",side_effect=capture):
        replay=same.actual(a)
    need(replay["exact_full_raw_weighted_replay"] and replay["exact_same_raw_export_shader48_guid_verified"] and replay["selected_source_material_documents"]==replay["exact_selected_material_trace_yaml_joins"]==replay["selected_serialized_keyword_pass_parity"]==1 and replay["selected_source_scene_slots"]==919 and replay["selected_source_all_owner_slots"]==923 and len(captured)==1,"same_export_replay")
    guid,name,value_audit=captured[0]
    expected={"color":5,"float32":21,"int32":0,"texture_uv":6}
    need(all(value_audit["saved_value_totals"][k]["source"]==n for k,n in expected.items()),"source_value_counts")
    values_exact=all(x["missing"]==x["extra"]==x["mismatches"]==0 and x["source"]==x["export"]==x["compared"] for x in value_audit["saved_value_totals"].values()) and value_audit["texture_pointer_partition"]=={"exact_external_trace_meta":5,"null_exact":1,"extra_slot":0}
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
        _atomic_replace_bytes(target,candidate,".gt-p05-third-install-")
        need(target.read_bytes()==candidate and meta.read_bytes()==metadata,"installed_bytes")
        after=raw.full.inventory(project);only_target(before,after,relative)
        changed=raw.quality.audit(project)["counts"];assert_delta(base,changed)
        prof=raw.quality._shader_profiles(entries)[guid]
        need(not prof["dummy"] and prof["identity"]==name and prof["pass_count"]==prof["programmed"]==4 and not prof["partial_subshader_coverage"],"installed_profile")
    finally:
        _atomic_replace_bytes(target,old,".gt-p05-third-revert-")
    need(raw.full.inventory(project)==before and target.read_bytes()==old and meta.read_bytes()==metadata and raw.quality.audit(project)["counts"]==base,"revert_exact")
    return dict(status="OBSERVED_P05_THIRD_RAW_INSTALL_ABA",prior_original_name_run=49118830308,prior_property_join_run=49120786405,same_export_join=replay,source_value_audit=value_audit,source_export_values_exact=values_exact,exact_original_name_stage_replay=True,exact_same_export_replay=True,original_guid_preserved=True,exact_compiled_candidate_bytes_installed=True,changed_asset_files=1,all_other_assets_and_metas_unchanged=True,material_documents=1536,selected_original_materials=1,source_scene_slots=919,source_all_owner_slots=923,raw_dummy_before=base[DUMMY],raw_dummy_after=changed[DUMMY],raw_dummy_reverted=base[DUMMY],raw_dummy_roots_before=base[ROOTS],raw_dummy_roots_after=changed[ROOTS],raw_dummy_roots_reverted=base[ROOTS],source_pass_structure_complete=True,source_pass_count=4,rollback_entire_asset_inventory_exact=True,raw_export_only=True,postrestorer_dummy_status_verified=False,original_materials_imported_here=False,original_runtime_keyword_mapping_verified=False,original_shadow_serialized_keyword_identity_verified=False,original_stage_sharing_verified=False,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out","candidate","staged"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out,a.candidate,a.staged):
            need(x.is_absolute(),"paths");raw.dep.zip2.safe(x)
        need(not a.out.exists() and not a.out.is_relative_to(a.project) and not a.candidate.is_relative_to(a.project),"paths")
        with (a.out.parent/"gt-p05-third-raw-install-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_THIRD_RAW_INSTALL_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipts","native_scope","stage_scope","property_scope","source_value_counts","value_audit_mutation","audit_counter_schema","audit_counter_missing","audit_schema_control","raw_baseline","dummy_delta","unchanged_population","sole_shader_delta","stage_replay","candidate_sha","target_identity","same_export_replay","candidate_original_name","asset_tree","meta_budget","unique_meta","original_dummy","unique_original_name","restored_pass_structure","prewrite_drift","installed_bytes","installed_profile","revert_exact","paths"}
        print("GT_P05_THIRD_RAW_INSTALL_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
