// Source-free independent verifier of the exact public aggregate from run 47032139164.
// Does not establish row-level provenance, program parity, or imported identity.
function validate(q){
  const fail=()=>{throw Error("terrain_preload_shader_receipt_contract")};
  const eq=(a,b)=>{if(typeof b==="object"&&b!==null){if(!a||typeof a!=="object"||Array.isArray(a)!==Array.isArray(b)||Object.keys(a).length!==Object.keys(b).length)fail();for(const k of Object.keys(b)){if(!Object.hasOwn(a,k))fail();eq(a[k],b[k]);}}else if(a!==b)fail();};
  const exact={status:"OBSERVED_TERRAIN_PRELOAD_SHADER_SOURCE_TARGETS",phase:"complete",diagnostic_complete:true,actual_export:false,strict_acceptance_changed:false,original_terrain_links_loaded:false,production_integration:false,device:false,unity:false,XAPK:false,terrain_documents:33,ordered_source_preload_rows:363,source_state_counts:{engine_builtin_extra:33,local_shader_header:20,other_external:310},public_field_schema_rejoined:true,prior_source_state_partition_reproduced:true,ordinal_state_counts:[{engine_builtin_extra:33},...Array.from({length:10},()=>({local_shader_header:2,other_external:31}))],engine_builtin_rows_per_document:{"1":33},distinct_local_shader_targets:10,distinct_catalog_external_targets:10,distinct_catalog_target_union:10,external_outside_catalog_rows:0,catalog_candidate_provider_link_counts:{"sharedassets1.assets":310},catalog_candidate_provider_distinct_target_counts:{"sharedassets1.assets":10},additional_catalog_candidate_providers:[],additional_catalog_candidate_bytes:0,additional_catalog_candidate_chunks:0,distinct_target_header_states:{typed_shader48_header:10},weighted_target_header_states:{typed_shader48_header:330},distinct_typed_shader_payload_shape_states:{parsed_form_nonempty_subshader_list:10},weighted_typed_shader_payload_shape_states:{parsed_form_nonempty_subshader_list:330},external_candidate_provider_identity_proven:false,shader_program_parity_proven:false,source_unchanged:true,verified_source_owners:32,verified_source_bytes:233248736};
  eq(q,exact);
  return true;
}
function controls(q){
 const changes=[
  x=>x.shader_program_parity_proven=true,
  x=>x.external_candidate_provider_identity_proven=true,
  x=>x.strict_acceptance_changed=true,
  x=>x.source_unchanged=false,
  x=>x.original_terrain_links_loaded=true,
  x=>x.actual_export=true,
  x=>x.production_integration=true,
  x=>x.distinct_catalog_target_union=11,
  x=>x.ordinal_state_counts[1].other_external=30,
  x=>x.ordinal_state_counts.reverse(),
  x=>x.catalog_candidate_provider_link_counts={"unapproved.assets":310},
  x=>x.weighted_typed_shader_payload_shape_states.parsed_form_nonempty_subshader_list=329,
  x=>x.additional_catalog_candidate_providers.push("other.assets"),
  x=>delete x.verified_source_bytes,
  x=>x.raw_identifier="synthetic-rejected",
  x=>x.device=true,
  x=>x.XAPK=true,
  x=>x.diagnostic_complete=1
 ];
 validate(q);let rejected=0;
 for(const alter of changes){const x=JSON.parse(JSON.stringify(q));alter(x);let invalid=false;try{validate(x)}catch(e){invalid=e.message==="terrain_preload_shader_receipt_contract";}if(!invalid)throw Error("negative control accepted");rejected++}
 return {valid:1,negative_controls_rejected:rejected};
}
if(require.main===module){const fs=require('node:fs');const r=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));console.log(JSON.stringify(controls(r.observed)));}
module.exports={validate,controls};
