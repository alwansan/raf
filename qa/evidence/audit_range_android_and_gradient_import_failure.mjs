// Independent safe aggregate gates; verify official job/run/head/artifact identity separately. No actual game state inference.
function eq(a,b){const n=x=>Array.isArray(x)?x.map(n):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,n(x[k])])):x;return JSON.stringify(n(a))===JSON.stringify(n(b))}
function need(x,m){if(!x)throw Error(m)}
export function auditRange(q,prior){
  for(const k of ["XAPK","actual_curve_value_verified","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","physical_phone","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_COLOR_RANGE_LOCAL_FLOW"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_count_consumer_receipt_reproduced===true,"scope");
  need(prior.status==="OBSERVED_COLOR_COUNT_CONSUMER_DETAIL"&&prior.count_consumer_provenance.count_consumer.public_api==="UnityEngine.Random::Range(int,int)"&&prior.count_consumer_provenance.count_consumer.first_result_consumer==="local_store","prior");
  need(eq(q.range_local_provenance,{actual_index_store_execution_verified:false,actual_random_result_verified:false,complete_interprocedural_flow_verified:false,exclusive_range_consumer_counts:{call_argument:6,field_store:1},exclusive_range_direct_index_stores:1,exclusive_range_exact_callee_argument_sites:1,exclusive_range_exact_callee_index_store_sites:0,local_read_sites:7,range_operands:{count_operand_position:"maximum",local_address_taken:false,local_store_sites:1,normal_reaching_definitions_admitted:true,other_operand_shape:"literal_zero"},reaching_definition_counts:{exclusive_range:7}}),"local flow");
  return {static_range:"Range(0,Count)",exclusive_local_loads:7,exact_index_field_stores:1,actual_execution:false};
}
export function auditAndroid(q,g,b,t){
  for(const k of ["XAPK","actual_collection_empty_verified","actual_original_exception_verified","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","physical_phone","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_AUTHORED_EMPTY_LIST_RANGE_ANDROID"&&q.phase==="complete"&&q.authored_control_only===true&&q.actual_android_vulkan_player===true&&q.measurement_complete===true&&q.clean_exit===true&&q.empty_case_equal===true,"scope");
  const expected={empty_index_argument_out_of_range:64,empty_index_other_exception:0,empty_index_success:0,empty_zero:64,nonempty_distinct_indices:3,nonempty_in_bounds:64,nonempty_index_success:64,random_state_restored:true,repeat_exact:true,singleton_index_success:64,singleton_zero:64,trials:64};
  need(eq(q.editor,expected)&&eq(q.android,expected),"case parity");
  need(eq(q.guest_diagnostics,g)&&eq(g,{android_player:true,api30:true,boot_identity_checked:true,boot_resource_loaded:true,curve_samples:0,exact_unity_version:true,gradient_samples:0,graphics_multi_threaded:false,guest_error:"none",guest_phase:"complete",guest_status:"OBSERVED",independent_construction:true,lavapipe_device:true,linear:true,run_identity_matches:true,vulkan_backend:true}),"guest");
  need(b.status==="OBSERVED_AUTHORED_PLAYER_BUILD"&&b.child_exit===0&&b.wrapper_guard_exact===true&&b.original_assets_loaded===false&&b.run_id==="47923689553-1"&&b.build.run_id===b.run_id&&b.build.android_vulkan_only===true&&b.build.x86_64_enum===true&&b.build.unity_version==="2021.3.45f2"&&b.build.apk_bytes===12282064&&b.build.apk_sha256==="d01d1f5791b965851ac91e2ca69b39b013a76a54a062f46fadab2e9821473359","build");
  need(eq(t,{fatal_signal_count:0,java_fatal_count:0,mode:"baseline",process_exit_observed:true,signal_numbers:[]}),"teardown");
  return {empty_zero:64,empty_index_exception:64,singleton_success:64,nonempty_success:64,editor_android_exact:true,actual_original_list_state:false};
}
export function auditImportFailure(log,job,artifactCount){
  need(job.id===146986712534&&job.conclusion==="failure"&&job.steps.length===36&&job.steps.filter(s=>s.conclusion==="success").length===32&&artifactCount===0,"job");
  const step=n=>job.steps.find(s=>s.name===n)?.conclusion;
  need(step("Require existing scoped Unity activation inputs before source or editor preparation")==="success"&&step("Run genuine exporter on fully restored Raft scene/texture/mesh streams")==="success"&&step("Join exact original target to same-instance exported document and compare key values")==="success"&&step("Prepare private isolated original resource and exact managed DLL closure")==="success"&&step("Verify actual editor result and rehash private source and export")==="failure"&&step("Remove all private source and temporary managed tools")==="success","step boundary");
  need(log.includes("##[error]Build failed with exit code 1")&&log.includes("  UNITY_OUTCOME: failure")&&log.includes("GT_GRADIENT_EDITOR_VERIFICATION_INCONCLUSIVE")&&log.includes("GT_MANAGED_LIGHT_PROVIDER_PRIVATE_CLEANUP_PASS")&&!log.some(x=>x.startsWith("GT_GRADIENT_EDITOR_IMPORT_CENSUS ")),"failure markers");
  return {source_export_replayed:true,scoped_activation_gate_passed:true,editor_outcome:"failure",verify_exit:2,specific_root_cause_proved:false,active_import_verified:false,artifact_count:0};
}
