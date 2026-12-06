// Historical actual layout observation: successful census is not successful body decoding.
import fs from "node:fs";
function audit(r){
 const need=(x,l)=>{if(!x)throw Error(l)},keys=(x,a)=>x&&typeof x==="object"&&Object.keys(x).sort().join(",")===[...a].sort().join(",");
 need(r.run_id===47632459372&&r.job_id===146027904984&&r.head_sha==="72ef4ec9ddb84ad82c5d5d0e11cebbb44f791a0b"&&r.conclusion==="success"&&r.authored_controls===9&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,s=o.scan,d=o.script_layout;
 need(o.status==="OBSERVED_SKYBOX_SCRIPT_LAYOUT"&&o.phase==="complete"&&o.script_layout_phase==="complete"&&o.exact_original_pair_reproduced===true&&o.source_owners_rehashed===true&&o.managed_files_rehashed===true,"source");
 need(["XAPK","actual_global_setter_verified","actual_setter_execution_verified","actual_texture_contents_verified","black_sky_root_cause_verified","game_runtime","original_payload_exported","original_texture_argument_verified","original_texture_payload_verified","physical_phone","white_mesh_repair_verified"].every(k=>o[k]===false),"scope");
 need(s.owner_count===82&&s.behaviour_headers===76161&&s.decoded_behaviours===76161&&s.script_identity_admitted===76160&&s.caller_type_instances===2&&s.distinct_setter_caller_types===1&&s.caller_types_with_serialized_instances===1&&s.selected_scene_caller_type_instances===0&&s.all_behaviour_headers_decoded===true,"scan");
 need(keys(o.operand_classes,["this_field_chain"])&&o.operand_classes.this_field_chain===5&&d.instances.length===2&&d.generated_schema_versions===1&&d.both_strict_full_body_roundtrip_exact===false&&d.original_asset_modified===false,"layout");
 need(d.instances.map(x=>x.bytes).sort((a,b)=>a-b).join(",")==="6552,6604","bytes");
 for(const x of d.instances){
  need(x.admission==="strict_generated_read_failed"&&x.phase==="strict_generated_read"&&x.source==="generated_custom_fields"&&x.error==="ValueError"&&x.prior_strict_read==="failed"&&x.prior_strict_error==="ValueError","read_failure");
  need(x.base_fields===4&&x.embedded_node_present===false&&x.missing_target_fields===5&&x.generated_children===105&&x.generated_exact_target_count===5&&x.generated_target_fields===5&&x.generated_header_names_exact===true&&x.original_base_header_names_exact===true,"generated_schema");
  const g=x.generator_load;
  need(g.attempted===152&&g.loaded===151&&g.state==="required_assemblies_loaded"&&g.target_assembly_loaded===true&&g.core_assembly_loaded===true&&g.mscorlib_loaded===true&&keys(g.load_errors,["AssertionError"])&&g.load_errors.AssertionError===1,"generator");
  need(!Object.hasOwn(x,"exact_raw_roundtrip")&&!Object.hasOwn(x,"header_exact"),"unobserved_gate");
 }
 const fields=["inputs_with_matching_dimension_serialized_candidate","inputs_with_multiple_matching_dimension_candidates","inputs_with_selected_scene_matching_candidate","inputs_with_unique_matching_dimension_candidate"];
 need(keys(o.candidate_groups,["texture2D","textureCube"]),"groups");
 let unresolved=0;
 for(const [k,v] of Object.entries(o.candidate_groups)){
  const n=k==="texture2D"?3:2;
  need(keys(v.counts,["image_inputs",...fields])&&v.counts.image_inputs===n&&fields.every(f=>v.counts[f]===0)&&keys(v.operand_classes,["this_field_chain"])&&v.operand_classes.this_field_chain===n&&keys(v.serialized_edge_states,["full_script_layout_unproved"])&&v.serialized_edge_states.full_script_layout_unproved===2*n,"unresolved");
  unresolved+=v.serialized_edge_states.full_script_layout_unproved;
 }
 return {classification:"GENERATED_SCHEMA_AVAILABLE_STRICT_BODY_READ_FAILED_ONLY",instances:2,generated_children_per_instance:105,generated_target_fields:5,generator_loaded_assemblies:151,generator_rejected_assemblies:1,strict_body_reads_admitted:0,unresolved_field_paths:unresolved,roundtrip_observed:false,field_order_verified:false,actual_texture_identity_verified:false,missing_texture_proven:false,root_cause_verified:false,game_repair_verified:false};
}
function controls(r){let n=0;if(audit(r).unresolved_field_paths!==10)throw Error("positive");n++;const bad=fn=>{const x=JSON.parse(JSON.stringify(r));fn(x);let reject=false;try{audit(x)}catch{reject=true}if(!reject)throw Error("negative");n++};bad(x=>x.observation.script_layout.instances[0].generated_target_fields=4);bad(x=>x.observation.script_layout.instances[1].generator_load.loaded=152);bad(x=>x.observation.script_layout.instances[0].generator_load.target_assembly_loaded=false);bad(x=>x.observation.script_layout.instances[0].admission="strict_full_body_header_roundtrip_exact");bad(x=>x.observation.script_layout.instances[1].exact_raw_roundtrip=true);bad(x=>x.observation.script_layout.both_strict_full_body_roundtrip_exact=true);bad(x=>x.observation.candidate_groups.texture2D.serialized_edge_states.full_script_layout_unproved=5);bad(x=>x.observation.candidate_groups.textureCube.counts.inputs_with_unique_matching_dimension_candidate=1);bad(x=>x.observation.original_texture_argument_verified=true);bad(x=>x.observation.script_layout.original_asset_modified=true);bad(x=>x.observation.black_sky_root_cause_verified=true);bad(x=>x.cleanup.job_step="failure");return n;}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==1)throw Error("usage: [--controls] receipt.json");const r=JSON.parse(fs.readFileSync(p[0],"utf8"));console.log(JSON.stringify(t?{controls:controls(r)}:audit(r)));
