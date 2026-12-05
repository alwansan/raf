// Source-free aggregate audit. No raw raster, source assets or full-game admission.
import {readFileSync} from 'node:fs';
function audit(batch,bundle,receipts){
 const issues=[],check=(v,k)=>{if(!v)issues.push(k);return !!v},num=(n,m=16384)=>Number.isInteger(n)&&n>=0&&n<=m,all=(o,ks)=>ks.every(k=>o?.[k]===true),none=(o,ks)=>ks.every(k=>o?.[k]===false),sum=(a,k)=>a.reduce((s,v)=>s+v[k],0);
 const scope=["white_mesh_repair_verified","game_runtime","physical_phone","full_original_scene_import_verified","original_lighting_verified","actual_engine_selected_module_pairs_verified","XAPK","original_payload_exported"];
 const fields=["chromatic","neutral_dark","neutral_mid","neutral_bright","near_white"],histKeys=["contribution",...fields,"magenta_like","exact_white","alpha_only","rgb_unchanged"];
 const armFlags=["bundle_sha_exact","scene_path_exact","scene_loaded","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","bounds_exact","material_partition_exact","shader_partition_exact","bindings_stable","scene_unloaded"];
 const caseFlags=["rollback_binary_graph_exact","mesh_geometry_fields_exact_across_arms","texture_payloads_exact_across_arms","numeric_materials_exact_across_arms","hierarchy_exact_across_arms"];
 const observedStatus="OBSERVED_SINGLE_NEW_SAMPLE_ANDROID_RASTER_ABA",batchStatus="OBSERVED_FOUR_NEW_SAMPLE_ANDROID_RASTER_ABA";
 check(none(batch,scope),"batch scope");
 check(bundle?.status==="OBSERVED_FOUR_TRACED_ANDROID_SCENE_BUNDLES_ABA"&&bundle.verified_binary_cases===4&&bundle.editor_scene_bundles_built===12&&bundle.total_exact_candidate_pairs_across_cases===2096&&bundle.cases?.length===4&&bundle.android_runtime_draw_verified===false,"binary prerequisite");
 check(Array.isArray(batch?.cases)&&batch.cases.length===4&&Array.isArray(receipts)&&receipts.length===4,"case population");
 const rows=[];
 for(let i=0;i<4;i++){
  const c=batch?.cases?.[i],b=bundle?.cases?.[i],r=receipts?.[i];
  if(!c||!b){issues.push("missing case "+i);continue}
  const tag=k=>i+":"+k;
  check(c.case_index===i&&b.case_index===i&&b.admitted===true&&all(b,caseFlags)&&b.candidate_scene_keys===524&&b.candidate_scene_decoded_pairs===524&&b.candidate_scene_pair_hashes_exact===524&&b.candidate_scene_keys_missing===0&&b.candidate_scene_keys_extra===0&&b.arms?.length===3&&b.arms.every(a=>a.binary_slot_gate===true),tag("binary case"));
  check(num(c.transport_exit,255)&&num(c.verification_exit,255),tag("exit codes"));
  const observed=c.transport_exit===0&&c.verification_exit===0&&r?.status===observedStatus;
  check(c.raster_observed===observed,tag("raster status"));
  let row={case_index:i,observed,visibleViews:0,producerRepairViews:0,independentRepairViews:0,baselineWhite:0,candidateWhite:0,baselineChroma:0,candidateChroma:0};
  rows.push(row);
  if(!observed){
   check(c.case_white_repair_evidence===false&&["visible_candidate_views","white_to_chromatic_views","baseline_exact_white_pixels","candidate_exact_white_pixels","baseline_chromatic_pixels","candidate_chromatic_pixels"].every(k=>c[k]===0),tag("failed case claims"));continue;
  }
  check(r.case_index===i&&r.phase==="complete"&&r.actual_backend==="Vulkan"&&r.device_family==="lavapipe"&&r.guest_api===30&&r.graphics_multi_threaded===false&&r.private_raster_frames_exact===24&&all(r,["repeat_rollback_exact","clean_exit","four_input_byte_comparisons","layer_disabled_exact","actual_scene_subset_loaded"]),tag("runtime prerequisites"));
  check(none(r,scope),tag("runtime scope"));
  check(r.arms?.length===3&&r.views?.length===2&&c.views?.length===2,tag("arm/view population"));
  if(r.arms?.length!==3||r.views?.length!==2||c.views?.length!==2)continue;
  const bindings=[];let supported=true;
  for(let j=0;j<3;j++){
   let a=r.arms[j],t=b.arms?.[j]; if(!t){issues.push(tag("missing binary arm"));continue}
   check(a.name===["A","B","A_rollback"][j]&&a.name===t.name&&all(a,armFlags)&&a.shader_names_exact===1&&a.hierarchy_depth===t.hierarchy_depth&&a.captured_frames===8,tag("arm "+j));
   check(num(a.shader_supported_rows,1),tag("support count "+j));supported=supported&&a.shader_supported_rows===1;
   bindings.push(a.exposed_slot_rows===9&&a.uv_exact===9&&a.nonnull_exact===t.nonnull_exact&&a.null_exact===t.null_exact&&a.texture_partition===t.texture_target_partition&&a.texture_shapes_exact===t.texture_target_partition&&a.keyword_rows_exact===1);
  }
  check(r.actual_exposed_material_bindings_exact===bindings.every(Boolean)&&r.actual_candidate_exposed_material_bindings_exact===bindings[1]&&r.shader_supported_rows_all_arms===supported,tag("binding/support claims"));
  for(let j=0;j<2;j++){
   let v=r.views[j],p=c.views[j],a=v.baseline,d=v.candidate,vt=k=>tag("view "+j+" "+k);
   if(!a||!d){issues.push(vt("hist missing"));continue}
   for(let [k,h] of [["A",a],["B",d]]){
    check(histKeys.every(k=>num(h[k]))&&h.contribution===sum(fields.map(k=>({n:h[k]})),"n")&&h.exact_white<=h.near_white&&h.magenta_like<=h.chromatic&&h.rgb_unchanged===16384-h.contribution&&h.alpha_only<=h.rgb_unchanged&&h.near_white_per_mille===(h.contribution?Math.floor(1000*h.near_white/h.contribution):null),vt(k+" histogram"));
   }
   check(v.view===j&&p.view===j&&v.repeat_and_rollback_exact===true&&typeof v.visibility_mask_equal==="boolean",vt("identity"));
   check(v.near_white_pixel_delta===d.near_white-a.near_white&&v.exact_white_pixel_delta===d.exact_white-a.exact_white&&v.chromatic_pixel_delta===d.chromatic-a.chromatic,vt("deltas"));
   const lower=Math.max(Math.abs(d.exact_white-a.exact_white),Math.abs(d.magenta_like-a.magenta_like),Math.abs(d.alpha_only-a.alpha_only),(["rgb_unchanged",...fields].reduce((s,k)=>s+Math.abs(a[k]-d[k]),0))/2);
   const upper=Math.min(16384,(v.visibility_mask_equal?a.contribution:a.contribution+d.contribution)+a.alpha_only+d.alpha_only);
   check(num(v.changed_pixels)&&v.changed_pixels>=lower&&v.changed_pixels<=upper&&(!v.visibility_mask_equal||a.contribution===d.contribution),vt("pixel bounds/mask"));
   const repair=a.contribution>0&&a.exact_white>0&&d.contribution>0&&v.visibility_mask_equal&&d.exact_white<a.exact_white&&d.chromatic>a.chromatic&&d.magenta_like===0&&bindings[1]===true;
   check(p.baseline_exact_white===a.exact_white&&p.candidate_exact_white===d.exact_white&&p.baseline_chromatic===a.chromatic&&p.candidate_chromatic===d.chromatic&&p.baseline_visible===a.contribution&&p.candidate_visible===d.contribution&&p.candidate_magenta===d.magenta_like&&p.visibility_mask_equal===v.visibility_mask_equal&&p.white_to_chromatic_evidence===repair,vt("aggregate replay"));
   row.visibleViews+=Number(d.contribution>0);row.producerRepairViews+=Number(repair);row.independentRepairViews+=Number(repair&&r.arms[1].shader_supported_rows===1);row.baselineWhite+=a.exact_white;row.candidateWhite+=d.exact_white;row.baselineChroma+=a.chromatic;row.candidateChroma+=d.chromatic;
  }
  check(c.visible_candidate_views===row.visibleViews&&c.white_to_chromatic_views===row.producerRepairViews&&c.case_white_repair_evidence===(row.producerRepairViews===2)&&c.baseline_exact_white_pixels===row.baselineWhite&&c.candidate_exact_white_pixels===row.candidateWhite&&c.baseline_chromatic_pixels===row.baselineChroma&&c.candidate_chromatic_pixels===row.candidateChroma,tag("case totals"));
  check(r.android_runtime_draw_verified===(row.visibleViews===2)&&r.candidate_visible_views===row.visibleViews&&r.baseline_visible_views===r.views.filter(v=>v.baseline.contribution>0).length&&r.candidate_chromatic_views===r.views.filter(v=>v.candidate.chromatic>0).length&&r.candidate_changed_views===r.views.filter(v=>v.changed_pixels>0).length&&r.candidate_no_magenta===r.views.every(v=>v.candidate.magenta_like===0),tag("runtime totals"));
 }
 const observed=rows.filter(x=>x.observed).length,repair=rows.filter(x=>x.producerRepairViews===2).length;
 check(batch.observed_cases===observed&&batch.private_raster_frames_exact===24*observed&&batch.visible_candidate_views===sum(rows,"visibleViews")&&batch.cases_with_white_to_chromatic_evidence===repair&&batch.views_with_white_to_chromatic_evidence===sum(rows,"producerRepairViews")&&batch.status===(observed===4?batchStatus:"INCONCLUSIVE"),"batch totals");
 return {aggregateConsistent:issues.length===0,issues,observedCases:observed,independentRepairCases:issues.length?0:rows.filter(x=>x.independentRepairViews===2).length,independentRepairViews:issues.length?0:sum(rows,"independentRepairViews"),rows,fullGameVerified:false};
}
function fixture(){
 const neg={white_mesh_repair_verified:false,game_runtime:false,physical_phone:false,full_original_scene_import_verified:false,original_lighting_verified:false,actual_engine_selected_module_pairs_verified:false,XAPK:false,original_payload_exported:false};
 const names=["A","B","A_rollback"],depths=[7,9,10,10],ns=[4,3,3,3];
 const bundle={status:"OBSERVED_FOUR_TRACED_ANDROID_SCENE_BUNDLES_ABA",verified_binary_cases:4,editor_scene_bundles_built:12,total_exact_candidate_pairs_across_cases:2096,android_runtime_draw_verified:false,cases:[]};
 const batch={...neg,status:"OBSERVED_FOUR_NEW_SAMPLE_ANDROID_RASTER_ABA",observed_cases:4,private_raster_frames_exact:96,visible_candidate_views:8,cases_with_white_to_chromatic_evidence:4,views_with_white_to_chromatic_evidence:8,cases:[]},receipts=[];
 const h=(white,chroma)=>({contribution:10,chromatic:chroma,near_white:white,exact_white:white,neutral_dark:0,neutral_mid:0,neutral_bright:0,magenta_like:0,alpha_only:0,rgb_unchanged:16374,near_white_per_mille:white*100});
 for(let i=0;i<4;i++){
  const ba=names.map(name=>({name,hierarchy_depth:depths[i],nonnull_exact:ns[i],null_exact:9-ns[i],texture_target_partition:ns[i],binary_slot_gate:true}));
  bundle.cases.push({case_index:i,admitted:true,rollback_binary_graph_exact:true,mesh_geometry_fields_exact_across_arms:true,texture_payloads_exact_across_arms:true,numeric_materials_exact_across_arms:true,hierarchy_exact_across_arms:true,candidate_scene_keys:524,candidate_scene_decoded_pairs:524,candidate_scene_pair_hashes_exact:524,candidate_scene_keys_missing:0,candidate_scene_keys_extra:0,arms:ba});
  const arms=ba.map(t=>({...t,bundle_sha_exact:true,scene_path_exact:true,scene_loaded:true,geometry_counts_exact:true,active_layer_exact:true,world_matrix_within_tolerance:true,bounds_exact:true,material_partition_exact:true,shader_partition_exact:true,bindings_stable:true,scene_unloaded:true,shader_names_exact:1,captured_frames:8,shader_supported_rows:1,exposed_slot_rows:9,uv_exact:9,texture_partition:t.texture_target_partition,texture_shapes_exact:t.texture_target_partition,keyword_rows_exact:1}));
  receipts.push({...neg,status:"OBSERVED_SINGLE_NEW_SAMPLE_ANDROID_RASTER_ABA",phase:"complete",case_index:i,actual_backend:"Vulkan",device_family:"lavapipe",guest_api:30,graphics_multi_threaded:false,private_raster_frames_exact:24,repeat_rollback_exact:true,clean_exit:true,four_input_byte_comparisons:true,layer_disabled_exact:true,actual_scene_subset_loaded:true,actual_exposed_material_bindings_exact:true,actual_candidate_exposed_material_bindings_exact:true,shader_supported_rows_all_arms:true,android_runtime_draw_verified:true,baseline_visible_views:2,candidate_visible_views:2,candidate_chromatic_views:2,candidate_changed_views:2,candidate_no_magenta:true,arms,views:[0,1].map(view=>({view,baseline:h(10,0),candidate:h(0,10),repeat_and_rollback_exact:true,visibility_mask_equal:true,changed_pixels:10,near_white_pixel_delta:-10,exact_white_pixel_delta:-10,chromatic_pixel_delta:10}))});
  batch.cases.push({case_index:i,transport_exit:0,verification_exit:0,raster_observed:true,visible_candidate_views:2,white_to_chromatic_views:2,case_white_repair_evidence:true,baseline_exact_white_pixels:20,candidate_exact_white_pixels:0,baseline_chromatic_pixels:0,candidate_chromatic_pixels:20,views:[0,1].map(view=>({view,baseline_exact_white:10,candidate_exact_white:0,baseline_chromatic:0,candidate_chromatic:10,baseline_visible:10,candidate_visible:10,candidate_magenta:0,visibility_mask_equal:true,white_to_chromatic_evidence:true}))});
 }
 return {batch,bundle,receipts};
}
function selfTest(){
 const run=x=>audit(x.batch,x.bundle,x.receipts),x=fixture(),good=run(x),results=[good.aggregateConsistent&&good.independentRepairCases===4];
 const bad=[
 x=>x.batch.game_runtime=true,
 x=>x.bundle.cases[1].candidate_scene_pair_hashes_exact--,
 x=>x.receipts[0].arms[1].world_matrix_within_tolerance=false,
 x=>x.receipts[0].views[0].baseline.near_white=9,
 x=>x.receipts[1].views[0].candidate.rgb_unchanged--,
 x=>x.receipts[2].views[0].candidate.magenta_like=11,
 x=>x.receipts[3].views[0].changed_pixels=1,
 x=>x.receipts[0].views[0].changed_pixels=11,
 x=>x.receipts[1].views[0].chromatic_pixel_delta=9,
 x=>x.receipts[2].views[1].candidate.contribution=9,
 x=>x.batch.cases[0].views[1].white_to_chromatic_evidence=false,
 x=>x.batch.cases[1].transport_exit=1,
 x=>x.batch.private_raster_frames_exact=95,
 x=>x.receipts[3].actual_candidate_exposed_material_bindings_exact=false,
 x=>x.receipts[1].arms[1].shader_supported_rows=0
 ];
 for(const f of bad){let y=fixture();f(y);results.push(!run(y).aggregateConsistent)}
 let y=fixture();y.receipts[0].arms[1].shader_supported_rows=0;y.receipts[0].shader_supported_rows_all_arms=false;let a=run(y);results.push(a.aggregateConsistent&&a.independentRepairCases===3);
 let z=fixture();z.receipts[0]=null;Object.assign(z.batch.cases[0],{transport_exit:2,verification_exit:2,raster_observed:false,visible_candidate_views:0,white_to_chromatic_views:0,case_white_repair_evidence:false,baseline_exact_white_pixels:0,candidate_exact_white_pixels:0,baseline_chromatic_pixels:0,candidate_chromatic_pixels:0});delete z.batch.cases[0].views;Object.assign(z.batch,{status:"INCONCLUSIVE",observed_cases:3,private_raster_frames_exact:72,visible_candidate_views:6,cases_with_white_to_chromatic_evidence:3,views_with_white_to_chromatic_evidence:6});a=run(z);results.push(a.aggregateConsistent&&a.observedCases===3&&a.independentRepairCases===3);
 return {passed:results.filter(Boolean).length,total:results.length,ok:results.every(Boolean)};
}
const [mode,...paths]=process.argv.slice(2);
let r;if(mode==='--self-test'&&!paths.length)r=selfTest();else if(mode==='audit'&&paths.length===3)r=audit(...paths.map(p=>JSON.parse(readFileSync(p,'utf8'))));else throw Error('Use --self-test or audit batch.json bundle.json receipts-array.json');
console.log(JSON.stringify(r,null,2));if(!(r.ok??r.aggregateConsistent))process.exitCode=1;
