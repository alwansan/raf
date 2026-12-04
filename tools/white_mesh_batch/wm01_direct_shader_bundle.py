"""Separate source-only admission of a fresh compiled Android shader bundle.
Use the exact serialized-route verifier, never assert same-export provenance.
"""
import argparse,contextlib,json
from pathlib import Path
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from tools.white_mesh_batch import wm01_direct_source_cohort as direct

PASS="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_SHADER_BUNDLE"
def stage_gate(q,run):
    direct.need(q["status"]==direct.SHADER_STAGE and q["phase"]=="complete" and q["run_id"]==run
        and q["source_shader_bundle_stage_ready"] is True and q["source_shader_candidate_recovered"] is True
        and q["source_shader_owner_rehashed"] is True and q["source_owners_rehashed"] is True
        and q["source_engine_route_contract_exact"] is True and q["source_candidate_four_passes_exact"] is True
        and q["all_selected_serialized_owners_authenticated"] is True and q["matching_active_graph_populations"]==1
        and all(q[k] is False for k in ("same_export_identity_verified","original_payload_exported","android_shader_bundle_built","android_runtime_draw_verified","game_runtime","XAPK")),"direct_shader_stage_gate")
    direct.shader_recovery_gate(q)

def main():
    p=argparse.ArgumentParser()
    for name in ("stage-receipt","bundle-private","bundle-project","decoder","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--run-id",required=True);p.add_argument("--native-bundle",action="store_true");p.add_argument("--material-bundle",action="store_true");p.add_argument("--mesh-bundle",action="store_true");p.add_argument("--binding-bundle",action="store_true");a=p.parse_args()
    if a.binding_bundle and not a.mesh_bundle:p.error("--binding-bundle requires --mesh-bundle")
    if a.mesh_bundle and not a.material_bundle:p.error("--mesh-bundle requires --material-bundle")
    if a.material_bundle and not a.native_bundle:p.error("--material-bundle requires --native-bundle")
    out=dict(status="INCONCLUSIVE",phase="start",same_export_identity_verified=False,original_payload_exported=False,original_identifiers_exported=False,original_renderer_draw_verified=False,game_runtime=False,physical_phone=False,XAPK=False)
    try:
        with (a.bundle_private/"direct-verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            if a.binding_bundle:
                from tools.white_mesh_batch.wm01_direct_binding_bundle import mesh_history
                mesh_history()
            elif a.mesh_bundle:
                from tools.white_mesh_batch.wm01_direct_mesh_bundle import material_history
                material_history()
            elif a.material_bundle:
                from tools.white_mesh_batch.wm01_direct_material_bundle import native_history
                native_history()
            elif a.native_bundle:direct.android_shader_history()
            else:direct.shader_history()
            stage=json.loads(a.stage_receipt.read_text());stage_gate(stage,a.run_id)
            out["phase"]="direct_shader_serialized_routes"
            distinct.verify(a,out)
            direct.need(out["status"]==distinct.PASS and out["registered_routes"]==33 and out["actual_imported_source_property_count"]==16
                and out["vertex_and_fragment_entrypoints_verified"] is True and out["exact_compiled_serialized_route_sets_verified"] is True
                and out["exact_source_to_engine_route_bijection_verified"] is True and out["used_keyword_flag_mismatches"]==0,"direct_shader_bundle_gate")
            if a.native_bundle:
                from tools.white_mesh_batch.wm01_direct_native_bundle import verify_native
                out["phase"]="direct_native_serialized_payload";verify_native(a,stage,out)
            out.update(status="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_BINDING_BUNDLE" if a.binding_bundle else "OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_MESH_BUNDLE" if a.mesh_bundle else "OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_MATERIAL_BUNDLE" if a.material_bundle else "OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_NATIVE_BUNDLE" if a.native_bundle else PASS,phase="complete",source_only_stage_gate_exact=True,android_shader_bundle_verified=True)
    except Exception as exc:
        out.update(status="INCONCLUSIVE",failure_type=type(exc).__name__,failure_reason=str(exc) if str(exc) in distinct.SAFE|{"direct_shader_stage_gate","direct_shader_bundle_gate","source_shader_history","source_android_shader_history","direct_native_packet","direct_native_stage_gate","direct_native_bundle_extent","direct_native_container","direct_native_payload","direct_material_packet","direct_material_stage","direct_material_bundle","direct_material_source_schema","direct_native_history","direct_material_history","direct_mesh_packet","direct_mesh_stage","direct_mesh_streamed_bundle","direct_mesh_geometry_drift","direct_mesh_layout","direct_mesh_bounds","direct_binding_history","direct_binding_packet","direct_binding_stage","direct_binding_component","direct_binding_drift"} else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_DIRECT_SHADER_BUNDLE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==("OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_BINDING_BUNDLE" if a.binding_bundle else "OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_MESH_BUNDLE" if a.mesh_bundle else "OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_MATERIAL_BUNDLE" if a.material_bundle else "OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_NATIVE_BUNDLE" if a.native_bundle else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
