"""Exact rank2 Android Vulkan bundle admission; no export, textures or player."""
import argparse,contextlib,json,tempfile
from hashlib import sha256
from pathlib import Path
from tools.gt_distinct_rank_material_admission import audit as adm
from scripts import t3_original_renderer_shader_impact as original
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_shaderlab as shaderlab
from scripts import gt_verify_921_shader_bundle as bundlecheck
from scripts.gt_next23b_unity_receipt import read_snapshot,strict_json,MAX_SOURCE_BYTES,MAX_MANIFEST_BYTES,MAX_RECEIPT_BYTES,MAX_BUNDLE_BYTES
from scripts.gt_runtime_keyword_contract import keyword_set
from scripts.w1_stage_zip2_owners import ZIP2_SHA,fingerprint
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
from scripts.gt_original_921_keyword_routes import keyword_routes
from tools.gt_distinct_rank_android_bundle import diagnostics,compiler_filter,serialized_census,serialized_admission

HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46604997464.json")
DIAGNOSTIC_HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46609852578.json")
FILTER_HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46611072186.json")
SERIALIZED_HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46612795565.json")
CENSUS_HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46614333983.json")
DIAGNOSTIC_SHA="4a4484da1000a79a220e40d0f851b5f8a05c9af7a3fa678eb57a1b489bcdca2b"
COUNTS=(8,13,8,4)
MODES=("ForwardBase","ForwardAdd","Deferred","ShadowCaster")
need=adm.need
def digest(data):return sha256(data).hexdigest()
def packed(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def history():
    h=strict_json(read_snapshot(HISTORY,MAX_RECEIPT_BYTES));r=h["actual_report"]
    need(h["run"]==46604997464 and h["head"]=="757dd574b22030908e1b3d690325fca88e06d8e9"
         and h["conclusion"]==h["runner_guard_conclusion"]==h["documentation_plan_guard_conclusion"]=="success"
         and h["controls_passed"]==13 and r["status"]=="OBSERVED_RANK2_NATIVE_CLONE_MATERIAL_ABA"
         and r["native_saved_clones_exact"]==42 and r["native_gpu_levels"]==466
         and r["native_gpu_samples"]==22642 and r["native_gpu_mismatch_channels"]==0
         and r["rollback_files_exact"] is True and r["original_export_bytes_unchanged"] is True
         and r["additional_original_consumer_edges_preserved"]==15 and r["integration_install_performed"] is False,
         "prior_native_clone_receipt")
    return r

def diagnostic_history():
    h=strict_json(read_snapshot(DIAGNOSTIC_HISTORY,MAX_RECEIPT_BYTES));s=h["stage_report"];r=h["actual_report"]
    need(h["run"]==46609852578 and h["head"]=="b8605c0a2f9dcb345dcac3d4016a0a663d94444c"
         and h["conclusion"]=="failure" and h["controls_passed"]==11 and s["source_candidate_sha256"]==DIAGNOSTIC_SHA
         and s["source_programs"]==58 and s["source_paired_routes"]==33 and s["source_engine_route_sets_exact"] is True
         and r["editor_checkpoint"]=="compiler_results" and r["registered_routes"]==33 and r["editor_error_count"]==r["editor_child_exit"]==1,
         "prior_compiler_boundary")
    return s

def filter_history():
    h=strict_json(read_snapshot(FILTER_HISTORY,MAX_RECEIPT_BYTES));r=h["actual_report"]
    need(h["run"]==46611072186 and h["head"]=="cc9ed02ebd32c9b03b5f910b8ee8d27631f5fb85"
         and h["conclusion"]=="failure" and h["controls_passed"]==16
         and r["candidate_sha256"]==DIAGNOSTIC_SHA and r["diagnostic_candidate_byte_identity_exact"] is True
         and r["editor_child_exit"]==r["editor_error_count"]==1 and r["compiler_group_count_matches_editor"] is True
         and r["compiler_groups"][0]["categories"]==["unmapped_original_keyword_set"],
         "prior_unmapped_guard")
    return r

def serialized_history():
    h=strict_json(read_snapshot(SERIALIZED_HISTORY,MAX_RECEIPT_BYTES));r=h["actual_report"]
    need(h["run"]==46612795565 and h["head"]=="1ba4edc729b7c445277a899307049009668f3848"
         and h["conclusion"]=="failure" and h["controls_passed"]==21
         and r["candidate_sha256"]==DIAGNOSTIC_SHA and r["editor_child_exit"]==r["editor_error_count"]==0
         and r["editor_byte_commitments_verified"] is True and r["compiler_filter_route_coverage_exact"] is True
         and r["compiler_filter_input_count"]==123 and r["compiler_filter_kept_count"]==99
         and r["compiler_filter_rejected_count"]==24 and r["failure_reason"]=="original_runtime_bundle_unmapped_exact_keyword_set",
         "prior_serialized_route_boundary")
    return r

def census_history():
    h=strict_json(read_snapshot(CENSUS_HISTORY,MAX_RECEIPT_BYTES));r=h["actual_report"]
    need(h["run"]==46614333983 and h["head"]=="b4de79dddea13f2387c3cf59a85ccb4c1981c5ed"
         and h["conclusion"]=="failure" and h["controls_passed"]==26
         and r["candidate_sha256"]==DIAGNOSTIC_SHA and r["editor_child_exit"]==r["editor_error_count"]==0
         and r["editor_byte_commitments_verified"] is True and r["compiler_filter_route_coverage_exact"] is True
         and r["failure_reason"]=="original_runtime_bundle_unmapped_exact_keyword_set",
         "prior_fixed_serialization_boundary")
    serialized_admission.check_census(r)
    return r

def route_rows(packet):
    need(type(packet) is list and len(packet)==4,"route_population")
    return [dict(passType=MODES[i],variants=[dict(keywords=list(k)) for k in shaderlab.engine_route_keys(row,i,MODES)])
            for i,row in enumerate(packet)]

def route_sets(rows):
    need(type(rows) is list and len(rows)==4,"route_population")
    result=[]
    for row,mode,count in zip(rows,MODES,COUNTS,strict=True):
        need(row["passType"]==mode and len(row["variants"])==count,"route_population")
        keys=[keyword_set(v["keywords"]) for v in row["variants"]]
        need(len(set(keys))==count and not any(k.startswith("GT_ORIGINAL_921_") for key in keys for k in key),"route_population")
        result.append(set(keys))
    return result

def bind(source,shader,actual):
    expected=route_rows(source["routes"])
    need(route_sets(expected)==route_sets(actual),"source_engine_route_mismatch")
    return dict(schema_version=2,candidate_sha256=digest(shader),source_manifest_sha256=digest(packed(source)),passes=actual,
                filter_passes=compiler_filter.pairs(source["routes"],expected))

def check_receipt(r,shader,engine,source,bundle,run_id):
    expected=dict(receiptSchemaVersion=2,unityVersion="2021.3.45f2",checkpoint="verified",failureType="",
                  runId=run_id,passCount=4,registeredRoutes=33,errors=0,androidVulkanOnly=True,privateBundleCompiled=True)
    need(all(type(r.get(k)) is type(v) and r[k]==v for k,v in expected.items()),"editor_final_receipt")
    need(all(r.get(k)==digest(v) for k,v in (("candidateSha256",shader),("engineRouteManifestSha256",engine),
            ("sourceManifestSha256",source),("bundleSha256",bundle))),"editor_byte_commitment")
    need(type(r.get("bundleBytes")) is int and r["bundleBytes"]==len(bundle),"editor_byte_commitment")

def stage(a,out):
    history();diagnostic_history();filter_history();serialized_history();census_history();need(not a.private.exists() and not a.project.exists(),"fresh_stage")
    out["phase"]="source_shader_identity"
    counts={};report=original.load_original(a.original,a.manifest,private_slot_counts=counts)
    get_tree=variants.authenticated_shader_reader(a.original)
    sh=variants.select_scene_shader(counts,report,"vegetation",get_tree=get_tree)
    t=get_tree(sh);parsed=t["m_ParsedForm"]
    tables=[records(parts) for platform,parts in decoded_platforms(t) if platform==4]
    need(len(tables)==1,"source_program_table")
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,tables[0],variants=stage_variants,
        permutation=variant_key,linker=linked_program,topology=adm.TOPOLOGY)
    packet,stats=keyword_routes(parsed,pairs,orphans,passes)
    need(tuple(stats["source_exact_keyword_routes_by_pass"])==COUNTS and len(unique)==58 and len(orphans)==8,"source_route_population")
    source=dict(zip2=ZIP2_SHA,owner=sh[0],path_id=sh[1],owner_sha256=SHADER_OWNERS[sh[0]][1],
        routes=packet,keyword_names=list(parsed["m_KeywordNames"]),keyword_flags=list(parsed["m_KeywordFlags"]))
    out["phase"]="exact_candidate_recovery"
    import UnityPy
    def load(owner):
        need(owner==sh[0],"source_owner_identity")
        path=a.original/"Raft_Data"/owner
        need(not path.is_symlink() and fingerprint(path)==SHADER_OWNERS[owner],"source_owner_identity")
        return UnityPy.load(str(path)).file
    with tempfile.TemporaryDirectory(prefix="rank2-bundle-recover-",dir=a.out.parent) as tmp:
        raw,spec=adm.recover(a,sh,load,Path(tmp),out)
    need(exported_shader_identity(raw.decode())==parsed["m_Name"],"source_shader_identity")
    need(digest(raw)==DIAGNOSTIC_SHA,"diagnostic_candidate_SHA_changed")
    out["diagnostic_candidate_byte_identity_exact"]=True
    actual=[dict(passType=x["mode"],variants=x["variants"]) for x in spec]
    engine=bind(source,raw,actual)
    a.private.mkdir(mode=0o700)
    for name,data in (("candidate.shader",raw),("source.json",packed(source)),("engine.json",packed(engine))):
        (a.private/name).write_bytes(data)
    ed=a.project/"Assets/Editor";ed.mkdir(parents=True)
    for script in ("Rank2BundleShaderValidation.cs","Rank2BundleCompilerFilter.cs"):
        (ed/script).write_bytes((HERE/script).read_bytes())
    (a.project/"Packages").mkdir();(a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings").mkdir();(a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    out.update(status="PREPARED_RANK2_ANDROID_BUNDLE",phase="complete",source_scene_slots=121,source_programs=58,
        source_orphan_vertex_routes=8,source_paired_routes_by_pass=list(COUNTS),source_engine_route_sets_exact=True,
        source_owner_SHA_verified=True,source_candidate_sha256=digest(raw),candidate_bound_to_source_manifest=True)

def mode(p):
    tags=p["m_State"]["m_Tags"]["tags"]
    found=[v.casefold() for k,v in tags if k.casefold()=="lightmode"]
    need(len(found)==1,"bundle_pass_mode")
    return found[0]

def verify(a,out):
    out["phase"]="decoder_admission"
    need(a.decoder is not None and a.decoder.is_file() and not a.decoder.is_symlink(),"decoded_entrypoints_required")
    out["phase"]="editor_receipt"
    shader=read_snapshot(a.private/"candidate.shader",MAX_SOURCE_BYTES)
    source=read_snapshot(a.private/"source.json",MAX_SOURCE_BYTES)
    engine=read_snapshot(a.private/"engine.json",MAX_MANIFEST_BYTES)
    src=strict_json(source);packet=strict_json(engine)
    need(src["zip2"]==ZIP2_SHA and src["owner_sha256"]==SHADER_OWNERS[src["owner"]][1],"source_owner_identity")
    need(packet==bind(src,shader,packet["passes"]),"source_engine_route_mismatch")
    need((a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
    child=(a.private/"editor-exit-code").read_text().strip();out["editor_child_exit"]=int(child) if child in ("0","1","2") else None
    probe=a.project/"ProbeResults";r=strict_json(read_snapshot(probe/"gt-rank2-bundle-unity-safe.json",MAX_RECEIPT_BYTES))
    if r.get("checkpoint") in ("fresh_output","import","register","compile","compiler_results","byte_commitments","verified"):
        out["editor_checkpoint"]=r["checkpoint"]
    if type(r.get("registeredRoutes")) is int:out["registered_routes"]=r["registeredRoutes"]
    if type(r.get("errors")) is int:out["editor_error_count"]=r["errors"]
    # Failure receipts are useful only after binding them to this run and the unchanged candidate.
    need(r.get("runId")==a.run_id and r.get("candidateSha256")==digest(shader)==DIAGNOSTIC_SHA,"diagnostic_receipt_identity")
    need(read_snapshot(a.project/"Assets/GTRank2Bundle.shader",MAX_SOURCE_BYTES)==shader,"editor_candidate_changed")
    out.update(candidate_sha256=digest(shader),diagnostic_candidate_byte_identity_exact=True)
    out.update(diagnostics.observe(r,shader,src,route_sets(packet["passes"]),a.private))
    out.update(compiler_filter.summary(r))
    need(child=="0","editor_child_exit")
    need(out["compiler_filter_route_coverage_exact"] is True,"compiler_filter_coverage")
    b=read_snapshot(probe/"Private/gt-rank2-bundle",MAX_BUNDLE_BYTES)
    need(read_snapshot(a.project/"Assets/GTRank2Bundle.shader",MAX_SOURCE_BYTES)==shader,"editor_candidate_changed")
    check_receipt(r,shader,engine,source,b,a.run_id)
    out.update(editor_byte_commitments_verified=True,registered_routes=33,
               candidate_sha256=digest(shader),bundle_bytes=len(b),bundle_sha256=digest(b))
    out["phase"]="strict_serialized_routes"
    import UnityPy
    trees=[obj.read_typetree() for obj in UnityPy.load(b).objects if obj.type.name=="Shader"]
    name=exported_shader_identity(shader.decode())
    matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==name]
    need(len(matches)==1 and list(matches[0]["platforms"])==[18],"bundle_shader_platform")
    tree=matches[0];[(platform,segments)]=list(decoded_platforms(tree))
    need(platform==18,"bundle_shader_platform")
    parsed=tree["m_ParsedForm"];keys=route_sets(packet["passes"])
    entries=records(segments)
    out["repeated_bundle_bytes_equal_prior"]=digest(b)==serialized_history()["bundle_sha256"]
    out.update(serialized_census.observe(parsed,entries,src,packet["filter_passes"],a.decoder))
    need([mode(p) for p in parsed["m_SubShaders"][0]["m_Passes"]]==[m.casefold() for m in MODES],"bundle_pass_mode")
    serialized_admission.check_census(out)
    serialized_keys=serialized_admission.exact_serialized_keys(src,keys,packet["filter_passes"])
    proof=bundlecheck.verify_routes(parsed,entries,serialized_keys,a.decoder,COUNTS,strict_engine=True)
    out.update(proof,vertex_and_fragment_entrypoints_verified=True,
               exact_compiled_serialized_route_sets_verified=True,
               exact_source_to_engine_route_bijection_verified=True,
               serialized_fixed_keyword_policy=["source_full","same","same","engine_only"])
    out["phase"]="serialized_source_metadata"
    names=list(parsed["m_KeywordNames"]);flags=list(parsed["m_KeywordFlags"])
    need(len(names)==len(flags)==len(set(names)),"bundle_keyword_flags")
    orig=dict(zip(src["keyword_names"],src["keyword_flags"],strict=True));compiled=dict(zip(names,flags,strict=True))
    used=set().union(*(set().union(*k) for k in serialized_keys))
    need(used<=orig.keys() and used<=compiled.keys(),"bundle_keyword_flags")
    differences=sum(orig[n]!=compiled[n] for n in used)
    out.update(bundle_serialized_pass_modes_exact=4,used_keyword_flags_checked=len(used),used_keyword_flag_mismatches=differences)
    need(differences==0,"bundle_keyword_flags")
    out.update(status="OBSERVED_RANK2_ANDROID_VULKAN_CANDIDATE_BUNDLE",phase="complete",engine_keywords_verified=True,
               exact_compiled_engine_route_sets_verified=True,
               android_vulkan_candidate_sha_bound_bundle_verified=True)

SAFE={"prior_native_clone_receipt","fresh_stage","source_program_table","source_route_population","source_shader_identity",
      "source_owner_identity","route_population","source_engine_route_mismatch","editor_guard","editor_child_exit",
      "editor_final_receipt","editor_byte_commitment","editor_candidate_changed","bundle_shader_platform","bundle_pass_mode",
      "bundle_keyword_flags","prior_compiler_boundary","prior_unmapped_guard","prior_serialized_route_boundary","prior_fixed_serialization_boundary","serialized_fixed_route_contract","serialized_fixed_route_population","serialized_fixed_route_census","compiler_filter_coverage","diagnostic_candidate_SHA_changed","diagnostic_receipt_identity","decoded_entrypoints_required","original_runtime_keyword_set_invalid","original_runtime_keyword_scope_unproved","original_runtime_bundle_unmapped_exact_keyword_set",
      "original_runtime_bundle_ambiguous_keyword_program","original_runtime_bundle_keyword_indices_invalid"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","private","out","decoder"):p.add_argument("--"+k,type=Path,required=k in ("project","private","out"))
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_shader_program_installed=False,original_shader_full_equivalence_verified=False,
        original_runtime_keyword_selection_verified=False,original_renderer_draw_verified=False,
        binary_or_runtime_reference_closure_verified=False,integration_install_performed=False,white_mesh_repair_verified=False,
        original_game_runtime_verified=False,texture_payloads_replayed=False,geometry_payloads_replayed=False,
        original_payload_exported=False,original_identifiers_exported=False,production=False,android_device=False,XAPK=False)
    try:
        with (a.out.parent/("rank2-bundle-"+a.mode+"-private.log")).open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    a.out.write_bytes(packed(out));print("GT_RANK2_ANDROID_BUNDLE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_RANK2_ANDROID_BUNDLE","OBSERVED_RANK2_ANDROID_VULKAN_CANDIDATE_BUNDLE") else 2
if __name__=="__main__":raise SystemExit(main())
