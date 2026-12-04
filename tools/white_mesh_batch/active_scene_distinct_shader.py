"""Recover the exact C scene's distinct Shader48 and independently compile its Android bundle.
No reuse of other source shader bytes or admission receipt. Private assets only."""
import argparse,contextlib,hashlib,json,tempfile
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import active_scene_admitted_shader as prior
from tools.white_mesh_batch import active_scene_export as scene
from tools.white_mesh_batch import active_scene_source_route as route
from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_android_bundle import audit as bundle
from tools.gt_distinct_rank_android_bundle import diagnostics,compiler_filter,serialized_census,serialized_admission
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_keyword_routes as routes
from scripts import gt_original_921_shaderlab as shaderlab
from scripts import t3_original_renderer_shader_impact as impact
from scripts.t3_original_top_shader_dxbc_feasibility import summarize
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.gt_zip2_payloads import fingerprint,ZIP2_SHA
from scripts.gt_next23b_unity_receipt import read_snapshot,strict_json,MAX_SOURCE_BYTES,MAX_MANIFEST_BYTES,MAX_RECEIPT_BYTES,MAX_BUNDLE_BYTES

HISTORY=Path("clients/WHITE_MESH/actual-47209183075.json")
TOPOLOGY=(4,33,8,58)
COUNTS=(8,13,8,4)
STAGED="PREPARED_WM01_DISTINCT_SOURCE_ANDROID_BUNDLE"
PASS="OBSERVED_WM01_DISTINCT_SOURCE_ANDROID_VULKAN_BUNDLE"
SAFE=set(prior.SAFE)|{"failed_identity_receipt","distinct_source_identity","source_shader_pin","source_topology",
 "source_translation_incomplete","source_stage_bytes","source_parameter_population","source_property_population",
 "source_route_population","source_candidate_identity","candidate_pass_coverage","fresh_bundle_stage",
 "stage_binding","editor_property_count","editor_guard","editor_child_exit","editor_candidate_changed",
 "bundle_shader_platform","bundle_pass_mode","bundle_keyword_flags","serialized_exact_route_census",
 "compiler_filter_coverage","decoded_entrypoints_required","editor_final_receipt","editor_byte_commitment",
 "serialized_fixed_route_contract","serialized_fixed_route_population","pass_lightmode","engine_route_population",
 "PROPERTY_FLAGS_OR_ATTRIBUTES","PROPERTY_TEXTURE_DEFAULT","original_921_shaderlab_entrypoint_compile_failed"}
def need(ok,reason):
    if not ok:raise ValueError(reason)
def history():
    prior.history()
    r=old.load(HISTORY);v=r["verify"]
    need(r["run"]==47209183075 and r["job"]==144621657865
         and r["head"]=="dd4197f1c47848211b7a76a2cf7a84b3c7c3b684"
         and r["conclusion"]=="failure" and r["cleanup_success"]
         and v["failure_reason"]=="gt_source_shader_identity" and v["phase"]=="join_exact_GT_source_shader"
         and v["admitted_shader_temporary_install"] is False
         and v["actual_original_scene_yaml_graph_exact"] is True and v["actual_original_mesh_geometry_exact"] is True
         and v["exported_renderer_enabled_parity"] is True
         and v["recovered_slot_observations"]=={"source_linked_png_bytes_exact":3,"target_typed":3},"failed_identity_receipt")
def stage_programs(pairs,orphans,passes,unique,parsed,root,out):
    need((len(passes),len(pairs),len(orphans),len(unique))==TOPOLOGY,"source_topology")
    need(0<len(json.dumps(parsed,sort_keys=True).encode())<=16*1024**2,"source_stage_bytes")
    root.mkdir(mode=0o700);dirs={};c=Counter()
    for i,(ident,item) in enumerate(unique.items()):
        name="program-%03d"%i;folder=root/name;folder.mkdir(mode=0o700);dirs[ident]=name
        code=item["source_code"];stage=item["stage"];r=translate(code,stage,folder)
        need(ident==(stage,hashlib.sha256(code).hexdigest()) and r["dxbc_sha256"]==ident[1]
             and hashlib.sha256((folder/"source.dxbc").read_bytes()).hexdigest()==ident[1],"source_stage_bytes")
        c["attempted"]+=1
        for f in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid"):c[f]+=r.get(f) is True
        out["source_translation_counts"]=dict(c)
    need(all(c[f]==58 for f in ("attempted","vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"source_translation_incomplete")
    def row(x):return {k:dirs[v] if k=="program_ref" else v for k,v in x.items()}
    manifest=dict(schema=1,original_passes=passes,original_shader_ParsedForm_full_private=parsed,
        paired=[{"subshader":p["subshader"],"pass":p["pass"],"vs":row(p["vs"]),"fs":row(p["fs"])} for p in pairs],
        unpaired=[{"subshader":o["subshader"],"pass":o["pass"],"stage":o["stage"],"variant":row(o["variant"])} for o in orphans])
    (root/"original-private-variant-manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    return dirs
def recover_source_candidate(tree,key,rec,root,out):
    """Recover one authenticated Shader48; caller establishes source identity."""
    parsed=tree["m_ParsedForm"]
    out["phase"]="exact_distinct_source_topology"
    tables=[records(x) for platform,x in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_d3d11_table");table=tables[0];s=summarize(parsed,table)
    t=(s["original_source_Shader48_pass_count"],s["matched_vertex_fragment_permutation_pairs"],
       s["unmatched_vertex_permutations"],s["distinct_original_linked_D3D11_programs"])
    need(t==TOPOLOGY and s["unmatched_fragment_permutations"]==0 and s["non_normal_passes_not_stage_linked"]==0,"source_topology")
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program,topology=t)
    packet,stats=routes.keyword_routes(parsed,pairs,orphans,passes)
    need(tuple(stats["source_exact_keyword_routes_by_pass"])==COUNTS,"source_route_population")
    for i,(row,pas) in enumerate(zip(packet,passes,strict=True)):
        need((row["subshader"],row["pass"])==(pas["subshader"],pas["pass"])==(0,i),"source_route_population")
        m=[v for k,v in pas["original_state"]["m_Tags"]["tags"] if k.casefold()=="lightmode"]
        need(len(m)==1 and m[0].casefold()==adm.MODES[i].casefold(),"source_route_population")
    prop_count=len(parsed["m_PropInfo"]["m_Props"])
    need(0<prop_count<=128,"source_property_population")
    out.update(original_source_programs=58,original_source_pairs=33,original_source_orphan_vertex=8,
        source_property_count=prop_count,source_keyword_route_inventory=stats,source_pass_modes_exact=True)
    out["phase"]="all_original_stage_translation"
    dirs=stage_programs(pairs,orphans,passes,unique,parsed,root,out)
    out["phase"]="exact_source_resource_parameter_rebinding"
    param=variants.stage_parameter_records(pairs,orphans,passes,table,root,dirs)
    need(param["original_variant_stages_with_parameter_records"]==74,"source_parameter_population")
    out["source_parameter_records"]=param
    out["phase"]="original_source_properties_and_render_state"
    layout,layout_stats=routes.shaderlab_layout(parsed,passes,expected_property_count=prop_count)
    (root/"original-private-layout.txt").write_text(layout,encoding="utf8")
    out["source_layout_census"]=layout_stats
    routed=json.loads(json.dumps(packet))
    for row in routed:
        for r in row["routes"]:
            for role in ("vs","fs"):r[role]=dirs[tuple(r[role])]
    (root/"original-private-keyword-routes.json").write_text(json.dumps(routed),encoding="utf8")
    out["phase"]="compose_distinct_original_keyword_candidate"
    mapped=candidate.remap_shader(shaderlab.compose(root,engine_keywords=False),routed)
    need(pass_coverage(mapped)["passes_with_complete_program"]==4,"candidate_pass_coverage")
    out["phase"]="offline_all_66_entrypoints"
    shaderlab.verify_entrypoints(mapped,root,routes=[[r["enabled"] for r in row["routes"]] for row in packet])
    out["offline_source_entrypoints_compiled"]=66
    mapped,spec=adm.engine_declarations(mapped,routed,passes);raw=mapped.encode("utf8")
    need(exported_shader_identity(mapped)==parsed["m_Name"] and "DummyShaderTextExporter" not in mapped
         and pass_coverage(mapped)["passes_with_complete_program"]==4,"source_candidate_identity")
    source=dict(zip2=ZIP2_SHA,owner=key[0],path_id=key[1],owner_sha256=rec[2],
        routes=packet,keyword_names=list(parsed["m_KeywordNames"]),keyword_flags=list(parsed["m_KeywordFlags"]))
    engine=bundle.bind(source,raw,[dict(passType=x["mode"],variants=x["variants"]) for x in spec])
    serialized_admission.exact_serialized_keys(source,bundle.route_sets(engine["passes"]),engine["filter_passes"])
    return raw,source,engine,prop_count

def stage_recovered_candidate(a,raw,source,engine,prop_count,rec,out):
    """Private same-run bundle staging shared by independent and export-backed paths."""
    out["phase"]="private_android_bundle_stage"
    need(not a.bundle_private.exists() and not a.bundle_project.exists(),"fresh_bundle_stage")
    a.bundle_private.mkdir(mode=0o700);sp=bundle.packed(source);ep=bundle.packed(engine)
    for n,b in (("candidate.shader",raw),("source.json",sp),("engine.json",ep),("source-property-count",str(prop_count).encode("ascii"))):
        (a.bundle_private/n).write_bytes(b)
    commitment=dict(schema=1,run_id=a.run_id,shader_sha=bundle.digest(raw),source_sha=bundle.digest(sp),
        engine_sha=bundle.digest(ep),source_owner_sha=rec[2],property_count=prop_count)
    (a.bundle_private/"wm01-stage.json").write_bytes(bundle.packed(commitment))
    ed=a.bundle_project/"Assets/Editor";ed.mkdir(parents=True)
    (ed/"Rank2BundleShaderValidation.cs").write_bytes(Path(__file__).with_name("Wm01DistinctBundleValidation.cs").read_bytes())
    (ed/"Rank2BundleCompilerFilter.cs").write_bytes((bundle.HERE/"Rank2BundleCompilerFilter.cs").read_bytes())
    (a.bundle_project/"Packages").mkdir();(a.bundle_project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.bundle_project/"ProjectSettings").mkdir();(a.bundle_project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")

def stage(a,out):
    history();scene.verify(a,out)
    out["status"]="INCONCLUSIVE";out["phase"]="canonical_source_renderer"
    src,p=route.reobserve(a,out)
    need(out["actual_original_mesh_geometry_exact"] and out["shader_program_observation"]["dummy"]
         and out["recovered_slot_observations"]=={"source_linked_png_bytes_exact":3,"target_typed":3},"scene_exact_replay")
    key=tuple(p["shader"]);obj=src.obj(key,"Shader");tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
    counts={};report=impact.load_original(a.original,a.manifest,private_slot_counts=counts)
    gt=variants.select_scene_shader(counts,report,"vegetation",get_tree=variants.authenticated_shader_reader(a.original))
    need(key!=gt,"distinct_source_identity")
    rec=src.records["Raft_Data/"+key[0]]
    need(fingerprint(a.original/"Raft_Data"/key[0])==tuple(rec[1:]),"source_shader_pin")
    other=src.obj(gt,"Shader")
    out.update(distinct_GT_source_key_confirmed=True,source_shader_owner_pin_verified=True,
        source_shader_raw_object_equal_to_GT=obj.get_raw_data()==other.get_raw_data(),
        source_shader_parsed_name_equal_to_GT=parsed["m_Name"]==other.read_typetree()["m_ParsedForm"]["m_Name"])
    with tempfile.TemporaryDirectory(prefix="wm01-distinct-shader-private-",dir=a.out.parent) as d:
        raw,source,engine,prop_count=recover_source_candidate(tree,key,rec,Path(d)/"recovered",out)
        stage_recovered_candidate(a,raw,source,engine,prop_count,rec,out)
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    out.update(status=STAGED,phase="complete",distinct_shader_fresh_candidate_staged=True,
        source_engine_route_contract_exact=True,prior_GT_shader_candidate_reused=False,
        candidate_equals_prior_GT_bytes=bundle.digest(raw)==bundle.DIAGNOSTIC_SHA,original_C_source_bytes_reverified=True)
def checked_census(out):
    need(out.get("serialized_census_complete") is True and out.get("serialized_census_blob_decode_failures")==0,"serialized_exact_route_census")
    rows=out["serialized_census_rows"];need(type(rows) is list and len(rows)==8,"serialized_exact_route_census")
    for i,n in enumerate(COUNTS):
        rel=serialized_admission.RELATIONS[i]
        for s,stage in enumerate(("Vertex","Fragment")):
            row=rows[2*i+s];total=row["serialized_rows"]
            need(row["pass_index"]==i and row["stage"]==stage and total>=n
                and row["key_relations"]=={rel:total} and row["key_relation_program_status"]=={rel+":decoded_stage_present":total}
                and row["exact_source_or_engine_routes_with_stage"]==n
                and row["exact_routes_with_multiple_module_digests"]==row["exact_routes_with_multiple_blob_indices"]==0
                and row["active_source_flag_mismatches"]==row["active_non_source_keyword_names"]==0,"serialized_exact_route_census")
def verify(a,out):
    history();q=a.bundle_private;project=a.bundle_project
    raw=read_snapshot(q/"candidate.shader",MAX_SOURCE_BYTES);sp=read_snapshot(q/"source.json",MAX_SOURCE_BYTES);ep=read_snapshot(q/"engine.json",MAX_MANIFEST_BYTES)
    source=strict_json(sp);engine=strict_json(ep);c=strict_json(read_snapshot(q/"wm01-stage.json",MAX_RECEIPT_BYTES))
    need(c==dict(schema=1,run_id=a.run_id,shader_sha=bundle.digest(raw),source_sha=bundle.digest(sp),engine_sha=bundle.digest(ep),
        source_owner_sha=source["owner_sha256"],property_count=c["property_count"])
        and source["zip2"]==ZIP2_SHA and 0<c["property_count"]<=128
        and (q/"source-property-count").read_text()==str(c["property_count"]) and engine==bundle.bind(source,raw,engine["passes"]),"stage_binding")
    out["phase"]="editor_receipt";need((q/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
    child=(q/"editor-exit-code").read_text().strip();out["editor_child_exit"]=int(child) if child in ("0","1","2") else None
    probe=project/"ProbeResults";r=strict_json(read_snapshot(probe/"gt-rank2-bundle-unity-safe.json",MAX_RECEIPT_BYTES))
    if r.get("checkpoint") in ("fresh_output","import","register","compile","compiler_results","byte_commitments","verified"):out["editor_checkpoint"]=r["checkpoint"]
    for f in ("registeredRoutes","errors","propertyCount"):
        if type(r.get(f)) is int:out[f]=r[f]
    need(r.get("runId")==a.run_id and r.get("candidateSha256")==bundle.digest(raw),"stage_binding")
    need(read_snapshot(project/"Assets/GTRank2Bundle.shader",MAX_SOURCE_BYTES)==raw,"editor_candidate_changed")
    out.update(diagnostics.observe(r,raw,source,bundle.route_sets(engine["passes"]),q));out.update(compiler_filter.summary(r))
    need(child=="0","editor_child_exit");need(r["propertyCount"]==c["property_count"],"editor_property_count")
    need(out["compiler_filter_route_coverage_exact"] is True,"compiler_filter_coverage")
    b=read_snapshot(probe/"Private/gt-rank2-bundle",MAX_BUNDLE_BYTES);bundle.check_receipt(r,raw,ep,sp,b,a.run_id)
    out.update(editor_byte_commitments_verified=True,registered_routes=33,actual_imported_source_property_count=r["propertyCount"],
        bundle_bytes=len(b),fresh_candidate_compiled_in_unity_android=True)
    need(a.decoder.is_file() and not a.decoder.is_symlink(),"decoded_entrypoints_required")
    out["phase"]="strict_serialized_routes";import UnityPy
    name=exported_shader_identity(raw.decode("utf8"))
    matches=[t for o in UnityPy.load(b).objects if o.type.name=="Shader" for t in [o.read_typetree()] if t["m_ParsedForm"]["m_Name"]==name]
    need(len(matches)==1 and list(matches[0]["platforms"])==[18],"bundle_shader_platform")
    tree=matches[0];[(platform,segments)]=list(decoded_platforms(tree));need(platform==18,"bundle_shader_platform")
    parsed=tree["m_ParsedForm"];entries=records(segments);keys=bundle.route_sets(engine["passes"])
    out.update(serialized_census.observe(parsed,entries,source,engine["filter_passes"],a.decoder));checked_census(out)
    need([bundle.mode(p) for p in parsed["m_SubShaders"][0]["m_Passes"]]==[m.casefold() for m in bundle.MODES],"bundle_pass_mode")
    expected=serialized_admission.exact_serialized_keys(source,keys,engine["filter_passes"])
    proof=bundle.bundlecheck.verify_routes(parsed,entries,expected,a.decoder,COUNTS,strict_engine=True)
    names=list(parsed["m_KeywordNames"]);flags=list(parsed["m_KeywordFlags"])
    need(len(names)==len(flags)==len(set(names)),"bundle_keyword_flags")
    orig=dict(zip(source["keyword_names"],source["keyword_flags"],strict=True));compiled=dict(zip(names,flags,strict=True))
    used=set().union(*(set().union(*k) for k in expected))
    need(used<=orig.keys() and used<=compiled.keys() and all(orig[n]==compiled[n] for n in used),"bundle_keyword_flags")
    out.update(proof,status=PASS,phase="complete",fresh_distinct_source_android_bundle_verified=True,
        vertex_and_fragment_entrypoints_verified=True,exact_compiled_serialized_route_sets_verified=True,
        exact_source_to_engine_route_bijection_verified=True,engine_keywords_verified=True,
        used_keyword_flags_checked=len(used),used_keyword_flag_mismatches=0,bundle_serialized_pass_modes_exact=4)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","private","unity-project","bundle-private","bundle-project","decoder"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",android_device=False,original_game_runtime_verified=False,
        original_renderer_draw_verified=False,original_payload_exported=False,original_identifiers_exported=False,
        production=False,XAPK=False,guard_relaxed=False,prior_GT_shader_candidate_reused=False,
        fresh_distinct_source_android_bundle_verified=False,original_shader_installed_in_production=False)
    try:
        with (a.out.parent/("wm01-distinct-shader-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure";out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_DISTINCT_SHADER_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(STAGED if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
