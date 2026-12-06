// Independent aggregate-only audit of private source-derived Android skybox run.
// Not a pixel replay or original parity. Authenticate CI metadata separately.
import fs from "node:fs";
function audit(o){
 const need=(x,l)=>{if(!x)throw Error(l)},count=(x,max)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
 const bool=x=>typeof x==="boolean",N=256,M=18;
 const labels=["clear","custom","authored_a","authored_b","source","authored_a_rollback"];
 const fields=["raw0","raw1","hdr0","hdr1","decoded0","decoded1"];
 const authored=["authored_a","authored_b","authored_a_rollback"];
 const sameKeys=(x,k)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).sort().join(",")===[...k].sort().join(",");
 const sum=(a,k)=>a.reduce((t,x)=>t+x[k],0);
 need(["game_runtime","physical_phone","original_skybox_render_equivalence_verified","original_generated_reflection_equivalence_verified","white_mesh_repair_verified","original_payload_exported","XAPK"].every(k=>o[k]===false),"scope");
 const completed=o.status==="OBSERVED_SOURCE_SKYBOX_ANDROID_CANDIDATE";
 need(completed||o.status==="INCONCLUSIVE","status");
 if(completed)need(o.phase==="complete"&&o.measurement_complete===true,"complete");
 else need(["history","guest_receipt","camera_raster","engine_reflection_slots","control_gate"].includes(o.phase)&&o.measurement_complete!==true,"partial");
 if(!o.sky_rows){
   need(!completed,"missing_rasters");
   return {classification:"INCONCLUSIVE",failure_phase:o.phase,original_equivalence_verified:false,runtime_game_verified:false};
 }
 need(sameKeys(o.sky_rows,labels),"sky_labels");
 for(const label of labels){
   const rows=o.sky_rows[label],isAuthored=authored.includes(label);
   need(Array.isArray(rows)&&rows.length===6,"view_count");
   for(const r of rows){
     need(["finite_rgb","repeat_a_exact","repeat_b_exact","dual_clear_equal","exact_white","exact_black","unique_rgb","both_clear_baselines_changed"].every(k=>count(r[k],N)),"raster_counts");
     need(r.unique_rgb>=1&&r.exact_white+r.exact_black<=r.finite_rgb,"raster_partition");
     if(label==="clear")need(r.both_clear_baselines_changed===0,"clear_self");
     if(isAuthored)need(count(r.authored_exact_a,N)&&count(r.authored_exact_b,N),"authored_counts");
   }
 }
 const clear=o.sky_rows.clear.every(r=>r.finite_rgb===N&&r.repeat_a_exact===N&&r.repeat_b_exact===N&&r.dual_clear_equal===0&&r.unique_rgb===1);
 const authoredSky=authored.every(k=>o.sky_rows[k].every(r=>r.dual_clear_equal===N&&r.authored_exact_a===N&&r.authored_exact_b===N&&r.repeat_a_exact===N&&r.repeat_b_exact===N));
 const src=o.sky_rows.source;
 const independent=sum(src,"dual_clear_equal"),changed=sum(src,"both_clear_baselines_changed"),finite=sum(src,"finite_rgb");
 const repeatA=sum(src,"repeat_a_exact"),repeatB=sum(src,"repeat_b_exact");
 const nonclear=clear&&authoredSky&&independent===6*N&&changed===6*N&&finite===6*N;
 need(o.clear_control_exact===clear&&o.authored_sky_controls_exact===authoredSky&&o.source_dual_clear_independent_pixels===independent&&o.source_both_clear_baselines_changed_pixels===changed&&o.source_finite_pixels===finite&&o.source_sky_raster_clearly_nonclear===nonclear,"raster_aggregate");
 const result={classification:"PARTIAL_RASTER_MEASUREMENT",source_pixels_per_background:6*N,source_finite_rgb:finite,source_dual_clear_equal_rgb:independent,source_both_clear_baselines_changed_rgb:changed,source_repeat_a_equal_rgb:repeatA,source_repeat_b_equal_rgb:repeatB,source_white_rgb:sum(src,"exact_white"),source_black_rgb:sum(src,"exact_black"),source_nonclear_reported:nonclear,source_stable_nonclear_rgb:nonclear&&repeatA===6*N&&repeatB===6*N,original_equivalence_verified:false,runtime_game_verified:false};
 if(!o.probe_contrast){need(!completed,"missing_probe");return result}
 need(sameKeys(o.probe_contrast,["clear","custom","authored_b","source","authored_a_rollback"])&&sameKeys(o.probe_finite,labels)&&sameKeys(o.probe_repeats_exact,labels),"probe_schema");
 for(const k of Object.keys(o.probe_contrast))need(sameKeys(o.probe_contrast[k],fields)&&fields.every(f=>count(o.probe_contrast[k][f],M)),"probe_contrast");
 for(const k of labels)need(sameKeys(o.probe_finite[k],fields)&&fields.every(f=>count(o.probe_finite[k][f],M))&&bool(o.probe_repeats_exact[k]),"probe_finite_repeat");
 need(bool(o.custom_cube_positive_control_exact)&&bool(o.authored_sky_rollback_exact)&&count(o.environment_update_exceptions,4),"control_scope");
 need(o.source_material_loaded_exact===true&&o.actual_guest_renderer===true&&o.skybox_mode_readback_exact===true&&o.manual_global_binding===false&&o.no_local_probes===true&&o.source_probe_original_cube_comparison===false&&bool(o.clean_exit),"guest_scope");
 if(completed)need(clear&&authoredSky&&o.custom_cube_positive_control_exact&&o.authored_sky_rollback_exact&&o.clean_exit,"control_gate");
 const allFinite=k=>fields.every(f=>o.probe_finite[k][f]===M);
 const allRollback=fields.every(f=>o.probe_contrast.authored_a_rollback[f]===0);
 const reproducible=["authored_a","authored_b","authored_a_rollback","source"].every(k=>o.probe_repeats_exact[k]&&allFinite(k));
 const reflectedFields=fields.filter(f=>o.probe_contrast.authored_b[f]>0);
 // Counts describe first capture only. A/B/A contrast with repeats is stronger
 // than a request to DynamicGI, but cannot prove engine refresh or original cube.
 return {...result,classification:completed?"CANDIDATE_GUEST_MEASUREMENT_ONLY":"PARTIAL_GUEST_MEASUREMENT",source_probe_finite_fields:fields.filter(f=>o.probe_finite.source[f]===M).length,source_probe_repeat_exact:o.probe_repeats_exact.source,authored_probe_ab_changed_fields:reflectedFields,authored_probe_rollback_exact:allRollback,authored_probe_aba_observed:reproducible&&allRollback&&reflectedFields.length>0,source_probe_changed_fields:fields.filter(f=>o.probe_contrast.source[f]>0),environment_update_exceptions:o.environment_update_exceptions,original_cube_comparison:false,original_shader_pixel_parity:false,reflection_refresh_verified:false};
}
function selfTest(){
 const labels=["clear","custom","authored_a","authored_b","source","authored_a_rollback"],fields=["raw0","raw1","hdr0","hdr1","decoded0","decoded1"];
 const f=n=>Object.fromEntries(fields.map(x=>[x,n]));
 const o={status:"OBSERVED_SOURCE_SKYBOX_ANDROID_CANDIDATE",phase:"complete",measurement_complete:true,game_runtime:false,physical_phone:false,original_skybox_render_equivalence_verified:false,original_generated_reflection_equivalence_verified:false,white_mesh_repair_verified:false,original_payload_exported:false,XAPK:false,sky_rows:Object.fromEntries(labels.map(k=>[k,Array.from({length:6},()=>({finite_rgb:256,repeat_a_exact:256,repeat_b_exact:256,dual_clear_equal:k==="clear"||k==="custom"?0:256,exact_white:0,exact_black:0,unique_rgb:k==="source"?8:1,both_clear_baselines_changed:k==="clear"||k==="custom"?0:256,...(k.startsWith("authored_")?{authored_exact_a:256,authored_exact_b:256}:{})}))])),clear_control_exact:true,authored_sky_controls_exact:true,source_dual_clear_independent_pixels:1536,source_both_clear_baselines_changed_pixels:1536,source_finite_pixels:1536,source_sky_raster_clearly_nonclear:true,custom_cube_positive_control_exact:true,probe_contrast:Object.fromEntries(labels.filter(k=>k!=="authored_a").map(k=>[k,f(k==="authored_a_rollback"?0:18)])),probe_finite:Object.fromEntries(labels.map(k=>[k,f(18)])),probe_repeats_exact:Object.fromEntries(labels.map(k=>[k,true])),authored_sky_rollback_exact:true,environment_update_exceptions:0,source_material_loaded_exact:true,actual_guest_renderer:true,skybox_mode_readback_exact:true,manual_global_binding:false,no_local_probes:true,source_probe_original_cube_comparison:false,clean_exit:true};
 let n=0;const copy=()=>JSON.parse(JSON.stringify(o));
 function good(fn,check){const x=copy();fn(x);if(!check(audit(x)))throw Error("positive");n++}
 function bad(fn){const x=copy();fn(x);let rejected=false;try{audit(x)}catch{rejected=true}if(!rejected)throw Error("negative");n++}
 good(()=>{},r=>r.source_stable_nonclear_rgb&&r.authored_probe_aba_observed&&!r.reflection_refresh_verified&&!r.original_equivalence_verified);
 good(x=>x.sky_rows.source[0].repeat_b_exact=255,r=>r.source_nonclear_reported&&!r.source_stable_nonclear_rgb);
 good(x=>x.probe_contrast.authored_b=f(0),r=>!r.authored_probe_aba_observed);
 good(x=>x.probe_contrast.authored_a_rollback.raw0=1,r=>!r.authored_probe_rollback_exact&&!r.authored_probe_aba_observed);
 good(x=>x.probe_repeats_exact.source=false,r=>!r.source_probe_repeat_exact&&!r.authored_probe_aba_observed);
 good(x=>{x.sky_rows.source[0].exact_white=256},r=>r.source_white_rgb===256);
 good(x=>{x.status="INCONCLUSIVE";x.phase="control_gate";x.measurement_complete=false;x.custom_cube_positive_control_exact=false},r=>r.classification==="PARTIAL_GUEST_MEASUREMENT");
 bad(x=>x.source_finite_pixels--);bad(x=>x.sky_rows.source[0].dual_clear_equal=257);bad(x=>x.sky_rows.clear[0].both_clear_baselines_changed=1);bad(x=>x.sky_rows.source[0].exact_white=257);bad(x=>x.sky_rows.source[0].exact_black=256+(x.sky_rows.source[0].exact_white=1));bad(x=>x.sky_rows.source.pop());bad(x=>x.sky_rows.authored_a[0].authored_exact_a=255);bad(x=>x.probe_contrast.source.raw0=19);bad(x=>delete x.probe_finite.source.raw1);bad(x=>x.custom_cube_positive_control_exact=false);bad(x=>x.original_skybox_render_equivalence_verified=true);bad(x=>x.source_probe_original_cube_comparison=true);bad(x=>x.manual_global_binding=true);bad(x=>x.environment_update_exceptions=5);bad(x=>x.clean_exit=false);
 return n;
}
const args=process.argv.slice(2);if(args.length!==1)throw Error("usage: --self-test OR observed.json");console.log(JSON.stringify(args[0]==="--self-test"?{controls:selfTest()}:audit(JSON.parse(fs.readFileSync(args[0],"utf8")))));
