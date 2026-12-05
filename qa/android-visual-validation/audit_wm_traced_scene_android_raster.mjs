// Independent aggregate-only audit of actual Android subset raster; never accesses private frames.
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function audit(q){
 const N=16384,uint=x=>Number.isInteger(x)&&x>=0&&x<=N;
 const fields=["contribution","chromatic","magenta_like","neutral_dark","neutral_mid","neutral_bright","near_white","exact_white","alpha_only","rgb_unchanged"];
 const flags=["bundle_sha_exact","scene_path_exact","scene_loaded","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","bounds_exact","material_partition_exact","shader_partition_exact","bindings_stable","scene_unloaded"];
 function hist(h){need(h&&fields.every(k=>uint(h[k])),"histogram");need(h.contribution===h.chromatic+h.neutral_dark+h.neutral_mid+h.neutral_bright+h.near_white&&h.exact_white<=h.near_white&&h.magenta_like<=h.chromatic&&h.rgb_unchanged===N-h.contribution&&h.alpha_only<=h.rgb_unchanged,"histogram partition");need(h.near_white_per_mille===(h.contribution?Math.floor(1000*h.near_white/h.contribution):null),"white ratio")}
 need(q.status==="OBSERVED_TRACED_SCENE_ANDROID_RASTER_ABA"&&q.phase==="complete","status");
 for(const k of ["game_runtime","physical_phone","white_mesh_repair_verified","full_original_scene_import_verified","original_payload_exported","original_lighting_verified","XAPK","actual_engine_selected_module_pairs_verified"])need(q[k]===false,"scope "+k);
 need(q.actual_receipt_status==="OBSERVED"&&q.actual_backend==="Vulkan"&&q.device_family==="lavapipe"&&q.guest_api===30&&q.graphics_multi_threaded===false&&q.guest_phase==="complete","guest");
 need(q.clean_exit&&q.four_input_byte_comparisons&&q.layer_disabled_exact&&q.actual_scene_subset_loaded&&q.private_raster_frames_exact===24&&q.repeat_rollback_exact,"transport");
 need(Array.isArray(q.arms)&&q.arms.length===3&&q.arms.every((x,i)=>x.name===["A","B","A_rollback"][i]&&flags.every(k=>x[k]===true)&&x.hierarchy_depth===5&&x.shader_names_exact===3&&x.captured_frames===8),"arm gate");
 const bindings=q.arms.every(x=>x.exposed_slot_rows===27&&x.uv_exact===27&&x.nonnull_exact===10&&x.null_exact===17&&x.texture_partition===10&&x.texture_shapes_exact===10&&x.keyword_rows_exact===3);
 need(q.actual_exposed_material_bindings_exact===bindings&&q.shader_supported_rows_all_arms===q.arms.every(x=>x.shader_supported_rows===3),"runtime binding claim");
 need(Array.isArray(q.views)&&q.views.length===2,"view scope");
 let base=0,cand=0,chrom=0,changed=0,magenta=0;
 for(const [i,r] of q.views.entries()){
  need(r.view===i&&r.repeat_and_rollback_exact===true&&uint(r.changed_pixels),"view");
  hist(r.baseline);hist(r.candidate);
  need(r.near_white_pixel_delta===r.candidate.near_white-r.baseline.near_white&&r.chromatic_pixel_delta===r.candidate.chromatic-r.baseline.chromatic,"delta");
  const a=r.baseline,b=r.candidate;
  need(r.changed_pixels>=Math.max(...fields.map(k=>Math.abs(a[k]-b[k])))&&r.changed_pixels<=Math.min(N,a.contribution+a.alpha_only+b.contribution+b.alpha_only),"changed pixel bounds");
  base+=+(a.contribution>0);cand+=+(b.contribution>0);chrom+=+(b.chromatic>0);changed+=+(r.changed_pixels>0);magenta+=b.magenta_like;
 }
 need(q.baseline_visible_views===base&&q.candidate_visible_views===cand&&q.candidate_chromatic_views===chrom&&q.candidate_changed_views===changed&&q.candidate_no_magenta===(magenta===0)&&q.android_runtime_draw_verified===(cand===2),"raster claims");
 return {observedSubsetRaster:true,candidateVisibleBothViews:cand===2,candidateChromaticViews:chrom,baselineVisibleViews:base,changedViews:changed,bindingsExact:bindings,candidateMagentaPixels:magenta,originalGameRepairVerified:false,views:q.views};
}

function fixture(){
 const h=(white,chroma)=>({contribution:white+chroma,chromatic:chroma,magenta_like:0,neutral_dark:0,neutral_mid:0,neutral_bright:0,near_white:white,exact_white:white,alpha_only:0,rgb_unchanged:16384-white-chroma,near_white_per_mille:white+chroma?Math.floor(1000*white/(white+chroma)):null});
 const flags=["bundle_sha_exact","scene_path_exact","scene_loaded","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","bounds_exact","material_partition_exact","shader_partition_exact","bindings_stable","scene_unloaded"];
 return {status:"OBSERVED_TRACED_SCENE_ANDROID_RASTER_ABA",phase:"complete",game_runtime:false,physical_phone:false,white_mesh_repair_verified:false,full_original_scene_import_verified:false,original_payload_exported:false,original_lighting_verified:false,XAPK:false,actual_engine_selected_module_pairs_verified:false,actual_receipt_status:"OBSERVED",actual_backend:"Vulkan",device_family:"lavapipe",guest_api:30,graphics_multi_threaded:false,guest_phase:"complete",clean_exit:true,four_input_byte_comparisons:true,layer_disabled_exact:true,actual_scene_subset_loaded:true,private_raster_frames_exact:24,repeat_rollback_exact:true,actual_exposed_material_bindings_exact:true,shader_supported_rows_all_arms:true,arms:["A","B","A_rollback"].map(name=>({name,...Object.fromEntries(flags.map(k=>[k,true])),hierarchy_depth:5,shader_names_exact:3,shader_supported_rows:3,captured_frames:8,exposed_slot_rows:27,uv_exact:27,nonnull_exact:10,null_exact:17,texture_partition:10,texture_shapes_exact:10,keyword_rows_exact:3})),views:[0,1].map(view=>({view,baseline:h(1,0),candidate:h(0,1),changed_pixels:1,repeat_and_rollback_exact:true,near_white_pixel_delta:-1,chromatic_pixel_delta:1})),baseline_visible_views:2,candidate_visible_views:2,candidate_chromatic_views:2,candidate_changed_views:2,candidate_no_magenta:true,android_runtime_draw_verified:true};
}

function tests(){
 const t=[];function run(name,mut,accept){let q=fixture();mut(q);try{audit(q);t.push({name,pass:accept})}catch(e){t.push({name,pass:!accept,error:accept?e.message:undefined})}}
 run("valid scoped raster",()=>{},true);
 run("runtime binding drift retained",q=>{q.arms[1].uv_exact=26;q.actual_exposed_material_bindings_exact=false},true);
 run("white count cannot prove repair",q=>q.white_mesh_repair_verified=true,false);
 run("incorrect alpha partition",q=>q.views[0].candidate.alpha_only=16384,false);
 run("delta contradiction",q=>q.views[0].near_white_pixel_delta=0,false);
 run("impossible changed count",q=>q.views[0].changed_pixels=3,false);
 run("false no magenta",q=>q.views[0].candidate.magenta_like=1,false);
 run("invalid ratio",q=>q.views[0].baseline.near_white_per_mille=0,false);
 run("frame shortage",q=>q.arms[0].captured_frames=7,false);
 run("false binding exact",q=>q.arms[2].uv_exact=26,false);
 run("missing return",q=>q.repeat_rollback_exact=false,false);
 run("unexpected API",q=>q.actual_backend="OpenGLES3",false);
 run("zero contribution still admitted observation",q=>{let r=q.views[0];r.candidate={...r.candidate,contribution:0,chromatic:0,rgb_unchanged:16384,near_white_per_mille:null};r.chromatic_pixel_delta=0;q.candidate_visible_views=1;q.candidate_chromatic_views=1;q.android_runtime_draw_verified=false},true);
 return t;
}
const a=process.argv[2];if(a==='--self-test'){const t=tests();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}else{try{const q=JSON.parse(readFileSync(a,'utf8'));console.log(JSON.stringify(audit(q.observation??q),null,2))}catch(e){console.error(e.message);process.exitCode=2;}}
