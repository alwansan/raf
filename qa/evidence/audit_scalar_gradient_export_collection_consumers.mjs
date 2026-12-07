// Independent safe aggregate check; authenticate official run/job/head/artifact separately. No live proof.
function eq(a,b){const norm=x=>Array.isArray(x)?x.map(norm):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;return JSON.stringify(norm(a))===JSON.stringify(norm(b))}
function need(x,m){if(!x)throw Error(m)}
export function auditExport(q,source,prior){
  need(eq(source,prior)&&source.unique_matching_objects===17&&source.unique_matching_scripts===1&&source.candidate_rows.length===3&&source.candidate_rows.every(x=>x.matching_objects===17&&x.categories[7]===17),"source replay");
  for(const k of ["XAPK","complete_occurrence_coverage","device","production","runtime_identity_verified","unity_import_verified"])need(q[k]===false,k);
  need(q.scope==="exact_same_instance_scalar_gradient_export_key_parity"&&q.source_and_export_unchanged===true&&q.objects===17&&q.field_occurrences===51,"scope");
  need(eq(q.object_categories,["trace_absent","trace_ambiguous","trace_not_exportable","tuple_invalid","meta_absent_or_ambiguous","document_unreadable","script_trace_unresolved","script_tuple_mismatch","exact_document_and_script"])&&eq(q.object_counts,[0,0,0,0,0,0,0,0,17]),"document identity");
  need(eq(q.field_categories,["not_compared_object_unadmitted","field_absent","key_schema_mismatch","key_value_mismatch","exact_keys"])&&eq(q.field_rows,[[0,0,0,0,17],[0,0,0,0,17],[0,0,0,0,17]]),"field parity");
  need(eq(q.destination_kind_categories,["unresolved","asset","prefab","scene"])&&eq(q.destination_kind_counts,[0,17,0,0]),"destination");
  return {exact_documents:17,exact_field_occurrences:51,destination_asset:17,unity_import_verified:false,runtime_identity_verified:false};
}
export function auditConsumers(q,guard,uses){
  for(const k of ["XAPK","actual_curve_value_verified","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","physical_phone","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_COLOR_COLLECTION_CONSUMERS"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_collection_guard_receipt_reproduced===true,"scope");
  need(guard.status==="OBSERVED_COLOR_COLLECTION_GUARDS"&&guard.exact_count_conditionals===0&&guard.empty_count_assumed_reachable_index_reads===11&&guard.actual_control_flow_verified===false,"guard prior");
  need(uses.status==="OBSERVED_COLOR_COLLECTION_USES"&&uses.list_use_provenance.exact_field_reference_sites===14&&uses.list_use_provenance.reference_opcode_counts.Ldfld===13&&uses.list_use_provenance.exact_direct_list_receiver_sites===12,"uses prior");
  let p=q.consumer_provenance;
  need(p.full_alias_analysis_verified===false&&p.actual_collection_mutation_verified===false&&p.count_sites_unresolved===0&&p.direct_list_return_alias_methods===0,"limits");
  need(eq(p.exact_field_loads,{consumer_counts:{list_count_read:1,list_index_read:12},distinct_methods:4,named_lifecycle_sites:1,sites:13}),"load partition");
  need(eq(p.count_result_consumers,{consumer_counts:{call_argument:1},distinct_methods:1,named_lifecycle_sites:0,sites:1}),"count consumer");
  need(eq(p.declared_alias_caller_consumers,{consumer_counts:{},distinct_methods:0,exact_dispatch_sites:0,named_lifecycle_sites:0,sites:0,unproved_dispatch_sites:0}),"alias");
  return {field_loads:13,first_consumer_count_reads:1,first_consumer_index_classifications:12,prior_admitted_index_sites:11,unreconciled_site_delta:1,count_result_passed_as_argument:true,direct_list_return_alias_methods:0,actual_curve_value_verified:false};
}
