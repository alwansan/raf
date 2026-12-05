// Independent bounded aggregate checks; not a raw asset, runtime raster or game admission.
// Usage: node qa/evidence/audit_wm_sample_import_gt_marker.mjs wm prior.json stage.json integrated.json import.json
// Or: node qa/evidence/audit_wm_sample_import_gt_marker.mjs gt marker.json
import {readFileSync} from "node:fs";
function canonical(x){if(Array.isArray(x))return x.map(canonical);if(x&&typeof x==="object")return Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])]));return x;}
function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b));}
function auditWM(p,s,i,r){
 const yes=(a,keys)=>keys.every(k=>a[k]===true),no=(a,keys)=>keys.every(k=>a[k]===false);
 const passCounts=[80,156,32,80,40,120,16],ioCounts=[80,156,4,80,40,120,4];
 const sum=a=>a.reduce((x,y)=>x+y,0);
 const rows=i.rows,arms=r.arms,obs=s.sample_observations;
 const baseFields=["scene_loaded","renderer_anchor_exact","filter_anchor_exact","scene_guid_exact","mesh_identity_exact","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","tracked_asset_bytes_exact","candidate_shader_supported"];
 const checks={
  stage:s.status==="PREPARED_FOUR_TRACED_SAMPLE_SCENES"&&s.phase==="complete"&&yes(s,["batch_staged","candidate_same_run_exact","source_owners_rehashed","new_sample_input_rehashed","new_sample_input_verified","new_same_instance_trace_exact"])&&s.batch_cases===4&&s.batch_payload_files===52&&s.batch_texture_targets===13&&s.batch_retained_scene_counts.length===4&&s.batch_retained_scene_counts.every(x=>x.renderer_filter_yaml_exact===true&&x.scene_documents>0&&x.pruned_child_edges>=0&&x.pruned_components>=0)&&no(s,["XAPK","game_runtime","production_modified","original_payload_exported","white_mesh_repair_verified","full_mip_runtime_parity"]),
  prior_replay:p.status==="OBSERVED_NEW_SECOND_SHADER_SAMPLE_GRAPH_AND_PAYLOAD"&&Object.keys(p).filter(k=>k!=="status").every(k=>eq(p[k],s[k])),
  candidate:i.status==="OBSERVED_INTEGRATED_ORIGINAL_ROUTES"&&i.phase==="complete"&&yes(i,["bundle_built","properties_exact","subshader_topology_exact","original_shader_programs_installed"])&&no(i,["XAPK","game_runtime","physical_phone","original_payload_exported","engine_routes_verified","authored_shader_bodies","svc_used"])&&i.compiler_errors===0&&i.requested===524&&i.rejected===0&&i.exact_vertex_keys===524&&i.exact_fragment_keys===524&&i.decoded_pairs===524&&i.source_compatible_pairs===524&&i.source_named_graph_exact_pairs===524&&i.source_exact_io_pairs===484&&i.control_builds.length===4&&i.control_builds.every((x,j)=>x.ordinal===j&&x.built===true&&x.compiler_errors===0),
  candidate_passes:rows.length===7&&rows.every((x,j)=>x.ordinal===j&&x.combined_fragment_table===true&&x.ambiguous_pairs===0&&x.decoded_pairs===passCounts[j]&&x.compatible_pairs===passCounts[j]&&x.named_graph_exact_pairs===passCounts[j]&&x.exact_io_pairs===ioCounts[j]&&["vertex_keys","fragment_keys"].every(k=>{let v=x[k];return v.expected===passCounts[j]&&v.observed===v.expected&&v.exact_matches===v.expected&&["active_non_source_names","flag_mismatches","missing","missing_declared_flags","unexpected"].every(f=>v[f]===0);}))&&sum(rows.map(x=>x.decoded_pairs))===524&&sum(rows.map(x=>x.exact_io_pairs))===484,
  receipt:r.status==="OBSERVED_FOUR_TRACED_SAMPLE_EDITOR_IMPORT_ABA"&&r.phase==="complete"&&r.actual_editor_child_exit===0&&r.verified_cases===4&&r.actual_editor_arms===12&&r.editor_arm_count===12&&arms.length===12&&yes(r,["actual_material_shader_aba_verified","private_payload_unchanged","rollback_bytes_exact"])&&no(r,["XAPK","full_original_scene_import_verified","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"]),
  arm_graph:obs.length===4&&arms.length===12&&arms.every((a,j)=>{const k=Math.floor(j/3),o=obs[k];return a.case_index===k&&a.name===["A","B","A_rollback"][j%3]&&yes(a,baseFields)&&a.candidate_shader_error===false&&a.ordered_materials_exact===1&&a.saved_keyword_rows_exact===1&&a.shader_references_exact===1&&eq(a.shader_slot_exact,[true])&&a.texture_slot_rows_exact===9&&a.texture_slot_rows_expected===9&&a.physical_texture_targets_exact===o.material_slot_counts.nonnull_pointer_uv_physical_exact&&a.hierarchy_depth*3===o.hierarchy_local_vectors_expected&&a.local_trs_vectors_exact===o.hierarchy_local_vectors_exact}),
  rollback:arms.length===12&&[0,1,2,3].every(k=>eq(arms[k*3],{...arms[k*3+2],name:"A"})&&eq(arms[k*3],{...arms[k*3+1],name:"A"}))
 };
 return {checks,admitted:Object.values(checks).every(Boolean),strictIO:484,compatibleNotExactIO:40,editorArms:arms.length,textureSlotObservations:sum(arms.map(x=>x.texture_slot_rows_exact)),physicalTextureObservations:sum(arms.map(x=>x.physical_texture_targets_exact)),localTRSExactObservations:sum(arms.map(x=>x.local_trs_vectors_exact)),localTRSExpectedObservations:sum(arms.map(x=>x.hierarchy_depth*3))};
}
function auditGT(g){
 const masks=Array.from({length:16},(_,j)=>2*j+1),paired=[1,3,5,7,17,19,21,23],rows=g.route_reports;
 const checks={
  scope:g.status==="OBSERVED_ORIGINAL_TRANSLATED_PASS0_MARKER_COMPILER_ABI"&&g.phase==="complete"&&g.source_unchanged===true&&g.all_16_marker_interfaces_exact===true&&["XAPK","device","native_camera_marker_observed","original_fragment_identity_proven","original_identifiers_exported","original_payload_exported","original_runtime_keyword_route_verified","production"].every(k=>g[k]===false),
  population:g.source_owners===82&&g.source_materials===1556&&g.source_materials_selected===3&&g.source_scene_owners_selected===2&&g.source_shader_weight===5883&&g.exact_program_population_candidates===1&&g.weight_partition_candidates===1&&g.program_states.roundtrip_vulkan11_valid===58,
  masks:rows.length===16&&eq(rows.map(x=>x.mask).sort((a,b)=>a-b),masks)&&g.paired_exact===8&&g.projected_candidate_exact===8&&rows.filter(x=>x.partition==="paired").length===8&&rows.filter(x=>x.partition==="projected_candidate").length===8&&rows.every(x=>x.partition===(paired.includes(x.mask)?"paired":"projected_candidate")),
  interface:rows.every(x=>x.state==="exact_original_interface_plus_marker"&&x.original_interface_exact===true&&x.marker_extension_exact===true&&x.marker_location===0&&x.vertex_original_locations===7+Number(Boolean(x.mask&2))+Number(Boolean(x.mask&16))&&x.fragment_original_locations===5+Number(Boolean(x.mask&2))+Number(Boolean(x.mask&4))+Number(Boolean(x.mask&16)))&&eq(g.route_counts,{exact_original_interface_plus_marker:16})
 };
 return {checks,admitted:Object.values(checks).every(Boolean),routes:rows.length};
}
const [mode,...paths]=process.argv.slice(2);
if(!((mode==="wm"&&paths.length===4)||(mode==="gt"&&paths.length===1)))throw Error("Expected wm with four receipts or gt with one receipt");
const inputs=paths.map(p=>JSON.parse(readFileSync(p,"utf8")));
const result=mode==="wm"?auditWM(...inputs):auditGT(...inputs);
console.log(JSON.stringify(result,null,2));if(!result.admitted)process.exitCode=1;
