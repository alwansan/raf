// Independent aggregate gate for the WM saved-return dependency. No original payload or runtime claim.
// Separately verify official run/head/job, steps, marker and artifact digest before admission.
import {readFileSync} from 'node:fs';
export function auditPrior(s,t,a) {
  const need=(v,m)=>{if(!v)throw Error(m)};
  const ids=[[s,47879412313,146839794255,"55c6bdb86527645124c6accb6c7f27df9bae125b",16088510031,"1199f799608a4f81993e6e1d0350595afa48aa6920d0c6249861db2fe75ff0aa"],[t,47883522977,146854323900,"c950b1dc0e2f2f719a482880186b33e3cca37e34",16089013699,"9f8a4e4eefdc6e24e31a93bf3517ce2da28a7ff05b299a21f32014340ab5ecfb"],[a,47885854026,146862606233,"3e5336fd3b76bb7985e2bec41a32e2ab1e47429c",16090546859,"7405c757de7e8ace59362c1d072736254ea11be36b4c990d6fbf0b3906ce84c6"]];
  for(const [r,run,job,head,id,digest] of ids) {
    need(r.run_id===run&&r.job_id===job&&r.head_sha===head&&r.conclusion==="success","prior identity");
    need(r.artifact.id===id&&r.artifact.digest==="sha256:"+digest&&r.artifact.zip_opened===false,"prior artifact");
    for(const k of ["XAPK","game_runtime","physical_phone","original_payload_exported","original_managed_execution_verified","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified"])need(r.observation[k]===false,"prior scope "+k);
  }
  const so=s.observation,to=t.observation,ao=a.observation;
  need(so.status==="OBSERVED_COLOR_SAVED_SELECTORS"&&so.phase==="complete"&&so.exact_saved_selectors===4&&so.source_saved_array_returns===4&&so.source_saved_fallback_returns===0&&so.same_saved_selectors_across_roots===true&&so.same_saved_selectors_between_providers===true&&so.actual_branch_selection_verified===false&&so.actual_time_inputs_verified===false&&so.original_scene_selected===false,"selector admission");
  need(so.selector_rows.length===4,"selector rows");
  for(const n of [6552,6604])for(const p of ["B_curve_array","C_gradient_array"]){const rs=so.selector_rows.filter(x=>x.body_bytes===n&&x.path===p);need(rs.length===1&&rs[0].state==="exact_saved_int32"&&rs[0].target_ordinal===0&&rs[0].saved_selector_in_switch_range===true&&rs[0].saved_selector_value_exact===true&&rs[0].saved_array_index_in_bounds===true&&rs[0].selected_return_kind==="array","selector row");}
  need(to.status==="OBSERVED_COLOR_SAVED_TIME_INPUTS"&&to.phase==="complete"&&to.exact_saved_time_inputs===2&&to.exact_saved_normalized_candidates===2&&to.time_rows_attempted===4&&to.time_input_rows.length===4&&to.path_state_counts.exact_saved_finite_float32===2&&to.path_state_counts.outside_exact_prefix===2&&JSON.stringify(to.same_saved_inputs_across_roots)==="[false,false]"&&to.actual_branch_selection_verified===false&&to.actual_time_inputs_verified===false&&to.original_scene_selected===false,"time admission");
  for(const n of [6552,6604])for(const i of [0,1]){const rs=to.time_input_rows.filter(x=>x.body_bytes===n&&x.anonymous_input===i);need(rs.length===1,"time row");const r=rs[0];need(r.state===(n===6552?"outside_exact_prefix":"exact_saved_finite_float32"),"time state");if(n===6604)need(r.normalized_finite===true&&r.normalized_unit_interval===true&&r.raw_unit_interval===true,"time range");}
  need(ao.status==="OBSERVED_ACTIVE_KEYS_ANDROID"&&ao.phase==="complete"&&ao.actual_android_vulkan_player===true&&ao.editor_android_active_evaluation_exact===true&&ao.independent_android_evaluation_repeat_exact===true&&ao.clean_exit===true&&ao.source_active_keys_exact===true&&ao.full_native_state_verified===false&&ao.source_shader_raster_verified===false,"Android admission");
  need(ao.editor_android_grid.all_sample_bits_exact===true&&["gradient_bit_exact","curve_bit_exact","gradient_samples","curve_samples","gradient_numeric_equal","curve_numeric_equal"].every(k=>ao.editor_android_grid[k]===51),"grid");
  return {prior_saved_selector_rows:4,available_nested_candidates_by_root:{6552:0,6604:2},prior_android_grid_samples:102,actual_runtime_time_proof:false};
}
export function auditFinal(q,prior) {
  const need=(v,m)=>{if(!v)throw Error(m)};
  need(q.status==="OBSERVED_SAVED_RETURN_TIME_DEPENDENCY"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_saved_time_receipt_reproduced===true&&q.original_android_active_key_grid_receipt_checked===true,"terminal admission");
  for(const k of ["original_scene_selected","actual_branch_selection_verified","actual_time_inputs_verified","original_runtime_numeric_value_verified","original_managed_execution_verified","original_scene_repair_verified","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified","XAPK"])need(q[k]===false,"scope "+k);
  const rows=q.selected_return_time_rows;need(Array.isArray(rows)&&rows.length===4&&q.exact_saved_return_time_dependencies===4,"row count");
  const allowed={B_curve_array:["raw_nested_saved_candidate","transform_derived_raw"],C_gradient_array:["normalized_nested_saved_candidate","transform_derived_inverse_lerp"]};
  let transform=0,available=0;
  for(const provider of Object.keys(allowed)){
    const r=rows.filter(x=>x.provider===provider);
    need(r.length===2&&new Set(r.map(x=>x.body_bytes)).size===2&&r.every(x=>[6552,6604].includes(x.body_bytes)),"root partition");
    need(allowed[provider].includes(r[0].dependency)&&r[0].dependency===r[1].dependency,"provider dependency");
    for(const x of r){
      need(Object.keys(x).sort().join(",")==="actual_time_input_verified,body_bytes,dependency,provider,requires_scene_transform_inputs,saved_nested_candidates_available","row schema");
      const dep=x.dependency.startsWith("transform_");
      need(x.requires_scene_transform_inputs===dep&&x.actual_time_input_verified===false&&x.saved_nested_candidates_available===(dep?0:prior.available_nested_candidates_by_root[x.body_bytes]),"availability partition");
      transform+=Number(dep);available+=Number(x.saved_nested_candidates_available>0);
    }
  }
  need(q.transform_dependent_rows===transform&&q.rows_with_nested_candidates===available&&transform===2*(2-available),"aggregate partition");
  return {classification:"SAVED_RETURN_DEPENDENCY_ONLY",transform_dependent_rows:transform,rows_with_nested_candidates:available,unproved_nested_rows:available,actual_runtime_time_proof:false};
}
function fixture(b,c){let rows=[];for(const [p,k] of [["B_curve_array",b?"transform_derived_raw":"raw_nested_saved_candidate"],["C_gradient_array",c?"transform_derived_inverse_lerp":"normalized_nested_saved_candidate"]])for(const n of [6552,6604]){let tr=k.startsWith("transform_");rows.push({body_bytes:n,provider:p,dependency:k,saved_nested_candidates_available:tr?0:n===6604?2:0,requires_scene_transform_inputs:tr,actual_time_input_verified:false})}return {status:"OBSERVED_SAVED_RETURN_TIME_DEPENDENCY",phase:"complete",measurement_complete:true,original_saved_time_receipt_reproduced:true,original_android_active_key_grid_receipt_checked:true,original_scene_selected:false,actual_branch_selection_verified:false,actual_time_inputs_verified:false,original_runtime_numeric_value_verified:false,original_managed_execution_verified:false,original_scene_repair_verified:false,game_runtime:false,physical_phone:false,original_payload_exported:false,white_mesh_repair_verified:false,XAPK:false,selected_return_time_rows:rows,exact_saved_return_time_dependencies:4,transform_dependent_rows:2*(Number(b)+Number(c)),rows_with_nested_candidates:2-Number(b)-Number(c)}}
if(process.argv[1]?.endsWith('audit_wm_saved_return_time_dependency.mjs')){try{if(process.argv.length<5||process.argv.length>6)throw Error('Usage: node qa/evidence/audit_wm_saved_return_time_dependency.mjs SELECTOR.json TIME.json ANDROID.json [FINAL_OBSERVATION.json]');const r=process.argv.slice(2).map(p=>JSON.parse(readFileSync(p,'utf8')));const p=auditPrior(...r.slice(0,3));console.log(JSON.stringify(r.length===4?auditFinal(r[3],p):{prior:p,authored_partitions:[fixture(false,false),fixture(false,true),fixture(true,false),fixture(true,true)].map(q=>auditFinal(q,p))},null,2));}catch(e){console.error(String(e));process.exitCode=1;}}
