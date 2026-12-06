// Independent aggregate-only verification of five authenticated skybox candidates
// and the isolated Vulkan upload/binding test. No private data or pixel replay.
import fs from "node:fs";
const need=(ok,label)=>{if(!ok)throw Error(label)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(p,r,prior){
 const checkReceipt=(x,id,job,head)=>need(x.run_id===id&&x.run_attempt===1&&x.job_id===job&&x.head_sha===head&&x.conclusion==="success"&&x.cleanup.job_step==="success"&&x.cleanup.private_payload_published===false&&x.artifact.zip_opened===false,"receipt_identity_cleanup");
 checkReceipt(p,47635223036,146036693564,"1989f41ecb2109697013852956ad34ca0a7cc15b");
 checkReceipt(r,47636027166,146039317162,"b27d1ccf160940b120fb38f54c94179032e98509");
 checkReceipt(prior,47634315545,146033801050,"ee9c65f6d35237c4367f1b870f93d6c7d2453288");
 const o=p.observation,t=r.observation,s=r.private_staging_observation,old=prior.observation;
 need(o.status==="OBSERVED_SKYBOX_PREFIX_CANDIDATE_PAYLOADS"&&o.payload_phase==="complete"&&o.phase==="complete"&&o.prefix_candidate_payloads_authenticated===true,"payload_gate");
 const {stream_payload:sp,payload_phase, prefix_candidate_payloads_authenticated,source_face_order_verified,runtime_sample_verified,status,...rest}=o;
 const {status:oldStatus,...oldRest}=old;
 need(eq(rest,oldRest),"exact_prior_prefix_replay");
 need(source_face_order_verified===false&&runtime_sample_verified===false,"candidate_scope");
 const {status:stageStatus,private_candidate_bytes,private_candidate_slices,private_candidate_textures,original_skybox_render_equivalence_verified,...stageRest}=s;
 const {status:payloadStatus,...payloadRest}=o;
 need(stageStatus==="PREPARED_PRIVATE_SKYBOX_GLOBAL_TEXTURES"&&eq(stageRest,payloadRest)&&original_skybox_render_equivalence_verified===false,"staging_exact_aggregate_replay");
 need(sp.descriptors_admitted===5&&sp.assets_completed===5&&sp.providers_planned===1&&sp.providers_authenticated===1&&sp.provider_bytes_planned===1779131136&&sp.provider_bytes_authenticated===sp.provider_bytes_planned&&sp.all_candidate_ranges_authenticated===true,"provider_authentication");
 const rows=sp.rows,keys=rows.map(x=>[x.kind,x.format,x.width,x.height,x.mips,x.faces]);
 need(eq(keys,[["Cubemap",10,256,256,1,6],["Cubemap",12,512,512,1,6],["Texture2D",10,1024,1024,1,1],["Texture2D",12,512,512,10,1],["Texture2D",25,256,256,1,1]]),"five_descriptors");
 for(const x of rows){
   let bytes=0;for(let i=0;i<x.mips;i++)bytes+=Math.ceil(Math.max(1,Math.floor(x.width/2**i))/4)*Math.ceil(Math.max(1,Math.floor(x.height/2**i))/4)*(x.format===10?8:16);
   const slices=x.faces*x.mips;
   need(x.bytes===bytes*x.faces&&x.decoded_candidate_slices===slices&&x.nonblack_slices===slices&&Number.isInteger(x.nonconstant_slices)&&x.nonconstant_slices>=0&&x.nonconstant_slices<=slices&&Number.isInteger(x.nonopaque_slices)&&x.nonopaque_slices>=0&&x.nonopaque_slices<=slices,"block_mip_face_extent");
   need(x.bc7_reserved_mode_blocks===0&&x.source_sampler_admitted===true&&x.color_space_raw===0&&x.source_face_order_verified===false&&x.source_sampling_verified===false&&x.complete_image_size_relation===(x.faces===6?"one_face":"total"),"candidate_not_source_sampling");
 }
 const bytes=sum(rows.map(x=>x.bytes)),slices=sum(rows.map(x=>x.decoded_candidate_slices)),varying=sum(rows.map(x=>x.nonconstant_slices));
 need(bytes===2708848&&bytes===sp.candidate_bytes_planned&&bytes===sp.candidate_bytes_authenticated&&bytes===private_candidate_bytes&&slices===24&&slices===sp.decoded_candidate_slices&&slices===private_candidate_slices&&private_candidate_textures===5&&varying===23,"payload_totals");
 const no=["XAPK","full_script_layout_verified","game_runtime","original_payload_exported","original_skybox_render_equivalence_verified","original_texture_ownership_verified","physical_phone","white_mesh_repair_verified","original_face_order_verified","source_binding_nonblack_causal_contrast_verified"];
 need(no.every(k=>t[k]===false),"runtime_scope");
 need(t.status==="OBSERVED_SKYBOX_GLOBAL_TEXTURE_ANDROID_CANDIDATE"&&t.phase==="complete"&&["actual_guest_renderer","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clean_exit","clear_control_exact","custom_cube_positive_control_exact","global_readback_exact_all_arms","global_restore_exact","source_off_rollback_exact","source_on_repeat_exact"].every(k=>t[k]===true)&&t.candidate_native_uploads_exact===5&&t.candidate_native_slices_exact===24,"runtime_gate");
 const labels=["clear","custom","authored_a","authored_b","source_off","source_on","source_off_rollback","source_on_repeat",...Array.from({length:5},(_,i)=>"source_without_"+i),"authored_a_rollback"];
 need(eq(Object.keys(t.sky_rows).sort(),labels.sort()),"arms");
 const f=(label,k)=>sum(t.sky_rows[label].map(x=>x[k]));
 for(const label of labels){
   const rr=t.sky_rows[label];need(rr.length===6,"directions");
   for(const v of rr)need(["dual_clear_equal","exact_black","exact_white","finite_nonblack","finite_rgb"].every(k=>Number.isInteger(v[k])&&v[k]>=0&&v[k]<=256)&&v.finite_nonblack+v.exact_black===v.finite_rgb&&v.exact_white<=v.finite_nonblack&&v.repeat_exact===true,"pixel_partitions");
   const isSource=label.startsWith("source_"),limited=["source_off","source_off_rollback","source_without_0"].includes(label);
   need(f(label,"finite_rgb")===(limited?1528:1536)&&f(label,"finite_nonblack")===(isSource?0:1536)&&f(label,"dual_clear_equal")===((label==="clear"||label==="custom")?0:limited?1528:1536),"exact_direction_totals");
   if(limited)need(eq(rr.map(x=>x.finite_rgb),[256,256,252,252,256,256]),"eight_nonfinite_locations_by_view");
 }
 need(eq(t.sky_rows.source_off,t.sky_rows.source_off_rollback)&&eq(t.sky_rows.source_on,t.sky_rows.source_on_repeat)&&eq(t.sky_rows.authored_a,t.sky_rows.authored_a_rollback),"aggregate_repeat");
 const contrast=(x,n)=>need(eq(x,{finite_both_pixels:n,finite_changed_pixels:0,new_finite_nonblack_pixels:0}),"contrast_no_color");
 contrast(t.source_binding_contrast,1528);need(eq(Object.keys(t.leave_one_out_contrast).sort(),["0","1","2","3","4"]),"leave_one_out_count");
 for(let i=0;i<5;i++)contrast(t.leave_one_out_contrast[i],i===0?1528:1536);
 need(t.source_on_dual_clear_finite_pixels===1536&&t.source_on_finite_nonblack_pixels===0,"still_black");
 return {classification:"ISOLATED_NATIVE_UPLOAD_EXACT_BLACK_SKY_PERSISTS",candidate_bytes:bytes,decoded_slices:slices,nonconstant_slices:varying,native_uploads:5,finite_both_pixels:1528,finite_changed_pixels:0,new_finite_nonblack_pixels:0,off_nonfinite_pixels:8,on_nonfinite_pixels:0,without_slot0_nonfinite_pixels:8,on_black_pixels:1536,original_face_order_verified:false,game_repair_verified:false};
}
function controls(p,r,prior){
 let n=0;need(audit(p,r,prior).on_black_pixels===1536,"positive");n++;
 const bad=mut=>{const a=JSON.parse(JSON.stringify(p)),b=JSON.parse(JSON.stringify(r)),c=JSON.parse(JSON.stringify(prior));mut(a,b,c);let failed=false;try{audit(a,b,c)}catch{failed=true}need(failed,"negative");n++};
 bad(a=>a.observation.stream_payload.rows[3].bytes--);
 bad(a=>a.observation.stream_payload.provider_bytes_authenticated--);
 bad(a=>a.observation.stream_payload.rows[0].faces=1);
 bad(a=>a.observation.stream_payload.rows[3].mips=9);
 bad(a=>a.observation.stream_payload.rows[4].bc7_reserved_mode_blocks=1);
 bad(a=>a.observation.stream_payload.rows[0].source_face_order_verified=true);
 bad(a=>a.observation.full_script_layout_verified=true);
 bad((a,b)=>b.private_staging_observation.private_candidate_slices--);
 bad((a,b)=>b.observation.candidate_native_uploads_exact=4);
 bad((a,b)=>b.observation.global_restore_exact=false);
 bad((a,b)=>b.observation.clean_exit=false);
 bad((a,b)=>b.observation.source_off_rollback_exact=false);
 bad((a,b)=>b.observation.sky_rows.source_on[0].finite_nonblack=1);
 bad((a,b)=>b.observation.sky_rows.source_off[2].finite_rgb=256);
 bad((a,b)=>b.observation.source_binding_contrast.finite_both_pixels=1536);
 bad((a,b)=>b.observation.leave_one_out_contrast["0"].new_finite_nonblack_pixels=1);
 bad((a,b)=>b.observation.source_binding_nonblack_causal_contrast_verified=true);
 bad((a,b)=>b.observation.original_skybox_render_equivalence_verified=true);
 bad((a,b)=>b.cleanup.private_payload_published=true);
 bad((a,b,c)=>c.observation.scan.owner_count--);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==3)throw Error("usage: [--controls] payload.json runtime.json prior-prefix.json");
const [p,r,prior]=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(p,r,prior)}:audit(p,r,prior)));
