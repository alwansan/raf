"""Isolated Vulkan A/B/A for the high-use sample0 with recovered mesh streams.
Runtime packet index 4 is deliberately distinct from earlier sample indices.
Rehydrate only the exact 519844496-byte two-provider scope; the previous
private outputs were cleaned. No production edits or full-game claim.
"""
import argparse,json,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_sample0_mesh_resource_contrast as contrast
from tools.white_mesh_batch import wm01_high_use_restored_scene_raster as high

blockers=contrast.blockers;pre=contrast.pre;tx=contrast.tx;need=contrast.need;load=contrast.load
breadth=high.breadth;aba=high.aba;full=high.full;sha=high.sha;baseline=high.baseline
ROOT=breadth.ROOT/"sample4"
STATUS="OBSERVED_WM01_SAMPLE0_RESTORED_ANDROID_RASTER"

def history():
    contrast.history();breadth.history();high.history()
    p=load(Path("clients/WHITE_MESH/actual-48216467913.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48216467913,148005467534,"b0b9c519f67fd78936c6b9ed47e9b4524336624e","success",87,16))
    need(q["status"]==contrast.STATUS and q["source_rehash_gate_passed"] and q["sample0_augmented_input_rehashed"] and q["sample0_both_export_inventories_unchanged"])
    need((q["sample0_source_slots"],q["sample0_total_provider_bytes"],q["sample0_mesh_provider_bytes"],q["sample0_texture_provider_count"],q["sample0_texture_top_exact"],q["sample0_geometry_exact"],q["sample0_full_source_scene_ready"],q["sample0_missing_mesh_providers"])==(5994,519844496,218100736,1,3,3,3,0))
    need(q["sample0_material_closure_exact"] and q["sample0_hierarchy_states"]=={"signed_zero_only":3} and q["sample0_geometry_mismatch_fields"]=={})
    need(q["sample0_private_packet_materialized"] is q["sample0_runtime_verified"] is q["game_runtime"] is False)

def materialize(cfg,original,known,source,project,w,key,mk,m,selected,o,full_stage):
    need(len(known)==5 and all(r[1]==key for r in known))
    data,occupied,snap=high.packet(cfg,source,project,w,key,mk,m,known[0][2],selected,sample_index=4)
    need(len(data["textures"])==3 and len(data["files"])==12)
    digest=sha(original.obj(key,"Shader").get_raw_data())
    need(data["material"]["source_shader"]==list(key) and data["material"]["source_shader_sha256"]==digest)
    o["phase"]="sample0_reconstruct_same_source_shader"
    full.routes.route_measure(original,[(k,s,kw,True) for k,s,kw in known],program_hook=lambda *args:full.prepare(*args,full_stage))
    need(full_stage.get("full_candidate_keys")==564 and tx.transfer.inventory(project)==snap)
    raw=(aba.P/"candidate.shader").read_bytes();candidate=load(aba.P/"input.json");need(sha(raw)==candidate["sha256"]);aba.route.route_specs(candidate)
    guid=sha(("wm01-sample0-mesh-restored-aba:"+digest+":"+sha(raw)).encode())[:32];rel="Assets/Wm01NewMaterialRecovered.shader"
    paths={k.casefold() for k in (*snap[0],*snap[1])}
    need(guid not in occupied|set(baseline.RESERVED_META_GUIDS) and rel.casefold() not in paths and (rel+".meta").casefold() not in paths)
    need(guid.encode() not in (ROOT/"payload"/data["material"]["path"]).read_bytes().lower())
    binding=dict(run_id=cfg.run_id,source=dict(owner=key[0],path_id=key[1],raw_sha256=digest),candidate_sha256=sha(raw),scene_input_sha256=sha((ROOT/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True)
    (ROOT/"candidate-binding-private.json").write_text(json.dumps(binding,sort_keys=True)+"\n")
    o.update(high_use_materials_considered=1,high_use_source_slots=5994,high_use_history_run=48216467913,high_use_ready_candidates=3,high_use_scene_packet_materialized=True,high_use_textures=len(data["textures"]),high_use_private_files=len(data["files"]),high_use_shared_shader_candidate_keys=564)

def stage(a,o):
    history();old=tx.identity_plan;captured={};extra={};full_stage={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def inspect(project,w,t,key,matches,hits,stats,details,progress):
            known=details["known_ordered"]
            return blockers.inspect(project,w,t,key,matches,hits,stats,details,progress,sample0_hook=lambda *p:contrast.observe(a,extra,*p,ready_packet_hook=lambda *q:materialize(cfg,src,known,*q,extra,full_stage)))
        captured.update(pre.census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["sample0_both_export_inventories_unchanged"] and extra["sample0_augmented_input_rehashed"] and extra["sample0_private_packet_materialized"] and extra["high_use_scene_packet_materialized"])
        p=load(aba.P/"input.json");p["run_id"]=a.run_id;(aba.P/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
        full_stage.update(status="PREPARED_FIFTH_FULL_UNITY_IMPORT",phase="complete",source_rehash_gate_passed=True,run_id=a.run_id)
        a.out.with_name("full-stage.json").write_text(json.dumps(full_stage,sort_keys=True)+"\n")
        receipt=dict(status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True,same_instance_source_shader_bound=True,candidate_keys=564,namespace_screened=True,sample_index=4,scenes=1,textures=extra["high_use_textures"],private_files=extra["high_use_private_files"],high_use_restored_scene=True,high_use_mesh_resource_restored=True,high_use_source_slots=5994,high_use_history_run=48216467913)
        a.out.with_name("sample4-source.json").write_text(json.dumps(receipt,sort_keys=True)+"\n")
        need(not set(extra)&set(captured)-{"phase"})
        o.update(captured);o.update(extra);o.update(status="PREPARED_WM01_SAMPLE0_RESTORED_SCENE",phase="complete",source_rehash_gate_passed=True)
    except Exception:
        o.update(extra);raise
    finally:tx.identity_plan=old

def aggregate(a,o):
    history();s=load(a.safe/"breadth-source.json");f=load(a.safe/"full-verify.json");b=load(a.safe/"sample4-verify.json");q=load(a.safe/"sample4-raster.json")
    validate_receipts(s,f,b,q,a.run_id,o)

def validate_receipts(s,f,b,q,run_id,o):
    # Future receipts must carry the independently checked run identity.
    need(all(x.get("run_id")==run_id for x in (s,f,b,q)))
    need(s["status"]=="PREPARED_WM01_SAMPLE0_RESTORED_SCENE" and s["source_rehash_gate_passed"] and s["high_use_source_slots"]==5994 and s["high_use_ready_candidates"]==3 and s["high_use_scene_packet_materialized"] and s["sample0_full_source_scene_ready"]==3 and s["sample0_private_packet_materialized"] and s["sample0_geometry_exact"]==3 and s["sample0_texture_top_exact"]==3 and s["sample0_both_export_inventories_unchanged"] and s["sample0_augmented_input_rehashed"])
    need(f["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and f["candidate_bundle_verified"] and f["decoded_pairs"]==f["source_compatible_pairs"]==f["source_named_graph_exact_pairs"]==564)
    need(b["sample_index"]==q["sample_index"]==4 and b["status"]==breadth.STATUS and b["phase"]=="complete" and b["all_editor_meshdata_exact"] and b["private_payload_unchanged"])
    need(q["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA" and q["phase"]=="complete" and q["strict_original_geometry_admitted"] is b["strict_original_geometry_admitted"])
    need(q["backend"]=="Vulkan" and q["guest_api"]==30 and q["device_family"]=="lavapipe" and q["actual_scene_loads"]==3 and q["actual_exposed_slots_exact"]==27 and q["private_frames"]==48 and q["android_layout_observations"]==6 and q["android_mesh_api_layout_exact"])
    need(all(q[k] is True for k in ("exact_repeat_rollback","all_bindings_stable","transport_clean_exit","transport_four_input_byte_comparisons","transport_raster_pulled")))
    need(all(q[k] is False for k in ("actual_engine_selected_module_pairs_verified","game_runtime","physical_phone","production_modified","original_payload_exported","white_mesh_repair_verified","XAPK")))
    views=q["views"];need(len(views)==2)
    good=[v for v in views if v["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"]
    o.update(status=STATUS,phase="complete",high_use_source_slots=5994,sample_index=4,strict_original_geometry_admitted=b["strict_original_geometry_admitted"],actual_scene_loads=3,private_frames=48,android_layout_observations=6,stable_contribution_mask_views=sum(v["coverage"]["dual_background_union_mask_equal"] for v in views),conservative_white_to_chromatic_positions=sum(v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in good),conservative_color_evidence_views=len(good),white_to_black_positions=sum(v["coverage"]["baseline_white_to_candidate_black_same_pixel"] for v in views),candidate_magenta_like_positions=sum(v["candidate"]["magenta_like"] for v in views),views=views,actual_engine_selected_module_pairs_verified=False,white_mesh_repair_verified=False)


def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","aggregate"))
    for k in ("manifest","tool","out","safe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:aggregate(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAMPLE0_RESTORED_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_explicit_new_packet_scope(self):
        p=breadth.Controls().fixture(4)
        with self.assertRaises(ValueError):breadth.packet_shape(p,4)
        p.update(high_use_restored_scene=True,high_use_mesh_resource_restored=True,high_use_source_slots=5994,high_use_history_run=48216467913)
        self.assertEqual(breadth.packet_shape(p,4),1)
        for k,v in (("high_use_mesh_resource_restored",False),("high_use_source_slots",5695),("high_use_history_run",48202610021)):
            with self.assertRaises(ValueError):breadth.packet_shape(dict(p,**{k:v}),4)
    def test_receipt_identity(self):
        with self.assertRaises(ValueError):validate_receipts({"run_id":"r"},{},{"run_id":"r"},{"run_id":"r"},"r",{})

if __name__=="__main__":raise SystemExit(main())
