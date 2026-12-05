// Independent aggregate-only material subset counterfactual audit; no original raw frames.
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function audit(q){
 const N=16384,u=x=>Number.isInteger(x)&&x>=0&&x<=N;
 const histKeys=["contribution","chromatic","magenta_like","neutral_dark","neutral_mid","neutral_bright","near_white","exact_white","alpha_only","rgb_unchanged"];
 function hist(x){need(x&&histKeys.every(k=>u(x[k])),"histogram");need(x.contribution===x.chromatic+x.neutral_dark+x.neutral_mid+x.neutral_bright+x.near_white&&x.exact_white<=x.near_white&&x.magenta_like<=x.chromatic&&x.rgb_unchanged===N-x.contribution&&x.alpha_only<=x.rgb_unchanged,"histogram partition");need(x.near_white_per_mille===(x.contribution?Math.floor(1000*x.near_white/x.contribution):null),"near-white ratio")}
 function diffBounds(a,b,d){need(u(d)&&d>=Math.max(...histKeys.map(k=>Math.abs(a[k]-b[k])))&&d<=Math.min(N,a.contribution+a.alpha_only+b.contribution+b.alpha_only),"pixel difference bounds")}
 const flags=["bundle_sha_exact","scene_path_exact","scene_loaded","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","bounds_exact","material_partition_exact","shader_partition_exact","bindings_stable","scene_unloaded","mask_shader_supported","all_mask_bindings_exact","mask_restored"];
 need(q.status==="OBSERVED_TRACED_SCENE_ANDROID_SLOT_COUNTERFACTUALS"&&q.phase==="complete","status");
 for(const k of ["game_runtime","physical_phone","white_mesh_repair_verified","full_original_scene_import_verified","original_payload_exported","original_lighting_verified","XAPK","actual_engine_selected_module_pairs_verified","exclusive_pixel_attribution_verified"])need(q[k]===false,"scope "+k);
 for(const k of ["clean_exit","four_input_byte_comparisons","layer_disabled_exact","all_masks_repeat_and_rollback_exact","zero_mask_clear_exact","all_material_bindings_exact","geometry_unchanged","android_runtime_draw_verified","diagnostic_mask_only"])need(q[k]===true,"control "+k);
 need(q.actual_receipt_status==="OBSERVED"&&q.actual_backend==="Vulkan"&&q.guest_api===30&&q.private_raster_frames_exact===108,"guest");
 need(Array.isArray(q.arms)&&q.arms.length===3&&q.arms.every((a,i)=>a.name===["A","B","A_rollback"][i]&&flags.every(k=>a[k]===true)&&a.captured_frames===36&&a.hierarchy_depth===5&&a.shader_names_exact===3&&a.shader_supported_rows===3&&a.keyword_rows_exact===3&&a.exposed_slot_rows===27&&a.uv_exact===27&&a.nonnull_exact===10&&a.null_exact===17&&a.texture_partition===10&&a.texture_shapes_exact===10),"arm");
 need(Array.isArray(q.views)&&q.views.length===2,"views");
 const evidence=[];
 for(const [i,v] of q.views.entries()){
  need(v.view===i&&v.all_mask_repeats_and_rollback_exact===true&&Array.isArray(v.arms)&&v.arms.length===2,"view");
  for(const [j,a] of v.arms.entries()){
   need(a.arm===["A","B"][j]&&Array.isArray(a.masks)&&a.masks.length===8&&Array.isArray(a.slot_counterfactuals)&&a.slot_counterfactuals.length===3,"mask population");
   a.masks.forEach((h,m)=>{need(h.mask===m,"mask index");hist(h)});
   need(a.masks[0].contribution===0&&a.masks[0].alpha_only===0,"zero mask");
   const full=a.masks[7],W=full.exact_white;
   for(const [k,r] of a.slot_counterfactuals.entries()){
    const iso=a.masks[1<<k],omit=a.masks[7^(1<<k)];
    need(r.slot===k&&r.full_exact_white===W&&r.full_near_white===full.near_white,"white scope");
    const same=r.full_white_same_isolated,removed=r.full_white_removed_without_slot,retained=r.full_white_same_without_slot,nearRemoved=r.full_near_white_removed_without_slot,delta=r.full_pixels_changed_without_slot;
    need([same,removed,retained,nearRemoved,delta].every(u),"counterfactual counts");
    need(same<=Math.min(W,iso.exact_white)&&removed>=Math.max(0,W-omit.exact_white)&&removed<=W&&retained<=Math.min(W-removed,omit.exact_white),"exact white relation");
    need(nearRemoved>=Math.max(0,full.near_white-omit.near_white)&&nearRemoved<=full.near_white,"near white relation");
    need(delta>=Math.max(W-retained,nearRemoved,removed),"changed white relation");diffBounds(full,omit,delta);
    evidence.push({view:i,arm:a.arm,slot:k,fullWhite:W,isolatedSameWhite:same,whiteRemovedWhenOmitted:removed,whiteRetainedSame:retained,whiteBothIsolatedSameAndRemovedLower:Math.max(0,same+removed-W),whiteBothIsolatedSameAndRemovedUpper:Math.min(same,removed),nearWhiteRemoved:nearRemoved,rgbaChangedWhenOmitted:delta});
   }
  }
  need(Array.isArray(v.mask_candidate_changes)&&v.mask_candidate_changes.length===8,"candidate masks");
  for(const [m,r] of v.mask_candidate_changes.entries()){
   let a=v.arms[0].masks[m],b=v.arms[1].masks[m];need(r.mask===m&&r.near_white_delta===b.near_white-a.near_white&&r.chromatic_delta===b.chromatic-a.chromatic,"candidate delta");diffBounds(a,b,r.changed_pixels);
  }
 }
 return {scopedCounterfactualsAdmitted:true,exclusivePixelAttributionProved:false,originalGameRepairProved:false,frames:108,evidence};
}

function fixture(){
 const h=(m)=>{let w=m&1?1:0,c=m&1?0:m&2?1:0;return {mask:m,contribution:w+c,chromatic:c,magenta_like:0,neutral_dark:0,neutral_mid:0,neutral_bright:0,near_white:w,exact_white:w,alpha_only:0,rgb_unchanged:16384-w-c,near_white_per_mille:w+c?1000*w:null}};
 const flags=["bundle_sha_exact","scene_path_exact","scene_loaded","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","bounds_exact","material_partition_exact","shader_partition_exact","bindings_stable","scene_unloaded","mask_shader_supported","all_mask_bindings_exact","mask_restored"];
 return {status:"OBSERVED_TRACED_SCENE_ANDROID_SLOT_COUNTERFACTUALS",phase:"complete",game_runtime:false,physical_phone:false,white_mesh_repair_verified:false,full_original_scene_import_verified:false,original_payload_exported:false,original_lighting_verified:false,XAPK:false,actual_engine_selected_module_pairs_verified:false,exclusive_pixel_attribution_verified:false,clean_exit:true,four_input_byte_comparisons:true,layer_disabled_exact:true,all_masks_repeat_and_rollback_exact:true,zero_mask_clear_exact:true,all_material_bindings_exact:true,geometry_unchanged:true,android_runtime_draw_verified:true,diagnostic_mask_only:true,actual_receipt_status:"OBSERVED",actual_backend:"Vulkan",guest_api:30,private_raster_frames_exact:108,arms:["A","B","A_rollback"].map(name=>({name,...Object.fromEntries(flags.map(k=>[k,true])),captured_frames:36,hierarchy_depth:5,shader_names_exact:3,shader_supported_rows:3,keyword_rows_exact:3,exposed_slot_rows:27,uv_exact:27,nonnull_exact:10,null_exact:17,texture_partition:10,texture_shapes_exact:10})),views:[0,1].map(view=>({view,all_mask_repeats_and_rollback_exact:true,arms:["A","B"].map(arm=>({arm,masks:Array.from({length:8},(_,i)=>h(i)),slot_counterfactuals:[0,1,2].map(slot=>({slot,full_exact_white:1,full_near_white:1,full_white_same_isolated:+(slot===0),full_white_removed_without_slot:+(slot===0),full_white_same_without_slot:+(slot!==0),full_near_white_removed_without_slot:+(slot===0),full_pixels_changed_without_slot:+(slot===0)}))})),mask_candidate_changes:Array.from({length:8},(_,mask)=>({mask,changed_pixels:0,near_white_delta:0,chromatic_delta:0}))}))};
}

function selfTest(){
 const t=[];function run(name,mut,ok){let q=fixture();mut(q);try{audit(q);t.push({name,pass:ok})}catch(e){t.push({name,pass:!ok,error:ok?e.message:undefined})}}
 run("bounded counterfactual",()=>{},true);
 run("no exclusive attribution",q=>q.exclusive_pixel_attribution_verified=true,false);
 run("false game repair",q=>q.white_mesh_repair_verified=true,false);
 run("unadmitted subset",q=>q.arms[1].mask_restored=false,false);
 run("missing frame",q=>q.arms[1].captured_frames=35,false);
 run("omission count contradicts histogram",q=>q.views[0].arms[1].slot_counterfactuals[0].full_white_removed_without_slot=0,false);
 run("isolated match impossible",q=>q.views[0].arms[1].slot_counterfactuals[1].full_white_same_isolated=1,false);
 run("overlapping removed and retained white",q=>q.views[0].arms[1].slot_counterfactuals[0].full_white_same_without_slot=1,false);
 run("hidden change",q=>q.views[0].arms[1].slot_counterfactuals[0].full_pixels_changed_without_slot=0,false);
 run("incorrect delta",q=>q.views[0].mask_candidate_changes[7].chromatic_delta=1,false);
 run("missing mask",q=>q.views[0].arms[0].masks.pop(),false);
 run("no clear mask",q=>q.views[0].arms[0].masks[0]={...q.views[0].arms[0].masks[1],mask:0},false);
 run("incorrect near-white ratio",q=>q.views[0].arms[0].masks[7].near_white_per_mille=999,false);
 run("bad changed upper bound",q=>q.views[0].mask_candidate_changes[7].changed_pixels=3,false);
 return t;
}
const arg=process.argv[2];if(arg==='--self-test'){const t=selfTest();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}else{try{const q=JSON.parse(readFileSync(arg,'utf8'));console.log(JSON.stringify(audit(q.observation??q),null,2))}catch(e){console.error(e.message);process.exitCode=2;}}
