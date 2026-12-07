// Safe aggregate and workflow ordering audit. No original payload or runtime assertion.
function eq(a,b){const norm=x=>Array.isArray(x)?x.map(norm):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;return JSON.stringify(norm(a))===JSON.stringify(norm(b))}
export function auditResidual(r,delta,prior){
  const need=(x,m)=>{if(!x)throw Error(m)};
  need(eq(delta,prior)&&delta.exact_prior_aggregate_replayed===true&&delta.providers_rehashed===151,"prior delta");
  need(r.scope==="immediate_basic_block_producer_shape_not_dataflow"&&r.new_dataflow_proof===false&&r.runtime_identity_verified===false,"scope");
  const rc=["cfg_admitted","instruction_bound","exception_handlers_present","unsupported_transfer_present","backward_branch_present_candidate_only","other_rejection"];
  const pc=["block_boundary_or_no_producer","unsupported_or_bound","argument_other","exact_gradient_argument","local_load","field_other","exact_gradient_field","call_other","exact_gradient_return","array_element","new_object","dup","other"];
  need(eq(r.rejection_categories,rc)&&eq(r.producer_categories,pc),"categories");
  const a=Array.from({length:6},()=>Array(13).fill(0)),e=Array.from({length:6},()=>Array(13).fill(0));
  a[4][5]=3;e[0][6]=4;e[0][8]=1;e[0][9]=3;e[4][4]=1;
  need(eq(r.array_residual_shape,a)&&eq(r.evaluate_residual_shape,e)&&eq(r.evaluate_residual_origin_kinds,[1,8,0,0,0,0,0,0]),"residual partition");
  need(delta.cfg_operand.array_receiver_rows.reduce((n,x)=>n+x[0],0)===3&&delta.cfg_operand.evaluate_receiver_counts[0]===9,"residual baseline");
  return {array_residuals:3,evaluate_residuals:9,admitted_evaluate_producer_shapes:8,backward_branch_candidate_only:4,exact_gradient_field_loads:4,exact_gradient_call_returns:1,array_element_loads:3,local_loads:1,new_dataflow_proof:false};
}
export function auditHierarchy(q){
  const need=(x,m)=>{if(!x)throw Error(m)};
  for(const k of ["XAPK","actual_branch_selection_verified","actual_script_execution_verified","actual_time_inputs_verified","game_runtime","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected","physical_phone","white_mesh_repair_verified"])need(q[k]===false,"scope "+k);
  need(q.status==="OBSERVED_SAVED_ROOT_HIERARCHY"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_saved_return_dependency_receipt_reproduced===true&&q.exact_saved_hierarchies===2&&q.script_instances_in_selected_scene_table===0&&q.same_hierarchy_root===false&&q.root_rows.length===2,"hierarchy aggregate");
  for(let i=0;i<2;i++){const r=q.root_rows[i];need(r.body_bytes===[6552,6604][i]&&r.transform_depth===i+1&&r.phase==="complete"&&r.state==="exact_saved_hierarchy"&&r.owner_crossing_parent_edges===0,"row identity");for(const k of ["exact_script_component_backreference","game_object_saved_active","saved_active_in_hierarchy","saved_enabled_and_active","script_saved_enabled"])need(r[k]===true,"saved "+k);for(const k of ["game_object_in_selected_scene_table","script_in_selected_scene_table","top_transform_in_selected_scene_table"])need(r[k]===false,"table "+k);}
  return {saved_hierarchies:2,selected_scene_table_members:0,same_hierarchy_root:false,live_scene_execution_verified:false};
}
export function auditStagingOrder(workflow){
  const need=(x,m)=>{if(!x)throw Error(m)};
  const lines=workflow.split(/\r?\n/);
  const begin=lines.findIndex(x=>x.includes("name: Prepare private player with verified active keys and saved-time candidates")),end=lines.findIndex((x,i)=>i>begin&&x.includes("name: Build private Vulkan-only skybox diagnostic player"));
  need(begin>=0&&end>begin,"step");
  const step=lines.slice(begin,end).map(x=>x.trim());
  const one=(test,label)=>{let ix=step.map((s,i)=>test(s)?i:-1).filter(i=>i>=0);need(ix.length===1,"unique "+label);return ix[0]};
  const mk=one(s=>s==="mkdir -m 700 wm01-runtime-private","mkdir"),project=one(s=>s.startsWith("mkdir -p wm01-runtime-project/Assets/"),"project"),stage=one(s=>s.startsWith("python3 -B -m tools.white_mesh_batch.wm01_skybox_saved_time_android stage "),"stage"),manifest=one(s=>s.endsWith("> wm01-runtime-project/Packages/manifest.json"),"manifest");
  const deletions=step.map((s,i)=>/^sudo rm -rf /.test(s)&&s.split(/\s+/).some(t=>t==="wm01-runtime-project"||t==="wm01-runtime-private")?i:-1).filter(i=>i>=0);
  need(deletions.length===1,"runtime deletion");
  const del=deletions[0];need(mk<stage&&project<stage&&stage<manifest,"staging order");
  return {destructive_post_stage_cleanup:del>stage&&del<manifest,cleanup_before_creation:del<Math.min(mk,project),staged_project_and_packet_preserved:del<Math.min(mk,project)};
}
export function auditAndroidFailure(editor,stage,job,workflow,lines){
  const need=(x,m)=>{if(!x)throw Error(m)};
  need(editor.status==="OBSERVED_SAVED_TIME_EDITOR_EVALUATION"&&editor.measurement_complete===true&&editor.exact_candidate_input_readback===true&&editor.active_source_keys_exact===true&&editor.gradient_samples===2&&editor.curve_samples===2&&editor.finite_float_lanes===10&&editor.gradient_results_equal===true&&editor.curve_results_equal===true&&editor.actual_android_player===false,"editor");
  need(stage.status==="PREPARED_SAVED_TIME_ANDROID"&&stage.phase==="complete"&&stage.same_run_editor_receipt_exact===true&&stage.source_candidate_rows===2&&stage.source_active_keys_exact===true&&stage.single_threaded_mobile_rendering_requested===true&&stage.graphics_jobs_disabled_requested===true&&stage.game_runtime===false&&stage.physical_phone===false&&stage.XAPK===false,"stage");
  const find=name=>job.steps.filter(s=>s.name===name);
  const status=(name,s)=>{let a=find(name);need(a.length===1&&a[0].conclusion===s,"step "+name)};
  need(job.conclusion==="failure","job failure");
  status("Prepare private player with verified active keys and saved-time candidates","failure");
  for(const name of ["Build private Vulkan-only skybox diagnostic player","Verify private player build and explicit boot mode","Run actual Android Vulkan player saved-time evaluation with layers disabled","Independently compare exact candidate inputs and editor versus Android samples"])status(name,"skipped");
  status("Publish bounded skybox import evidence only","success");status("Clean all private original shader, material, decoder and logs","success");
  const order=auditStagingOrder(workflow);
  need(order.destructive_post_stage_cleanup&&!order.cleanup_before_creation,"destructive order");
  need(lines.filter(x=>x.includes("wm01-runtime-project/Packages/manifest.json: No such file or directory")).length===1,"failure marker");
  return {classification:"POST_STAGE_DESTRUCTIVE_CLEANUP",editor_replayed:true,stage_succeeded:true,android_build_started:false,android_execution_verified:false};
}
