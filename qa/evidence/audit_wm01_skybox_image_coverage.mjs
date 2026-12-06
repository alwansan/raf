// Exact historical acquired-owner coverage receipt, not original global ownership.
// A completed pointer walk is not a successful resolution of each pointer:
// producer linked_texture_candidates can skip resolver exceptions.
import fs from "node:fs";
function audit(r,prior){
 const need=(x,l)=>{if(!x)throw Error(l)},int=x=>Number.isSafeInteger(x)&&x>=0;
 const sum=a=>a.reduce((x,y)=>x+y,0),keys=(x,y)=>x&&typeof x==="object"&&Object.keys(x).sort().join(",")===[...y].sort().join(",");
 need(r.run_id===47627340616&&r.job_id===146011705353&&r.head_sha==="6963fc049d104319987263fc26df64bad5b681a3"&&r.conclusion==="success"&&r.authored_controls===11&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,s=o.scan,p=prior.observation.scan;
 need(prior.run_id===47626402510&&prior.head_sha==="df1581390d56f73a09121fd7465c3bef29e8d084"&&prior.conclusion==="success","prior");
 need(o.status==="OBSERVED_SKYBOX_IMAGE_OWNERSHIP_COVERAGE"&&o.phase==="complete"&&o.source_owners_rehashed===true&&o.exact_original_pair_reproduced===true&&o.declared_image_metadata_candidates===5&&o.used_images===5,"source");
 need(["actual_global_setter_verified","black_sky_root_cause_verified","game_runtime","original_payload_exported","original_texture_ownership_verified","physical_phone","stream_payloads_acquired","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false)&&s.actual_shader_binding_verified===false,"scope");
 need(s.owner_count===p.owner_count&&s.owner_count===82&&keys(s.headers,Object.keys(p.headers))&&Object.keys(s.headers).every(k=>s.headers[k]===p.headers[k]&&int(s.headers[k])),"header_replay");
 const lanes={textures:{classes:["Cubemap","Texture2D","Texture2DArray"],max:8192,bytes:512*1024**2},settings_materials:{classes:["LightingSettings","Material","ReflectionProbe","RenderSettings"],max:4096,bytes:64*1024**2},behaviours:{classes:["MonoBehaviour"],max:90000,bytes:192*1024**2}};
 need(keys(s.lanes,Object.keys(lanes)),"lanes");
 let total=0,bytes=0;
 for(const [k,v] of Object.entries(lanes)){
   const q=s.lanes[k],expected=sum(v.classes.map(c=>s.headers[c]));
   need(q.headers===expected&&q.decoded_bodies===expected&&q.attempted_bodies===expected&&q.attempted_bodies<=v.max&&int(q.attempted_body_bytes)&&q.attempted_body_bytes>0&&q.attempted_body_bytes<=v.bytes,"lane_counts");
   need(keys(q.body_states,v.classes.map(c=>c+":decoded"))&&v.classes.every(c=>q.body_states[c+":decoded"]===s.headers[c]),"lane_states");
   need(q.all_headers_decoded===true&&q.nested_walks_unproved===0,"lane_complete");
   total+=expected;bytes+=q.attempted_body_bytes;
 }
 need(total===81890&&s.behaviour_pointer_walk_states.pointer_walk_complete===s.headers.MonoBehaviour&&keys(s.behaviour_pointer_walk_states,["pointer_walk_complete"])&&o.all_scanned_owner_lanes_complete===true,"walk_partition");
 need(["material_linked_behaviour_count","material_linked_scene_behaviour_count","material_linked_behaviours_with_textures","distinct_material_linked_texture_candidates"].every(k=>s[k]===0)&&keys(s.material_linked_texture_name_clues,[])&&keys(s.material_linked_texture_reference_counts,[]),"linked_negative");
 need(keys(o.used_image_candidate_groups,["texture2D","textureCube"]),"image_groups");
 const fields=["inputs_with_any_typed_candidate_edge","inputs_with_exact_asset_name_candidate","inputs_with_exact_typed_candidate_edge","inputs_with_multiple_exact_typed_candidates","inputs_with_scene_exact_typed_candidate","inputs_with_underscore_asset_name_candidate","inputs_with_unique_exact_typed_candidate"];
 for(const [k,q] of Object.entries(o.used_image_candidate_groups))need(keys(q.counts,["image_inputs",...fields])&&q.counts.image_inputs===(k==="texture2D"?3:2)&&fields.every(f=>q.counts[f]===0)&&keys(q.serialized_candidate_edge_categories,[])&&keys(q.asset_name_candidate_categories,[]),"candidate_negative");
 return {classification:"COMPLETE_ACQUIRED_OWNER_CLASS_CENSUS_ONLY",owners:s.owner_count,decoded:total,attempted_body_bytes:bytes,texture_bodies:s.lanes.textures.decoded_bodies,settings_materials:s.lanes.settings_materials.decoded_bodies,behaviours:s.lanes.behaviours.decoded_bodies,previously_unadmitted_now_covered:total-p.attempted_bodies,static_candidates_observed:0,all_original_owners_proven:false,all_pointer_resolutions_proven:false,managed_setter_verified:false,original_ownership_verified:false,runtime_binding_verified:false};
}
function controls(r,p){let n=0;const a=audit(r,p);if(a.decoded!==81890||a.previously_unadmitted_now_covered!==65890||a.original_ownership_verified||a.all_pointer_resolutions_proven)throw Error("positive");n++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};
 bad(x=>x.observation.scan.headers.Cubemap++);bad(x=>x.observation.scan.lanes.textures.body_states["Cubemap:decoded"]--);bad(x=>x.observation.scan.lanes.textures.attempted_body_bytes=512*1024**2+1);bad(x=>x.observation.scan.lanes.behaviours.attempted_bodies--);bad(x=>x.observation.scan.lanes.settings_materials.nested_walks_unproved=1);bad(x=>x.observation.scan.behaviour_pointer_walk_states.pointer_walk_complete--);bad(x=>x.observation.scan.material_linked_behaviour_count=1);bad(x=>x.observation.scan.material_linked_texture_reference_counts.Texture2D=1);bad(x=>x.observation.used_image_candidate_groups.texture2D.counts.inputs_with_exact_asset_name_candidate=1);bad(x=>x.observation.scan.actual_shader_binding_verified=true);bad(x=>x.observation.original_texture_ownership_verified=true);bad(x=>x.observation.stream_payloads_acquired=true);bad(x=>x.observation.all_scanned_owner_lanes_complete=false);bad((x,y)=>y.observation.scan.headers.Cubemap++);bad(x=>x.cleanup.job_step="failure");return n}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
