// Independent safe aggregate audit. Authenticate official job/commit, log markers and artifact metadata separately.
import {readFileSync} from 'node:fs';
function eq(a,b){const norm=x=>Array.isArray(x)?x.map(norm):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;return JSON.stringify(norm(a))===JSON.stringify(norm(b))}
export function verifyWM(q,prep,t){
  const n=(b,m)=>{if(!b)throw Error(m)};
  const scope=x=>["XAPK","game_runtime","physical_phone","original_payload_exported","original_managed_execution_verified","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified","actual_branch_selection_verified","actual_time_inputs_verified","original_scene_selected"].every(k=>x[k]===false);
  n(scope(q)&&scope(t),"scope");
  n(q.status==="OBSERVED_SAVED_TIME_EDITOR_EVALUATION"&&q.phase==="complete"&&q.measurement_complete===true&&q.actual_android_player===false&&q.source_candidate_rows===2&&q.gradient_samples===2&&q.curve_samples===2&&q.finite_float_lanes===10&&q.exact_candidate_input_readback===true&&q.active_source_keys_exact===true&&q.independent_repeat_exact===true&&typeof q.gradient_results_equal==="boolean"&&typeof q.curve_results_equal==="boolean","editor");
  n(prep.status==="PREPARED_SAVED_TIME_EVALUATION"&&prep.phase==="prepared"&&prep.source_receipt_reproduced===true&&prep.source_key_schema_reproduced===true&&prep.source_candidate_rows===2&&prep.unavailable_root_rows===2&&prep.actual_time_inputs_verified===false,"stage");
  n(eq(prep.active_projection_census,{curve_keys:10,gradient_alpha_keys:6,gradient_color_keys:11,gradient_mode_mappings:2,post_wrap_mappings:4,pre_wrap_mappings:4}),"key census");
  n(t.status==="OBSERVED_TRANSFORM_TIME_API"&&t.phase==="complete"&&t.measurement_complete===true&&t.original_time_receipt_reproduced===true,"transform");
  const x=t.transform_time_provenance;n(x.distinct_private_scene_field_roots===true&&x.exact_normalization_dependencies===2&&x.exact_public_api_calls===12&&x.unresolved_api_calls===0&&x.same_public_call_topology===true&&x.rows.length===2,"transform partition");
  const topology=["call","UnityEngine.Vector3::Dot","vector_matrix","direct",["call","UnityEngine.Vector3::op_UnaryNegation","vector_matrix","direct",["call","UnityEngine.Transform::get_forward","scene_engine_state","virtual",["call","UnityEngine.Component::get_transform","other_unity","virtual",["scene_field"]]]],["call","UnityEngine.Transform::get_up","scene_engine_state","virtual",["call","UnityEngine.Component::get_transform","other_unity","direct",["this"]]]];
  for(let i=0;i<2;i++){let r=x.rows[i];n(r.normalized_writer_ordinal===15+i&&r.raw_writer_ordinal===18+i&&r.distinct_literal_bounds===true&&r.finite_literal_bounds===true&&r.exact_raw_writer_dependency===true&&r.exact_public_api_count===6&&r.unresolved_api_count===0&&eq(r.call_topology,topology),"transform row");}
  return {editor_candidates:2,gradient_equal:q.gradient_results_equal,curve_equal:q.curve_results_equal,transform_api_sites:12,android:false,game_runtime:false};
}
export function verifyGT(q,old,prior){
  const n=(b,m)=>{if(!b)throw Error(m)};
  n(eq(old,prior)&&eq(q.baseline_operand,prior.operand_diagnostic)&&q.exact_prior_aggregate_replayed===true&&q.providers_rehashed===151,"exact replay");
  n(["XAPK","device","production","runtime_reachability_verified"].every(k=>q[k]===false),"scope");
  const d=q.cfg_delta,b=q.baseline_operand,c=q.cfg_operand;
  n(d.scope==="bounded_acyclic_reachable_predecessor_origin_categories"&&d.admitted_methods===9&&d.rejected_methods===2&&d.runtime_object_identity_verified===false&&d.whole_cfg_value_dataflow_verified===false,"cfg scope");
  const sums=a=>a[0].map((_,i)=>a.reduce((z,r)=>z+r[i],0));
  function matrix(m,from,to){n(m.length===5&&m.every(r=>r.length===5&&r.every(v=>Number.isInteger(v)&&v>=0))&&eq(m.map(r=>r.reduce((a,b)=>a+b,0)),from)&&eq(sums(m),to),"margins")}
  matrix(d.array_category_transition,sums(b.array_receiver_rows),sums(c.array_receiver_rows));matrix(d.evaluate_category_transition,b.evaluate_receiver_counts,c.evaluate_receiver_counts);
  n(eq(d.array_category_transition,[[0,0,3,0,0],[0,0,0,0,0],[0,0,3,0,0],[3,0,0,0,0],[0,0,0,0,0]])&&eq(d.evaluate_category_transition,[[9,0,0,0,0],[0,3,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0]]),"transition");
  n(eq(d.array_site_admission,[3,6])&&eq(d.evaluate_site_admission,[1,11])&&c.array_sites===9&&c.evaluate_sites===12&&c.bounded_basic_block_proof_only===false&&c.runtime_reachability_verified===false,"admission");
  n(eq(c.array_receiver_rows,Array.from({length:3},()=>[1,0,2,0,0]))&&eq(c.evaluate_receiver_counts,[9,3,0,0,0])&&c.direct_array_argument_sites===6&&eq(c.direct_evaluate_by_array,[0,0,0])&&eq(c.joined_index_rows,Array.from({length:3},()=>[2,2,2,0])),"new counts");
  n(c.consumer_occurrence_transfer_rows.length===9&&c.consumer_occurrence_transfer_rows.every((r,i)=>r.source_mode===b.consumer_occurrence_transfer_rows[i].source_mode&&eq(r.exact_call_parameter_to_evaluate,(i===1||i===4)?[6,6,6]:[0,0,0])),"occurrence transfer");
  return {new_array_relations:3,admitted_array_sites:6,admitted_evaluate_sites:11,unresolved_evaluate_receiver_sites:9,argument_sites:6,original_operand_dataflow_proof:false};
}
if(process.argv[1]?.endsWith('audit_gt_cfg_delta_wm_saved_time.mjs')){try{if(process.argv.length!==8)throw Error('Usage: node qa/evidence/audit_gt_cfg_delta_wm_saved_time.mjs EDITOR.json PREPARED.json TRANSFORM.json CFG.json REPLAY.json PRIOR_OBSERVED.json');const [q,p,t,g,o,r]=process.argv.slice(2).map(p=>JSON.parse(readFileSync(p,'utf8')));console.log(JSON.stringify({wm:verifyWM(q,p,t),gt:verifyGT(g,o,r)},null,2));}catch(e){console.error(String(e));process.exitCode=1;}}
