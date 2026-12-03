"""Recheck original active C scene and recover explicit original shader routes.

The old C observation compared a BaseLoader string with bool/int. Fix the
measurement (not the scene). Then independently link actual source DXBC
stage records and translate the admitted explicit pass-0 route. No substituted
shader, original shader installation, runtime route selection or draw claim.
"""
import argparse,contextlib,hashlib,json,tempfile
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import active_scene_export as scene
from tools.white_mesh_batch import renderer_census as prior
from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe
from tools.gt_original_light_hierarchy.audit import flag
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_keyword_routes as routes
from scripts.t3_original_top_shader_dxbc_feasibility import summarize
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program

RECEIPT=Path("clients/WHITE_MESH/actual-47204062045.json")
PASS="OBSERVED_WM01_ACTIVE_SCENE_EXPLICIT_ORIGINAL_SHADER_ROUTE"
SAFE=set(scene.SAFE)|{"actual_scene_receipt","scene_exact_replay","export_flag_schema","renderer_enabled_drift",
    "source_shader_extent","source_d3d11_table","source_topology_budget","source_shader_route_unproved",
    "source_program_digest","source_stage_translation_incomplete"}

def need(ok,reason):
    if not ok:raise ValueError(reason)

def history():
    scene.history()
    r=json.loads(RECEIPT.read_text());s=r["stage"];v=r["verify"]
    need(r["run"]==47204062045 and r["job"]==144603270327
        and r["head"]=="0abf4a4d326b77077f8cdd4b9cf3341749cc5330" and r["conclusion"]=="success"
        and r["cleanup_success"] and s["selected_additional_source_files"]==1
        and s["selected_additional_source_bytes"]==976896 and s["selected_source_recovered_slots"]==3
        and v["actual_original_scene_yaml_graph_exact"] is True and v["actual_original_mesh_geometry_exact"] is True
        and v["actual_source_shader_and_keywords_exact"] is True and v["shader_program_observation"]["dummy"] is True
        and v["recovered_slot_observations"]=={"source_linked_png_bytes_exact":3,"target_typed":3}
        and v["all_selected_material_slot_census"]=={"extra_export_slot":0,"null_slot_exact":3,
            "source_pointer_uv_exact":6,"target_typed":6}
        and v["original_renderer_draw_verified"] is False,"actual_scene_receipt")

def exported_flag(value):
    # graph.actual_docs intentionally uses yaml.BaseLoader, retaining scalars
    # as strings. Only accept canonical serialized Unity boolean spellings.
    need(type(value) is str and value in ("0","1"),"export_flag_schema")
    return value=="1"

def reobserve(a,out):
    p=json.loads((a.private/"c-plan.json").read_text());c=p["candidate"]
    src=probe.Source(a);w,ptr,guid,mats=large.indexes(a)
    rt=graph.trace_map(old.load(a.renderer_trace),{23,33,43})
    rk=prior.export_key(rt[(23,c["scene"],c["renderer"])])
    ds=graph.actual_docs(a.project,{rk[0]:{rk[1]}})
    need(rk in ds and ds[rk][0]==23,"scene_exact_replay")
    original=src.obj((c["scene"],c["renderer"]),"MeshRenderer").read_typetree(check_read=False)
    original_enabled=flag(original.get("m_Enabled"))[0]
    need(original_enabled is True,"scene_exact_replay")
    out["historical_exported_renderer_enabled_observation_superseded"]=True
    out["exported_renderer_enabled_previous_untyped_comparison"]=out.pop("exported_renderer_enabled",None)
    enabled=exported_flag(ds[rk][1].get("m_Enabled"))
    out.update(source_renderer_enabled=original_enabled,exported_renderer_enabled=enabled,
               exported_renderer_enabled_parity=enabled==original_enabled,exported_renderer_flag_schema_verified=True)
    need(enabled==original_enabled,"renderer_enabled_drift")
    return src,p

def recover(a,out,src,p):
    key=tuple(p["shader"])
    obj=src.obj(key,"Shader");raw=obj.get_raw_data()
    need(0<len(raw)<=128*1024**2,"source_shader_extent")
    tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_d3d11_table");table=tables[0]
    s=summarize(parsed,table)
    topology=(s["original_source_Shader48_pass_count"],s["matched_vertex_fragment_permutation_pairs"],
              s["unmatched_vertex_permutations"],s["distinct_original_linked_D3D11_programs"])
    out.update(source_shader_class48_authenticated=True,source_program_topology=dict(passes=topology[0],
               paired_routes=topology[1],unmatched_vertex=topology[2],distinct_programs=topology[3]),
               source_shader_non_normal_passes=s["non_normal_passes_not_stage_linked"],
               source_shader_unmatched_fragment=s["unmatched_fragment_permutations"])
    need(0<topology[0]<=16 and 0<topology[1]<=512 and 0<=topology[2]<=512 and 0<topology[3]<=512
         and s["unmatched_fragment_permutations"]==0 and s["non_normal_passes_not_stage_linked"]==0,
         "source_topology_budget")
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,
         linker=linked_program,topology=topology)
    packet,route_report=routes.keyword_routes(parsed,pairs,orphans,passes)
    out["source_keyword_route_inventory"]=route_report
    material=src.obj(tuple(p["candidate"]["material"]),"Material").read_typetree()
    saved=graph.keywords(material)
    out["source_saved_material_keyword_count"]=len(saved)
    route=graph.select_route(packet,saved)
    out.update(explicit_source_pass0_route_selected=True,explicit_source_route_keyword_count=len(route["enabled"]),
               explicit_context_not_actual_game_runtime_route=True)
    counts=Counter()
    with tempfile.TemporaryDirectory(prefix="wm01-source-program-private-",dir=a.out.parent) as td:
        root=Path(td)
        for stage,role in ((1,"vs"),(0,"fs")):
            ident=route[role];need(ident[0]==stage,"source_program_digest")
            code=unique[ident]["source_code"];folder=root/role;folder.mkdir(mode=0o700)
            r=translate(code,stage,folder)
            need(r["dxbc_sha256"]==ident[1]==hashlib.sha256(code).hexdigest(),"source_program_digest")
            counts["attempted"]+=1
            for f in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid"):
                counts[f]+=r.get(f) is True
            out["explicit_original_source_stage_translation_counts"]=dict(counts)
    need(all(counts[k]==2 for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),
         "source_stage_translation_incomplete")
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    out.update(status=PASS,phase="complete",explicit_original_program_pair_translated=True,
               original_C_source_bytes_reverified=True)

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","private","unity-project"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",unity_executed=False,android_device=False,
             original_game_runtime_verified=False,original_renderer_draw_verified=False,
             original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
             guard_relaxed=False,scene_or_template_activation_performed=False,full_C_B46_verified=False,
             original_shader_program_authenticity_verified=False,original_shader_installed=False,
             actual_game_runtime_route_verified=False,explicit_original_program_pair_translated=False)
    try:
        history()
        with (a.out.parent/"wm01-source-route-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            scene.verify(a,out)
            out["status"]="INCONCLUSIVE";out["phase"]="reobserve_renderer_flag"
            need(out["actual_original_mesh_geometry_exact"] and out["shader_program_observation"]["dummy"]
                 and out["recovered_slot_observations"]=={"source_linked_png_bytes_exact":3,"target_typed":3},
                 "scene_exact_replay")
            src,plan=reobserve(a,out)
            out["phase"]="source_shader_route"
            recover(a,out,src,plan)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_ACTIVE_SCENE_SOURCE_ROUTE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
