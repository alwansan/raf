// Aggregate receipt verification, not texture identity or runtime field initialization.
// Missing field in a decoded typetree is not proof of a null runtime field.
import fs from "node:fs";
function audit(r,prior){
 const need=(x,l)=>{if(!x)throw Error(l)},keys=(x,a)=>x&&typeof x==="object"&&Object.keys(x).sort().join(",")===[...a].sort().join(",");
 need(r.run_id===47629096001&&r.job_id===146017238442&&r.head_sha==="55a94eb9562de45ac7eb2c27ab5b9b1a8304965b"&&r.conclusion==="success"&&r.authored_controls===5&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 need(prior.run_id===47628140690&&prior.observation.il.inputs_with_exact_static_setter_argument===5&&prior.observation.il.exact_static_argument_global_texture_single_cctor_field===5&&prior.observation.il.single_initializer_static_id_fields===5,"prior");
 const o=r.observation,s=o.scan;
 need(o.status==="OBSERVED_SKYBOX_TEXTURE_OPERANDS"&&o.phase==="complete"&&o.exact_original_pair_reproduced===true&&o.managed_files_rehashed===true&&o.source_owners_rehashed===true,"source");
 need(["actual_global_setter_verified","black_sky_root_cause_verified","game_runtime","original_payload_exported","original_texture_argument_verified","original_texture_payload_verified","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false),"scope");
 need(keys(o.operand_classes,["this_field_chain"])&&o.operand_classes.this_field_chain===5,"operands");
 need(s.owner_count===82&&s.behaviour_headers===76161&&s.decoded_behaviours===s.behaviour_headers&&s.all_behaviour_headers_decoded===true&&s.attempted_body_bytes===32351148,"scan");
 need(s.script_identity_admitted===76160&&s.distinct_setter_caller_types===1&&s.caller_types_with_serialized_instances===1&&s.caller_type_instances===2&&s.selected_scene_caller_type_instances===0,"caller");
 const fields=["inputs_with_matching_dimension_serialized_candidate","inputs_with_multiple_matching_dimension_candidates","inputs_with_selected_scene_matching_candidate","inputs_with_unique_matching_dimension_candidate"];
 need(keys(o.candidate_groups,["texture2D","textureCube"]),"groups");
 let inputs=0,absent=0;
 for(const [k,v] of Object.entries(o.candidate_groups)){
   const n=k==="texture2D"?3:2;
   need(keys(v.counts,["image_inputs",...fields])&&v.counts.image_inputs===n&&fields.every(f=>v.counts[f]===0),"candidates");
   need(keys(v.operand_classes,["this_field_chain"])&&v.operand_classes.this_field_chain===n,"dimension");
   need(keys(v.serialized_edge_states,["field_absent"])&&v.serialized_edge_states.field_absent===n*s.caller_type_instances,"edge_population");
   inputs+=n;absent+=v.serialized_edge_states.field_absent;
 }
 need(inputs===o.operand_classes.this_field_chain,"partition");
 return {classification:"STATIC_THIS_FIELD_PATHS_SERIALIZED_FIELDS_ABSENT_ONLY",inputs,caller_types:1,serialized_caller_instances:2,selected_scene_instances:0,absent_field_observations:absent,script_identity_unadmitted:s.decoded_behaviours-s.script_identity_admitted,texture_operand_identity_verified:false,field_declaration_serialization_verified:false,actual_field_initialization_verified:false,other_scene_activation_verified:false,root_cause_verified:false,actual_binding_verified:false};
}
function controls(r,p){let n=0;const a=audit(r,p);if(a.absent_field_observations!==10||a.script_identity_unadmitted!==1||a.actual_binding_verified)throw Error("positive");n++;const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};bad(x=>x.observation.operand_classes.this_field_chain=4);bad(x=>x.observation.candidate_groups.texture2D.serialized_edge_states.field_absent=5);bad(x=>x.observation.candidate_groups.textureCube.counts.inputs_with_matching_dimension_serialized_candidate=1);bad(x=>x.observation.scan.caller_type_instances=3);bad(x=>x.observation.scan.selected_scene_caller_type_instances=1);bad(x=>x.observation.scan.script_identity_admitted=76161);bad(x=>x.observation.scan.decoded_behaviours--);bad(x=>x.observation.original_texture_argument_verified=true);bad(x=>x.observation.original_texture_payload_verified=true);bad(x=>x.observation.actual_global_setter_verified=true);bad((x,y)=>y.observation.il.inputs_with_exact_static_setter_argument=4);bad(x=>x.cleanup.job_step="failure");return n;}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
