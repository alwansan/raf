"""Join WM01's selected original scene Shader48 to the previously Android-admitted GT candidate.

Reconstruct the exact previously admitted bytes (58 programs/74 parameter
records/33 routes); require the existing signed-off CI receipt and exact
source identity, not topology or name alone. Temporary C shader-only
transaction with whole Assets inventory A/B/A, preserve all other bytes/modes.
No device draw or production installation claim.
"""
import argparse,contextlib,json,tempfile
from pathlib import Path
from tools.white_mesh_batch import active_scene_source_route as route
from tools.white_mesh_batch import active_scene_export as scene
from tools.white_mesh_batch import additive_native as inventory
from tools.white_mesh_batch import array_flipbook_repair as replace
from tools.white_mesh_batch import android_texture_import as imp
from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_android_bundle import audit as bundle
from tools.gt_rank2_postvendor_admission import audit as post
from tools.gt_rank2_production_stage import audit as production
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_shader_fanout import audit as fanout
from tools.gt_top_original_renderer import probe as graph
from scripts import t3_original_renderer_shader_impact as impact
from scripts import gt_original_921_all_variants as variants
from scripts.gt_install_recovered_model_shader import install
from scripts.gt_install_original_particle108 import traced_shader
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage

RECEIPT=Path("clients/WHITE_MESH/actual-47207271333.json")
GT_RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46615723314.json")
PASS="OBSERVED_WM01_ACTIVE_SCENE_ADMITTED_SHADER_TEMPORARY_INSTALL_ABA"
SAFE=set(route.SAFE)|{"actual_source_route_receipt","gt_source_shader_identity","admitted_candidate_bytes",
    "shader_program_coverage","shader_transaction_target","shader_transaction_delta","shader_transaction_inventory",
    "shader_transaction_rollback","shader_consumer_fanout","shader_install_receipt"}

def need(ok,reason):
    if not ok:raise ValueError(reason)

def history():
    route.history()
    r=old.load(RECEIPT);v=r["verify"]
    need(r["run"]==47207271333 and r["job"]==144614807524
         and r["head"]=="52702d64c8987c6de8db9d08aeb301171f459403"
         and r["conclusion"]=="success" and r["cleanup_success"]
         and v["exported_renderer_enabled"] is True and v["exported_renderer_enabled_parity"] is True
         and v["explicit_original_program_pair_translated"] is True
         and v["explicit_original_source_stage_translation_counts"]=={"attempted":2,"hlsl_recovered":2,
            "roundtrip_vulkan11_valid":2,"vulkan11_valid":2}
         and v["source_program_topology"]=={"passes":4,"paired_routes":33,"unmatched_vertex":8,"distinct_programs":58}
         and v["source_keyword_route_inventory"]["source_exact_keyword_routes_by_pass"]==[8,13,8,4]
         and v["recovered_slot_observations"]=={"source_linked_png_bytes_exact":3,"target_typed":3}
         and v["original_renderer_draw_verified"] is False,"actual_source_route_receipt")
    return post.validate_history(old.load(GT_RECEIPT))

def exact_other_assets(before,after,rel):
    bf,bd=before;af,ad=after
    return (bd==ad and set(bf)==set(af) and rel in bf and bf[rel]!=af[rel]
            and bf[rel][2]==af[rel][2] and all(bf[k]==af[k] for k in bf if k!=rel))

def validate_delta(before,groups,after,newgroups,guid):
    g=dict(groups).get(guid)
    need(g is not None and g["material_documents"]>0 and g["scene_slots"]>0
         and g["renderer_slots"]>=g["scene_slots"],"shader_consumer_fanout")
    need(guid not in dict(newgroups) and candidate.same_other_groups(groups,newgroups,guid),"shader_transaction_delta")
    need(before["material_documents"]==after["material_documents"]
         and before["renderer_documents"]==after["renderer_documents"]
         and before["counts"]["renderer_slots"]==after["counts"]["renderer_slots"]
         and before["counts"]["material_dummy"]-after["counts"].get("material_dummy",0)==g["material_documents"]
         and before["counts"]["slot_dummy"]-after["counts"].get("slot_dummy",0)==g["renderer_slots"]
         and before["dummy_shader_guid_targets"]-after["dummy_shader_guid_targets"]==1,"shader_transaction_delta")
    return {k:g[k] for k in ("material_documents","renderer_slots","scene_slots","prefab_slots","other_slots","renderer_objects")}

def transaction(a,out,src,p,raw,engine,admitted,root):
    w,_,_,_=large.indexes(a)
    sh=tuple(p["shader"]);mt=graph.trace_map(w,{21,48})
    fid,guid,kind=mt[(48,*sh)]
    need(fid==4800000 and kind=="3","shader_transaction_target")
    target,meta=traced_shader(a.project/"Assets",w,sh)
    rel=target.relative_to(a.project).as_posix();before=inventory.inventory(a.project)
    old_raw=target.read_bytes()
    need("//DummyShaderTextExporter" in old_raw.decode("utf-8-sig")
         and exported_shader_identity(old_raw.decode("utf-8-sig"))==exported_shader_identity(raw.decode("utf8"))
         and "DummyShaderTextExporter" not in raw.decode("utf8"),"shader_transaction_target")
    pre,groups=fanout.scan(a.project)
    backup=root/"backup"
    old_copy=root/"before.shader";old_copy.write_bytes(old_raw)
    out["phase"]="admitted_candidate_temporary_install"
    try:
        result=install(a.project,w,sh,raw,admitted,backup)
        need(result=={"original_export_guid_preserved":True,"vulkan_routes_installed":33}
             and (backup/"original.shader").read_bytes()==old_raw
             and (backup/"original.shader.meta").read_bytes()==meta.read_bytes(),"shader_install_receipt")
        after=inventory.inventory(a.project)
        need(exact_other_assets(before,after,rel) and target.read_bytes()==raw,"shader_transaction_inventory")
        report,newgroups=fanout.scan(a.project)
        g=validate_delta(pre,groups,report,newgroups,guid)
        out.update(admitted_shader_temporary_install=True,shader_guid_preserved=True,
                   all_other_assets_bytes_and_modes_exact=True,protected_asset_files=len(before[0])-1,
                   affected_original_export_consumers=g,unrelated_dummy_group_links_exact=True,
                   original_shader_candidate_routes_installed=33,
                   engine_route_contract_prepared_in_memory=True,
                   shader_only_change_verified=True,marker_delta_is_not_visual_equivalence=True)
    finally:
        if target.read_bytes()!=old_raw:replace.replace_exact(target,old_copy)
        need(inventory.inventory(a.project)==before,"shader_transaction_rollback")
        end,endgroups=fanout.scan(a.project)
        need(end==pre and endgroups==groups,"shader_transaction_rollback")
        out["private_C_export_full_asset_and_fanout_rollback_exact"]=True

def run(a,out):
    admitted=history()
    scene.verify(a,out)
    out["status"]="INCONCLUSIVE";out["phase"]="canonical_renderer_flag"
    src,p=route.reobserve(a,out)
    need(out["actual_original_mesh_geometry_exact"] and out["shader_program_observation"]["dummy"]
         and out["recovered_slot_observations"]=={"source_linked_png_bytes_exact":3,"target_typed":3},
         "scene_exact_replay")
    out["phase"]="join_exact_GT_source_shader"
    counts={};report=impact.load_original(a.original,a.manifest,private_slot_counts=counts)
    get=variants.authenticated_shader_reader(a.original)
    key=variants.select_scene_shader(counts,report,"vegetation",get_tree=get)
    need(key==tuple(p["shader"]),"gt_source_shader_identity")
    out.update(exact_GT_android_admitted_source_shader_identity=True,prior_GT_android_vulkan_bundle_run=46615723314)
    out["phase"]="regenerate_admitted_shader_candidate"
    with tempfile.TemporaryDirectory(prefix="wm01-C-shader-admitted-private-",dir=a.out.parent) as d:
        root=Path(d)
        raw,spec=adm.recover(a,key,src.file,root,out)
        need(bundle.digest(raw)==admitted["candidate_sha256"]==bundle.DIAGNOSTIC_SHA,"admitted_candidate_bytes")
        need(pass_coverage(raw.decode("utf8"))["passes_with_complete_program"]==4,"shader_program_coverage")
        # Same source table/compiled route contract already admitted by GT.
        # Recompute the exact runtime declaration/filter manifest, but never
        # install runtime files or claim a new Android build in this step.
        parsed=src.obj(key,"Shader").read_typetree()["m_ParsedForm"]
        w,_,_,_=large.indexes(a);_,guid,_=graph.trace_map(w,{21,48})[(48,*key)]
        source=dict(zip2=bundle.ZIP2_SHA,owner=key[0],path_id=key[1],owner_sha256=bundle.SHADER_OWNERS[key[0]][1],
           routes=post.scope.source_routes(src,key),keyword_names=list(parsed["m_KeywordNames"]),
           keyword_flags=list(parsed["m_KeywordFlags"]))
        config,engine=production.contract(source,raw,spec,guid)
        need(bool(config) and bool(engine),"admitted_candidate_bytes")
        out.update(exact_previously_android_admitted_candidate_bytes=True,source_engine_route_contract_exact=True,
                   source_shader_programs_rehydrated=58,source_parameter_records_rehydrated=74,
                   source_shader_program_passes=4)
        transaction(a,out,src,p,raw,engine,admitted,root)
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    out.update(status=PASS,phase="complete",original_C_source_bytes_reverified=True)

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","private","unity-project"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",unity_executed=False,android_device=False,
             original_game_runtime_verified=False,original_renderer_draw_verified=False,
             original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
             guard_relaxed=False,scene_or_template_activation_performed=False,full_C_B46_verified=False,
             original_shader_installed_in_production=False,actual_game_runtime_route_verified=False,
             admitted_shader_temporary_install=False,private_C_export_full_asset_and_fanout_rollback_exact=False)
    try:
        with (a.out.parent/"wm01-admitted-shader-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_ACTIVE_SCENE_ADMITTED_SHADER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
