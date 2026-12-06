// Independent aggregate-only lab audit. Authenticate official job, head and artifact metadata separately.
// Usage: node qa/evidence/audit_wm01_indexed_returns.mjs WM_LOG WM_PRIOR_JSON GT_PRIOR_JSON
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,gp){
 const p=wp.observation.lifecycle_return_provenance,u=w.indexed_return_provenance;
 need(wp.run_id===47677504086&&wp.job_id===146170604848&&wp.head_sha==="5155220616480f7a73e00e290dcff88fcd8ef6b3"&&wp.conclusion==="success"&&wp.observation.status==="OBSERVED_COLOR_LIFECYCLE_RETURNS"&&wp.observation.original_runtime_numeric_value_verified===false&&p.total_return_sites===8&&p.exact_return_expressions===2&&p.distinct_new_return_fields===0,"WM prior");
 need(w.status==="OBSERVED_COLOR_INDEXED_RETURNS"&&w.phase==="complete"&&w.measurement_complete===true&&w.ordinal===4&&["XAPK","game_runtime","physical_phone","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified"].every(k=>w[k]===false),"WM scope");
 need(u.total_return_sites===8&&u.prior_exact_returns===2&&u.newly_recovered_returns===6&&u.exact_return_expressions===8&&u.prior_exact_returns_preserved===true&&u.original_array_values_verified===false&&u.original_runtime_values_admitted===false&&u.provider_rows.length===2&&p.provider_rows.length===2,"WM totals");
 for(let i=0;i<2;i++){
  const a=u.provider_rows[i],b=p.provider_rows[i];
  need(a.primary_field===[0,2][i]&&a.primary_field===b.primary_field&&a.provider_group===[0,6][i]&&a.provider_group===b.provider_group&&a.total_return_sites===b.total_return_sites&&a.total_return_sites===4&&a.prior_exact_returns===b.exact_return_expressions&&a.prior_exact_returns===1&&a.newly_recovered===3&&a.exact_return_expressions===4&&a.actual_index_and_branch_verified===false&&a.return_sites.length===4&&b.return_sites.length===4,"WM row "+i);
  for(let j=0;j<4;j++){const x=a.return_sites[j],y=b.return_sites[j];need(x.bounded_expression_exact===true&&x.newly_recovered===!y.bounded_expression_exact,"WM prior partition");if(y.bounded_expression_exact){need(eq(x.expression,y.expression)&&eq(x.operations,y.operations),"WM preserved fallback")}else{const head=i?["call",3,"curve","UnityEngine.AnimationCurve::Evaluate","virtual",true,false,true]:["call",7,"color","UnityEngine.Gradient::Evaluate","virtual",true,true,false];need(eq(x.expression,[...head,["array_ref",["arg",1],["i32","literal"]],["field",14+i*3+j,"float",["this"]]])&&eq(x.operations,{arg:1,array_ref:1,call:1,field:1,i32:1,this:1}),"WM indexed ordered operands")}}
 }
 const f=u.additional_return_fields;
 need(u.distinct_new_fields===6&&f.length===6&&f.every((x,i)=>x.anonymous_field===14+i&&x.definition_count===1&&x.framework_type_category==="float"&&x.field_type==="float"&&x.operand_type==="float"&&x.address_sites===0&&x.constructor_stores===0&&x.distinct_writer_methods===1&&x.store_sites===[2,1,1,2,1,1][i]&&x.this_receiver_stores===x.store_sites&&x.named_lifecycle_stores===x.store_sites&&x.metadata_serialization_candidate===false&&x.finite_literal_stores===0&&x.writer_expression_counts.bounded_stack_graph_complete===x.store_sites),"WM float field census");
 need(f[0].writer_expression_counts.arithmetic===2&&f[0].writer_expression_counts.numeric_literal===2&&f.slice(1,3).every(x=>x.writer_expression_counts.api_math===1&&x.writer_expression_counts.numeric_literal===2)&&f[3].field_root_store_sites===2&&f.slice(4).every(x=>x.writer_expression_counts.api_scene_engine_state===2&&x.writer_expression_counts.api_vector_matrix===2&&x.writer_expression_counts.virtual_dispatch_unproved===3),"WM producer category contrast");
 need(gp.run===47677596639&&gp.job===146170885992&&gp.head==="c1b64b82e62aafd404cc0e5a9d68b13afa855604"&&gp.conclusion==="success"&&gp.controls_total===443&&gp.scene_association_verified===false&&gp.runtime_reachability_verified===false&&gp.actual_sh_values_verified===false,"GT pinned prior");
 const a=gp.observed.palette_gradient_arrays_diagnostic;
 need(a.time_fields.length===3&&eq(a.time_fields.map(x=>x.stores.length),f.slice(0,3).map(x=>x.store_sites))&&a.endpoints.length===1&&a.endpoints[0].evaluations.every((x,i)=>x.time===i+1&&x.access.index_class===i+1&&x.access.element_match===2),"GT structural comparison");
 return ["STATIC_EIGHT_OF_EIGHT_INDEXED_RETURN_SHAPES_NOT_RUNTIME_VALUES","GT_WM_GRADIENT_STRUCTURAL_OVERLAP_ONLY_NO_IDENTITY_JOIN"];
}
const [wl,wp,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_INDEXED_RETURNS'),JSON.parse(wp),JSON.parse(gp))));
