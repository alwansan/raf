// Historical aggregate audit. Serialization flags do not prove actual layout;
// no direct field store does not exclude reflection/native/deserialization writes.
import fs from "node:fs";
function audit(r,p){
 const need=(x,l)=>{if(!x)throw Error(l)},keys=(x,a)=>x&&typeof x==="object"&&Object.keys(x).sort().join(",")===[...a].sort().join(",");
 need(r.run_id===47629933947&&r.job_id===146019898791&&r.head_sha==="458c996fc9cb9a30e9e33c753512b41b7d365341"&&r.conclusion==="success"&&r.authored_controls===3&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,w=o.writer_census,prior=p.observation;
 need(p.run_id===47628140690&&p.conclusion==="success"&&prior.il.inputs_with_exact_static_setter_argument===5,"prior");
 need(o.status==="OBSERVED_SKYBOX_TEXTURE_FIELD_WRITERS"&&o.phase==="complete"&&o.exact_original_pair_reproduced===true&&o.source_owners_rehashed===true&&o.managed_files_rehashed===true,"source");
 need(o.managed_files_authenticated===prior.managed_files_authenticated&&o.managed_bytes_authenticated===prior.managed_bytes_authenticated&&o.managed_files_authenticated===152&&o.managed_bytes_authenticated===33511392&&keys(o.il,Object.keys(prior.il))&&Object.keys(prior.il).every(k=>o.il[k]===prior.il[k]),"exact_il_replay");
 need(["actual_global_setter_verified","actual_texture_contents_verified","actual_writer_execution_verified","black_sky_root_cause_verified","game_runtime","original_managed_code_executed","original_payload_exported","original_texture_argument_verified","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false),"scope");
 const fields={writer_chain_depth_1:5,writer_distinct_leaf_fields:5,writer_distinct_leaf_writer_methods:0,writer_distinct_prefix_fields:0,writer_leaf_definitions_found:5,writer_leaf_fields_with_multiple_producer_classes:0,writer_leaf_fields_with_store:0,writer_leaf_serialization_public_or_serialize_attribute:5,writer_measurement_complete:1,writer_prefix_definitions_found:0,writer_prefix_fields_with_store:0};
 need(keys(w,Object.keys(fields))&&Object.keys(fields).every(k=>w[k]===fields[k]),"writer_counts");
 return {classification:"STATIC_SERIALIZATION_FLAG_AND_DIRECT_STORE_CENSUS_ONLY",direct_fields:5,definitions_matched:5,serialization_flag_candidates:5,direct_store_fields_observed:0,direct_store_methods_observed:0,address_load_sites_reported:0,serialized_layout_verified:false,complete_indirect_write_coverage:false,actual_field_values_verified:false,actual_binding_verified:false,root_cause_verified:false};
}
function controls(r,p){
 let n=0;const a=audit(r,p);if(a.direct_fields!==5||a.complete_indirect_write_coverage||a.serialized_layout_verified)throw Error("positive");n++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};
 bad(x=>x.observation.writer_census.writer_chain_depth_1=4);bad(x=>x.observation.writer_census.writer_leaf_definitions_found=4);bad(x=>x.observation.writer_census.writer_leaf_serialization_public_or_serialize_attribute=4);bad(x=>x.observation.writer_census.writer_leaf_fields_with_store=1);bad(x=>x.observation.writer_census.writer_leaf_address_load=1);bad(x=>x.observation.writer_census.writer_distinct_prefix_fields=1);bad(x=>x.observation.il.methods_with_body--);bad(x=>x.observation.managed_files_rehashed=false);bad(x=>x.observation.actual_writer_execution_verified=true);bad(x=>x.observation.original_texture_argument_verified=true);bad(x=>x.observation.black_sky_root_cause_verified=true);bad((x,y)=>y.observation.il.inputs_with_exact_static_setter_argument=4);bad(x=>x.cleanup.job_step="failure");return n;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
