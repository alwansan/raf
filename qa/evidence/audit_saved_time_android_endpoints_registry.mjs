// Independent safe aggregate checks; official run, job, head and artifact metadata authenticated separately. No original runtime proof.
function eq(a,b){const norm=x=>Array.isArray(x)?x.map(norm):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;return JSON.stringify(norm(a))===JSON.stringify(norm(b))}
function need(x,m){if(!x)throw Error(m)}
function negativeScope(q,keys){for(const k of keys)need(q[k]===false,"scope "+k)}
export function auditAndroid(q,g,stage,b,tear,ed,prior,wf){
  need(q.status==="OBSERVED_SAVED_TIME_ANDROID"&&q.phase==="complete","terminal");
  negativeScope(q,["XAPK","game_runtime","physical_phone","original_payload_exported","original_managed_execution_verified","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected","actual_branch_selection_verified","actual_time_inputs_verified","full_native_state_verified","source_shader_raster_verified","white_mesh_repair_verified"]);
  for(const k of ["measurement_complete","actual_android_vulkan_player","clean_exit","source_active_keys_exact","exact_candidate_input_readback","independent_android_evaluation_repeat_exact","editor_android_saved_time_evaluation_exact","gradient_results_equal","curve_results_equal"])need(q[k]===true,k);
  need(q.source_candidate_rows===2&&eq(q.editor_android_samples,{all_sample_bits_exact:true,curve_bit_exact:2,curve_numeric_equal:2,curve_samples:2,finite_float_lanes:10,gradient_bit_exact:2,gradient_numeric_equal:2,gradient_samples:2}),"samples");
  need(eq(q.guest_diagnostics,g)&&eq(g,{android_player:true,api30:true,boot_identity_checked:true,boot_resource_loaded:true,curve_samples:2,exact_unity_version:true,gradient_samples:2,graphics_multi_threaded:false,guest_error:"none",guest_phase:"complete",guest_status:"OBSERVED",independent_construction:true,lavapipe_device:true,linear:true,run_identity_matches:true,vulkan_backend:true}),"guest");
  for(const [kind,f,i] of [["curves",60,16],["gradients",39,20]]){let x=q.active_key_readback[kind];need(x.all_source_members_exact===true&&x.same_mismatch_census===true,kind);for(const k of ["first","second","independent"])need(eq(x[k],{float_members:f,float_mismatches:0,integer_members:i,integer_mismatches:0}),"readback "+kind+k)}
  need(eq(ed,prior)&&ed.actual_android_player===false&&ed.gradient_results_equal===true&&ed.curve_results_equal===true,"editor replay");
  need(stage.status==="PREPARED_SAVED_TIME_ANDROID"&&stage.same_run_editor_receipt_exact===true&&stage.source_candidate_rows===2&&stage.source_active_keys_exact===true&&stage.single_threaded_mobile_rendering_requested===true&&stage.graphics_jobs_disabled_requested===true,"stage");
  need(b.status==="OBSERVED_AUTHORED_PLAYER_BUILD"&&b.apk_present===true&&b.build_receipt_present===true&&b.child_exit===0&&b.wrapper_guard_exact===true&&b.original_assets_loaded===false&&b.run_id==="47908481242-1"&&b.build.run_id===b.run_id&&b.build.apk_bytes===12362580&&b.build.android_vulkan_only===true&&b.build.android_gles3_only===false&&b.build.x86_64_enum===true&&b.build.linear===true&&b.build.probe_mode==="boot"&&b.build.unity_version==="2021.3.45f2","build");
  need(eq(tear,{fatal_signal_count:0,java_fatal_count:0,mode:"baseline",process_exit_observed:true,signal_numbers:[]}),"teardown");
  let lines=wf.split("\n"),i=lines.findIndex(s=>s.includes("name: Prepare private player with")),j=lines.findIndex((s,k)=>k>i&&s.includes("name: Build private Vulkan-only")),z=lines.findIndex(s=>s.includes("name: Clean all private original shader"));need(i>=0&&j>i&&z>j,"workflow");
  const stageText=lines.slice(i,j).join("\n"),final=lines.slice(z).join("\n");
  need(!stageText.split("\n").some(s=>/sudo rm -rf/.test(s)&&/wm01-runtime-(project|private)(\s|$)/.test(s))&&["Assets/Resources/Wm01ActiveKeys.json","Assets/Resources/Wm01SavedTimes.json","wm01-runtime-private/active-key-input-private.json","wm01-runtime-project/Packages","wm01-runtime-project/ProjectSettings"].every(k=>stageText.includes("test -f "+k)||stageText.includes("test -f wm01-runtime-project/"+k)||stageText.includes("test -d "+k))&&final.includes("if: always()")&&final.includes("sudo rm -rf wm01-runtime-private wm01-runtime-project"),"cleanup correction");
  return {gradient_bit_exact:2,curve_bit_exact:2,float_lanes:10,active_key_members:135,actual_android_diagnostic:true,source_shader_raster:false,game_runtime:false};
}
export function auditEndpoints(q,r,prior){
  need(eq(r,prior)&&r.new_dataflow_proof===false,"residual replay");
  negativeScope(q,["complete_write_coverage","new_dataflow_proof","runtime_identity_verified"]);
  need(q.scope==="exact_scalar_vector_metadata_endpoints_selected_methods_only"&&q.unresolved_matching_field_operands===0&&eq(q.evaluate_endpoint_counts,[0,4,1,0,3,0,0,0,0,1,0]),"endpoint partition");
  need(q.fields.length===5&&q.direct_scalar_getters.length===1,"endpoints");
  let rows=q.fields,zero=Array(9).fill(0),unknown=[1,0,0,0,0,0,0,0,0];
  need(rows.filter(x=>x.vector===false).length===4&&rows.filter(x=>x.vector===true).length===1,"types");
  for(const x of rows){need(x.addresses===0&&x.cfg_rejected_write_sites===0&&x.declared_static===false&&x.evaluate_sites===(x.vector?3:1)&&eq(x.write_origin_counts,x.writes?unknown:zero),"field origin")}
  const sig=rows.map(x=>[x.vector,x.reads,x.writes]).sort((a,b)=>Number(a[0])-Number(b[0])||a[1]-b[1]);need(eq(sig,[[false,1,0],[false,1,0],[false,1,0],[false,2,1],[true,3,1]]),"field partition");
  need(eq(q.direct_scalar_getters[0],{body_in_selected_methods:true,cfg_admitted:true,evaluate_sites:1,return_origin_counts:unknown,return_sites:1}),"getter");
  return {exact_scalar_fields:4,exact_vector_fields:1,field_sites:7,direct_scalar_getters:1,unresolved_local_sites:1,unresolved_write_origins:2,unresolved_return_origins:1,complete_write_coverage:false};
}
export function auditWM(c,r){
  for(const q of [c,r])negativeScope(q,["XAPK","game_runtime","physical_phone","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected","white_mesh_repair_verified"]);
  need(c.status==="OBSERVED_COLOR_COLLECTION_USES"&&c.phase==="complete"&&c.measurement_complete===true&&c.original_saved_dependency_receipt_reproduced===true&&c.original_saved_empty_list_roots===2,"collection");
  negativeScope(c,["actual_collection_index_verified","actual_curve_value_verified","original_managed_execution_verified"]);
  const x=c.list_use_provenance;negativeScope(x,["actual_collection_mutation_verified","alias_complete"]);need(x.direct_reference_methods_without_admitted_call===2&&x.distinct_referencing_methods===5&&x.exact_direct_list_receiver_sites===12&&x.exact_field_reference_sites===14&&eq(x.reference_opcode_counts,{Ldfld:13,Stfld:1}),"list census");
  need(x.call_operand_rows.length===5,"row count");const cats=["known_read","known_mutation_or_reorder","direct_argument_escape","nested_expression","unresolved_receiver_api"];for(let i=0;i<5;i++){let a=x.call_operand_rows[i];need(a.category===cats[i]&&a.sites===[12,0,0,6,0][i]&&a.distinct_methods===[3,0,0,3,0][i]&&a.named_lifecycle_sites===[1,0,0,1,0][i]&&a.constructor_sites===0&&eq(a.public_list_apis,i===0?{get_Count:1,get_Item:11}:{}),"list row")}
  need(r.status==="OBSERVED_SAVED_ROOT_REGISTRY_ROUTES"&&r.phase==="complete"&&r.measurement_complete===true&&r.original_hierarchy_receipt_reproduced===true&&r.actual_script_execution_verified===false,"registry");
  let p=r.registry_route_provenance;negativeScope(p,["both_script_roots_share_serialized_owner","live_resource_load_verified","prefab_instantiation_verified","registry_scan_limit_reached"]);need(p.complete_registry_scan===true&&eq(p.registry_class_census,{})&&eq(p.registry_decode_census,{})&&eq(p.pointer_resolution_census,{})&&p.root_rows.length===2,"empty registry census");
  for(let i=0;i<2;i++){let v=p.root_rows[i];need(v.body_bytes===[6552,6604][i]&&v.attached_game_object_is_hierarchy_root===(i===0)&&v.script_and_hierarchy_share_owner===true&&v.distinct_matching_registries===0&&v.distinct_registry_owners===0&&eq(v.exact_registry_route_counts,{})&&eq(v.selected_scene_registry_route_counts,{})&&v.hierarchy_owner_is_selected_scene_owner===false&&v.script_owner_is_selected_scene_owner===false,"registry row")}
  return {list_reads:12,list_stores:1,alias_complete:false,registry_objects_observed:0,scope:"82 authenticated serialized owners only; vacuous complete scan, not full resource or prefab absence"};
}
