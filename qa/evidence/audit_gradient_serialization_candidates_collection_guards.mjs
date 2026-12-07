// Independent safe aggregate check; authenticate run/job/head/artifact separately. No live proof.
function eq(a,b){const norm=x=>Array.isArray(x)?x.map(norm):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;return JSON.stringify(norm(a))===JSON.stringify(norm(b))}
function need(x,m){if(!x)throw Error(m)}
export function auditCandidates(q,ep,prior){
  need(eq(ep,prior),"prior exact endpoints");for(const k of ["new_dataflow_proof","runtime_identity_verified","serialized_occurrence_verified"])need(q[k]===false,k);
  need(q.scope==="declaration_candidates_and_immediate_value_shape_only"&&q.fields.length===5&&q.direct_scalar_getters.length===1,"scope");
  need(eq(q.declaration_categories,["excluded_static_literal_readonly_nonserialized","public_instance","exact_serialize_field_attribute","exact_serialize_reference_attribute","other_nonpublic"])&&eq(q.owner_categories,["other","monobehaviour_ancestry","scriptableobject_ancestry","serializable_class_candidate","unresolved_or_bound"]),"categories");
  need(eq(q.value_categories,["no_immediate_producer","null","exact_scalar_constructor","other_constructor","exact_vector_allocation","other_array_allocation","exact_typed_field","other_field","exact_typed_direct_call","other_call","exact_typed_argument","other_argument","exact_typed_local","other_local","array_element","other"]),"producer labels");
  const v=i=>Array.from({length:16},(_,k)=>Number(i===k));const rows=q.fields;
  for(let i=0;i<3;i++)need(eq(rows[i],{constructor_writes:0,declaration_category:1,declaring_type_writes:0,evaluate_sites:1,owner_category:2,value_shape_counts:v(-1),vector:false,writes:0}),"public scalar "+i);
  need(eq(rows[3],{constructor_writes:1,declaration_category:4,declaring_type_writes:1,evaluate_sites:1,owner_category:1,value_shape_counts:v(2),vector:false,writes:1}),"nonpublic scalar");
  need(eq(rows[4],{constructor_writes:1,declaration_category:1,declaring_type_writes:1,evaluate_sites:3,owner_category:3,value_shape_counts:v(15),vector:true,writes:1}),"public vector");
  need(eq(q.direct_scalar_getters[0],{return_sites:1,value_shape_counts:v(6)}),"getter");
  return {public_scriptableobject_scalar_candidates:3,public_serializable_vector_candidates:1,nonpublic_monobehaviour_scalar_constructor:1,vector_constructor_rhs_other:1,getter_exact_typed_field:1,serialized_occurrence_verified:false,runtime_identity_verified:false};
}
export function auditGuard(q,priorCollection){
  for(const k of ["XAPK","actual_control_flow_verified","actual_curve_value_verified","game_runtime","live_collection_empty_verified","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","physical_phone","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_COLOR_COLLECTION_GUARDS"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_collection_receipt_reproduced===true&&q.normal_cfg_admitted_methods===5&&q.empty_count_assumed_pruned_index_reads===0&&q.empty_count_assumed_reachable_index_reads===11&&q.exact_count_conditionals===0,"aggregate");
  need(priorCollection.status==="OBSERVED_COLOR_COLLECTION_USES"&&priorCollection.original_saved_empty_list_roots===2&&priorCollection.list_use_provenance.alias_complete===false,"prior collection");
  let rows=q.anonymous_method_rows;need(rows.length===5,"rows");
  for(let i=0;i<5;i++){let r=rows[i],count=[0,0,0,1,0][i],idx=[0,1,5,5,0][i];need(r.constructor===(i===4)&&r.named_lifecycle===(i===1)&&r.direct_count_reads===count&&r.direct_index_reads===idx&&r.normal_reachable_index_reads===idx&&r.empty_count_assumed_reachable_index_reads===idx&&r.empty_count_assumed_pruned_index_reads===0&&r.exact_count_conditionals===0&&r.reached_exact_empty_count_conditions===0&&r.exception_handler_count===0&&r.state==="bounded_normal_cfg"&&eq(r.reference_opcode_counts,i===4?{Stfld:1}:{Ldfld:[1,1,5,6][i]}),"row "+i)}
  need(rows.reduce((n,r)=>n+r.direct_count_reads+r.direct_index_reads,0)===priorCollection.list_use_provenance.exact_direct_list_receiver_sites&&rows.reduce((n,r)=>n+Object.values(r.reference_opcode_counts).reduce((a,b)=>a+b,0),0)===priorCollection.list_use_provenance.exact_field_reference_sites,"prior margins");
  return {cfg_methods:5,count_reads:1,index_reads:11,hypothetically_reachable:11,pruned:0,lifecycle_index_sites:1,actual_flow:false};
}
