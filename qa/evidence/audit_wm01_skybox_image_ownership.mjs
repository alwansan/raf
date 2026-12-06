// Exact historical aggregate audit; zero matches in a bounded scan do not prove absence.
import fs from "node:fs";
function audit(r){
 const need=(v,l)=>{if(!v)throw Error(l)},n=v=>Number.isSafeInteger(v)&&v>=0, sum=v=>v.reduce((a,b)=>a+b,0);
 need(r.run_id===47626402510&&r.job_id===146008741474&&r.head_sha==="df1581390d56f73a09121fd7465c3bef29e8d084"&&r.conclusion==="success"&&r.authored_controls===7&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,s=o.scan;
 need(o.status==="OBSERVED_SKYBOX_IMAGE_OWNERSHIP_CANDIDATES"&&o.phase==="complete"&&o.source_owners_rehashed===true&&o.exact_original_pair_reproduced===true&&o.declared_image_metadata_candidates===5&&o.used_images===5,"stage");
 need(["XAPK","actual_global_setter_verified","black_sky_root_cause_verified","game_runtime","original_payload_exported","original_texture_ownership_verified","physical_phone","stream_payloads_acquired","white_mesh_repair_verified"].every(k=>o[k]===false),"scope");
 need(n(s.owner_count)&&s.owner_count>0&&s.owner_count<=128&&n(s.attempted_bodies)&&s.attempted_bodies<=16000&&n(s.attempted_body_bytes)&&s.attempted_body_bytes<=256*1024**2,"limits");
 need(Object.keys(s.headers).length>0&&Object.values(s.headers).every(n)&&Object.values(s.body_states).every(n),"counts");
 const part={};for(const [k,v] of Object.entries(s.body_states)){const [cls,state,...extra]=k.split(":");need(Object.hasOwn(s.headers,cls)&&!extra.length&&["decoded","budget_unadmitted"].includes(state),"historical_state");(part[cls]??={decoded:0,unadmitted:0})[state==="decoded"?"decoded":"unadmitted"]+=v}
 for(const [cls,v] of Object.entries(s.headers)){need(part[cls]&&part[cls].decoded+part[cls].unadmitted===v,"class_partition")}
 const decoded=sum(Object.values(part).map(p=>p.decoded)),unadmitted=sum(Object.values(part).map(p=>p.unadmitted));
 need(decoded===s.attempted_bodies&&s.nested_walks_unproved===0,"attempt_partition");
 const textureClasses=["Texture2D","Cubemap","Texture2DArray","Texture3D","RenderTexture"];
 const textures=sum(textureClasses.map(k=>s.headers[k]??0)),texturesDecoded=sum(textureClasses.map(k=>part[k]?.decoded??0));
 need(Object.keys(o.used_image_candidate_groups).sort().join(",")==="texture2D,textureCube","image_groups");
 for(const [typ,p] of Object.entries(o.used_image_candidate_groups)){
   need(p.counts.image_inputs===(typ==="texture2D"?3:2)&&Object.keys(p.serialized_candidate_edge_categories).length===0&&Object.keys(p.asset_name_candidate_categories).length===0,"candidate_categories");
   const keys=["inputs_with_any_typed_candidate_edge","inputs_with_exact_asset_name_candidate","inputs_with_exact_typed_candidate_edge","inputs_with_multiple_exact_typed_candidates","inputs_with_scene_exact_typed_candidate","inputs_with_underscore_asset_name_candidate","inputs_with_unique_exact_typed_candidate"];
   need(Object.keys(p.counts).length===keys.length+1&&keys.every(k=>p.counts[k]===0),"candidate_counts");
 }
 return {classification:"BOUNDED_NEGATIVE_CANDIDATE_SCAN_ONLY",owners:s.owner_count,headers:decoded+unadmitted,decoded,unadmitted,coverage_percent:100*decoded/(decoded+unadmitted),texture_headers:textures,texture_bodies_decoded:texturesDecoded,render_settings_decoded:part.RenderSettings?.decoded??0,render_settings_headers:s.headers.RenderSettings??0,monobehaviour_decoded:part.MonoBehaviour?.decoded??0,monobehaviour_headers:s.headers.MonoBehaviour??0,body_limit_reached:s.attempted_bodies===16000,byte_limit_reached:s.attempted_body_bytes===256*1024**2,used_image_inputs:5,candidate_edges_observed:0,global_absence_proven:false,actual_binding_verified:false};
}
function controls(r){let n=0;const a=audit(r);if(a.texture_bodies_decoded!==0||a.decoded!==16000||a.global_absence_proven)throw Error("actual");n++;const bad=fn=>{const q=JSON.parse(JSON.stringify(r));fn(q);let ok=false;try{audit(q)}catch{ok=true}if(!ok)throw Error("negative");n++};bad(q=>q.observation.scan.headers.Cubemap++);bad(q=>q.observation.scan.attempted_bodies--);bad(q=>q.observation.scan.attempted_body_bytes=256*1024**2+1);bad(q=>q.observation.scan.owner_count=129);bad(q=>q.observation.scan.body_states["Cubemap:decoded"]=1);bad(q=>q.observation.scan.body_states["MonoBehaviour:budget_unadmitted"]--);bad(q=>q.observation.used_image_candidate_groups.textureCube.counts.inputs_with_exact_asset_name_candidate=1);bad(q=>q.observation.original_texture_ownership_verified=true);bad(q=>q.observation.stream_payloads_acquired=true);bad(q=>q.observation.actual_global_setter_verified=true);bad(q=>q.observation.used_images=4);bad(q=>q.cleanup.job_step="failure");return n;}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==1)throw Error("usage: [--controls] receipt.json");const r=JSON.parse(fs.readFileSync(p[0],"utf8"));console.log(JSON.stringify(t?{controls:controls(r)}:audit(r)));
