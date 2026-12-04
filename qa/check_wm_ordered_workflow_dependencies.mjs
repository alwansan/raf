// Static authored workflow dependency-boundary check; not an actual package install or unittest run.
function extractCheckout(src){
 const m=src.match(/^[ \t]*sparse-checkout:\s*\|\n((?:[ \t]+[^\n]+\n)+?)(?=[ \t]*- name:)/m);
 if(!m)throw Error("checkout_block");
 return m[1].split("\n").map(x=>x.trim()).filter(Boolean);
}
function check(src,refPaths){
 const paths=extractCheckout(src);
 const pins=["PyYAML==6.0.3","Pillow==11.3.0","UnityPy==1.23.0"];
 const missing=refPaths.filter(p=>!paths.some(q=>p===q||p.startsWith(q+"/")));
 const absent=pins.filter(p=>!src.split("\n").some(l=>l.includes("python3 -m pip install")&&l.includes(p)));
 const importTests=["test_d_android_mesh_player","test_d_android_native_runtime","test_d_android_mesh_gpu_contract"];
 return {missing_paths:missing,missing_pins:absent,tests_retained:importTests.every(t=>src.includes("tools.white_mesh_batch."+t)),no_lfs:/^\s+lfs: false$/m.test(src),no_persisted_credentials:/^\s+persist-credentials: false$/m.test(src)};
}
const refPaths=[
  "android-port/Experiments/ExportLineage",
  "scripts",
  "tests",
  "config",
  "tools/gt_shader_fanout",
  "tools/gt_active_dummy_graphs",
  "tools/gt_distinct_active_rank_recovery",
  "tools/gt_distinct_rank_candidate",
  "tools/gt_distinct_rank_texture_closure",
  "tools/gt_top_engine_cohort_payload",
  "tools/gt_top_engine_mip_import",
  "tools/gt_distinct_rank_mip_import",
  "tools/gt_distinct_rank_material_admission",
  "tools/gt_distinct_rank_scene_draw",
  "tools/gt_distinct_rank_owner_closure",
  "tools/gt_distinct_rank_expanded_cohort",
  "tools/gt_distinct_rank_visibility_probe",
  "tools/gt_distinct_rank_natural_lod",
  "tools/gt_distinct_rank_integration_scope",
  "tools/gt_distinct_rank_provider_closure",
  "tools/gt_distinct_rank_provider_twelve",
  "tools/gt_distinct_rank_provider_twentyfour",
  "tools/gt_distinct_rank_shared_texture_export",
  "tools/gt_distinct_rank_extra_texture_refs",
  "tools/gt_distinct_rank_native_clones",
  "tools/gt_distinct_rank_android_bundle",
  "tools/gt_rank2_postvendor_admission",
  "tools/gt_rank2_production_stage",
  "tools/gt_rank2_adapter_editor",
  "tools/gt_rank2_native_transfer",
  "tools/gt_rank2_b46_native_admission",
  "tools/gt_rank2_b46_missing_guid",
  "tools/gt_rank2_b46_provenance",
  "tools/white_mesh_batch",
  "clients/WHITE_MESH",
  "tools/gt_distinct_rank_admission_probe",
  "clients/GT/sessions/20261129-top-material-engine-context",
  "tools/gt_top_original_renderer",
  "tools/gt_top_resource_closure",
  "tools/gt_original_light_hierarchy",
  "tools/gt_remaining_scene_lighting"
];
export {extractCheckout,check,refPaths};
