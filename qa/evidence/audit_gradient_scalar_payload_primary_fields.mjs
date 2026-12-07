// Independent safe aggregate check; authenticate official run/job/head/artifact separately. No live proof.
function eq(a,b){const norm=x=>Array.isArray(x)?x.map(norm):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x;return JSON.stringify(norm(a))===JSON.stringify(norm(b))}
function need(x,m){if(!x)throw Error(m)}
export function auditPayload(q,source,prior){
  need(eq(source,prior)&&source.serialized_occurrence_verified===false,"prior declaration replay");
  need(source.fields.length===5&&source.fields.slice(0,3).every(x=>x.vector===false&&x.declaration_category===1&&x.owner_category===2&&x.evaluate_sites===1),"private candidate contract");
  for(const k of ["XAPK","complete_occurrence_coverage","device","production","runtime_identity_verified","unity_import_verified"])need(q[k]===false,k);
  need(q.scope==="three_direct_scalar_scriptableobject_fields_exact_source_payload_only"&&q.source_unchanged===true&&q.owners_examined===82&&q.generator_provider_rehash_count===151&&q.original_bytes_verified===819595355,"corpus");
  need(q.script_total===3828&&q.script_unreadable===0&&q.component_total===76161&&q.header_unreadable===0&&q.unrouted_or_null_script===1,"header coverage");
  need(q.unique_matching_objects===17&&q.unique_matching_scripts===1&&eq(q.candidate_categories,["size_excluded","generated_layout_unavailable","read_failed","script_pointer_mismatch","roundtrip_failed","scalar_gradient_layout_missing","key_schema_or_value_unadmitted","exact_scalar_gradient_payload"]),"unique objects/categories");
  need(q.candidate_rows.length===3&&q.candidate_rows.every(x=>x.matching_objects===17&&x.matching_scripts===1&&eq(x.categories,[0,0,0,0,0,0,0,17])),"row coverage");
  return {objects:17,fields_per_object:3,exact_field_occurrences:51,unique_matching_scripts:1,unrouted_or_null_script:1,unity_import_verified:false,runtime_identity_verified:false};
}
export function auditPrimary(q){
  for(const k of ["XAPK","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected","physical_phone","runtime_initial_value_verified","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_COLOR_PRIMARY_SAVED_FIELDS"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_saved_return_receipt_reproduced===true&&q.exact_saved_primary_field_candidates===2,"primary aggregate");
  const fields=[{field:"C_color",metadata_serialization_candidate:true,observed_direct_stores:4,present_in_generated_schema:true,state:"outside_exact_prefix"},{field:"A_curve_multiplier",metadata_serialization_candidate:false,observed_direct_stores:1,present_in_generated_schema:false,state:"not_in_generated_schema"},{field:"B_scalar",finite_float_lanes:1,metadata_serialization_candidate:true,observed_direct_stores:4,present_in_generated_schema:true,state:"exact_saved_finite_candidate"}];
  need(eq(q.primary_field_rows,[{body_bytes:6552,fields},{body_bytes:6604,fields}]),"source rows");
  need(eq(q.cross_root_comparison,[{both_exact:false,exact_bits_equal:null,field:"C_color"},{both_exact:false,exact_bits_equal:null,field:"A_curve_multiplier"},{both_exact:true,exact_bits_equal:true,field:"B_scalar"}]),"cross-root");
  return {exact_saved_B_rows:2,B_cross_root_bit_equal:true,C_outside_exact_prefix:2,A_nonserialized_absence:2,actual_formula_verified:false};
}
