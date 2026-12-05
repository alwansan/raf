// Independent public aggregate admission. Does not open source assets or scene bundles.
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function audit(q){
 const uint=(x,max=4096)=>Number.isInteger(x)&&x>=0&&x<=max;
 const flags=["rollback_binary_graph_exact","mesh_geometry_fields_exact_across_arms","texture_payloads_exact_across_arms","numeric_materials_exact_across_arms","hierarchy_exact_across_arms","slot0_shader_class_exact_across_arms"];
 need(q.status==="OBSERVED_TRACED_ANDROID_SCENE_BUNDLES_ABA"&&q.phase==="complete","terminal status");
 for(const k of ["game_runtime","physical_phone","original_payload_exported","full_original_scene_import_verified","white_mesh_repair_verified","XAPK","android_runtime_draw_verified"])need(q[k]===false,"scope "+k);
 need(q.android_scene_bundle_binary_verified===true&&q.editor_scene_bundles_built===3&&Array.isArray(q.arms)&&q.arms.length===3,"bundle scope");
 for(const [i,r] of q.arms.entries()){
  need(r.name===["A","B","A_rollback"][i]&&uint(r.bundle_bytes,256*1024*1024)&&r.bundle_bytes>0&&uint(r.serialized_scene_path_matches,5000)&&r.serialized_scene_path_matches>0,"arm identity");
  need(r.serialized_renderer_filter_owner_exact===true&&r.hierarchy_depth===5&&uint(r.exported_chain_vectors_exact,15)&&r.geometry_counts_exact===true&&r.ordered_material_rows===3,"geometry hierarchy");
  need(Array.isArray(r.material_rows)&&r.material_rows.length===3&&r.texture_target_partition===10,"material scope");
  const expected=[[5,4],[3,6],[2,7]];
  let uv=0,nil=0,non=0,sh=0,kw=0,num=0;
  for(const [j,m] of r.material_rows.entries()){
   need(m.ordinal===j&&(j===0||i===1?m.shader_class==="packaged_shader":["engine_external","packaged_shader"].includes(m.shader_class)),"shader class");
   need(m.shader_identity_exact===true&&m.keywords_exact===true&&m.numeric_exact===true&&m.slot_population_exact===true,"material fields");
   need(m.uv_exact===9&&m.nonnull_exact===expected[j][0]&&m.null_exact===expected[j][1],"slot distribution");
   uv+=m.uv_exact;nil+=m.null_exact;non+=m.nonnull_exact;sh+=+m.shader_identity_exact;kw+=+m.keywords_exact;num+=+m.numeric_exact;
  }
  need(r.uv_exact===uv&&r.null_exact===nil&&r.nonnull_exact===non&&r.shader_identity_rows===sh&&r.saved_keywords_rows===kw&&r.numeric_rows===num&&r.binary_slot_gate===true,"arm totals");
 }
 need(flags.every(k=>q[k]===true),"cross arm invariants");
 need(q.candidate_source_keys_expected===524&&q.candidate_scene_keys===524&&q.candidate_scene_keys_missing===0&&q.candidate_scene_keys_extra===0&&q.candidate_scene_decoded_pairs===524&&q.candidate_scene_pair_hashes_exact===524,"module catalog");
 return {binaryBundleAdmitted:true,arms:3,exactCandidatePairs:524,textureTargetPartitionPerArm:10,texturePayloadsEqualAcrossArms:true,originalTexturePayloadEquivalenceProved:false,androidRuntimeDrawProved:false,localTrsExactPerArm:q.arms.map(r=>r.exported_chain_vectors_exact)};
}

function fixture(){
 return {status:"OBSERVED_TRACED_ANDROID_SCENE_BUNDLES_ABA",phase:"complete",game_runtime:false,physical_phone:false,original_payload_exported:false,full_original_scene_import_verified:false,white_mesh_repair_verified:false,XAPK:false,android_runtime_draw_verified:false,android_scene_bundle_binary_verified:true,editor_scene_bundles_built:3,rollback_binary_graph_exact:true,mesh_geometry_fields_exact_across_arms:true,texture_payloads_exact_across_arms:true,numeric_materials_exact_across_arms:true,hierarchy_exact_across_arms:true,slot0_shader_class_exact_across_arms:true,candidate_source_keys_expected:524,candidate_scene_keys:524,candidate_scene_keys_missing:0,candidate_scene_keys_extra:0,candidate_scene_decoded_pairs:524,candidate_scene_pair_hashes_exact:524,arms:["A","B","A_rollback"].map((name,i)=>({name,bundle_bytes:100,serialized_scene_path_matches:1,serialized_renderer_filter_owner_exact:true,hierarchy_depth:5,exported_chain_vectors_exact:12,geometry_counts_exact:true,ordered_material_rows:3,texture_target_partition:10,uv_exact:27,null_exact:17,nonnull_exact:10,shader_identity_rows:3,saved_keywords_rows:3,numeric_rows:3,binary_slot_gate:true,material_rows:[[5,4],[3,6],[2,7]].map(([n,z],j)=>({ordinal:j,shader_class:j===0||i===1?"packaged_shader":"engine_external",shader_identity_exact:true,keywords_exact:true,numeric_exact:true,slot_population_exact:true,uv_exact:9,nonnull_exact:n,null_exact:z}))}))};
}

function selfTest(){
 const tests=[];const run=(name,mut,ok)=>{const q=fixture();mut(q);try{const r=audit(q);tests.push({name,pass:ok&&r.binaryBundleAdmitted&&!r.androidRuntimeDrawProved})}catch(e){tests.push({name,pass:!ok,error:ok?e.message:undefined})}};
 run("complete bounded binary proof",()=>{},true);
 run("local TRS need not all match exported",q=>{q.arms[0].exported_chain_vectors_exact=11},true);
 run("incomplete bundle catalog",q=>{q.candidate_scene_decoded_pairs=523},false);
 run("pair hash mismatch",q=>{q.candidate_scene_pair_hashes_exact=523},false);
 run("extra variant",q=>{q.candidate_scene_keys_extra=1},false);
 run("texture drift",q=>{q.texture_payloads_exact_across_arms=false},false);
 run("material drift",q=>{q.numeric_materials_exact_across_arms=false},false);
 run("baseline shader also packaged in Android bundles",q=>{for(const i of [0,2])for(const j of [1,2])q.arms[i].material_rows[j].shader_class="packaged_shader"},true);
 run("wrong shader in B",q=>{q.arms[1].material_rows[1].shader_class="engine_external"},false);
 run("wrong per slot partition despite total",q=>{q.arms[0].material_rows[1].nonnull_exact++;q.arms[0].material_rows[2].nonnull_exact--},false);
 run("incorrect slot total",q=>{q.arms[0].uv_exact=26},false);
 run("rollback not verified",q=>{q.rollback_binary_graph_exact=false},false);
 run("unsupported original scene proof",q=>{q.full_original_scene_import_verified=true},false);
 run("runtime claim",q=>{q.android_runtime_draw_verified=true},false);
 run("partial arms",q=>{q.arms.pop()},false);
 run("invalid bounds",q=>{q.arms[0].exported_chain_vectors_exact=16},false);
 return tests;
}
const arg=process.argv[2];if(arg==='--self-test'){const t=selfTest();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}else{try{const q=JSON.parse(readFileSync(arg,'utf8'));console.log(JSON.stringify(audit(q.observation??q.observed??q),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
