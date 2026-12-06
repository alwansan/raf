// Exact historical managed-IL receipt audit. Property ID provenance is not
// texture operand provenance, runtime execution, or original shader binding.
import fs from "node:fs";
function audit(r){
 const need=(v,l)=>{if(!v)throw Error(l)},nat=x=>Number.isSafeInteger(x)&&x>=0;
 need(r.run_id===47628140690&&r.job_id===146014240786&&r.head_sha==="3dc391cfad7ad6b86b4ade26b7395a54dc41755a"&&r.conclusion==="success"&&r.authored_controls===4&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,s=o.il;
 need(o.status==="OBSERVED_SKYBOX_MANAGED_STATIC_SETTERS"&&o.phase==="complete"&&o.exact_original_pair_reproduced===true&&o.source_owners_rehashed===true&&o.managed_files_rehashed===true,"source");
 need(["actual_global_setter_verified","black_sky_root_cause_verified","game_runtime","original_managed_code_executed","original_payload_exported","original_texture_argument_verified","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false),"scope");
 need(o.managed_files_authenticated===152&&o.managed_bytes_authenticated===33511392&&o.managed_bytes_authenticated<=128*1024**2&&s.assemblies===o.managed_files_authenticated&&s.methods_with_body===185632&&s.methods_with_body<=500000&&s.complete===1,"assembly_inventory");
 const families=["global","material","block","command"];
 const setterKeys=families.flatMap(k=>["texture","numeric_or_other"].map(v=>"setter_sites_"+k+"_"+v));
 const fields=["assemblies","candidate_static_id_fields","complete","exact_literal_sites","exact_property_id_sites","exact_static_argument_global_texture_single_cctor_field","inputs_with_exact_literal","inputs_with_exact_property_id","inputs_with_exact_static_setter_argument","inputs_with_same_method_setter_literal_clue","methods_with_body","single_initializer_static_id_fields",...setterKeys];
 need(Object.keys(s).sort().join(",")===fields.sort().join(",")&&Object.values(s).every(nat),"il_schema");
 need(s.exact_literal_sites===5&&s.exact_property_id_sites===5&&s.inputs_with_exact_literal===5&&s.inputs_with_exact_property_id===5&&s.candidate_static_id_fields===5&&s.single_initializer_static_id_fields===5,"id_proof");
 need(s.exact_static_argument_global_texture_single_cctor_field===5&&s.inputs_with_exact_static_setter_argument===5&&s.inputs_with_same_method_setter_literal_clue===0&&s.setter_sites_global_texture>=5,"static_argument");
 return {classification:"STATIC_GLOBAL_TEXTURE_PROPERTY_ID_PATHS_ONLY",assemblies:s.assemblies,methods:s.methods_with_body,matched_inputs:5,global_texture_sites:s.setter_sites_global_texture,exact_readonly_field_sites:5,texture_operand_verified:false,scene_activation_verified:false,original_code_executed:false,actual_global_binding_verified:false,root_cause_verified:false};
}
function controls(r){
 let n=0;if(audit(r).matched_inputs!==5)throw Error("positive");n++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(r));fn(x);let reject=false;try{audit(x)}catch{reject=true}if(!reject)throw Error("negative");n++};
 bad(x=>x.observation.il.exact_static_argument_global_texture_single_cctor_field=4);
 bad(x=>x.observation.il.single_initializer_static_id_fields=4);
 bad(x=>x.observation.il.inputs_with_exact_static_setter_argument=4);
 bad(x=>x.observation.il.setter_sites_global_texture=4);
 bad(x=>x.observation.il.exact_static_argument_material_texture_literal=1);
 bad(x=>x.observation.managed_files_rehashed=false);
 bad(x=>x.observation.managed_files_authenticated=151);
 bad(x=>x.observation.actual_global_setter_verified=true);
 bad(x=>x.observation.original_texture_argument_verified=true);
 bad(x=>x.observation.original_managed_code_executed=true);
 bad(x=>x.observation.black_sky_root_cause_verified=true);
 bad(x=>x.cleanup.job_step="failure");return n;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==1)throw Error("usage: [--controls] receipt.json");const r=JSON.parse(fs.readFileSync(p[0],"utf8"));console.log(JSON.stringify(t?{controls:controls(r)}:audit(r)));
