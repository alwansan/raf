// Independent aggregate-only audit for the pinned toolchain original texture matrix.
// Does not authenticate run/job/head or artifact metadata; verify those separately.
// Usage: node qa/evidence/audit_gt_pinned_toolchain_matrix.mjs --self-test
//        node qa/evidence/audit_gt_pinned_toolchain_matrix.mjs CURRENT_JOB_LOG PRIOR_48047102722_JOB_LOG
import { readFileSync } from "node:fs";
function audit(log,priorLog){
 const sort=v=>Array.isArray(v)?v.map(sort):v&&typeof v==="object"?Object.fromEntries(Object.keys(v).sort().map(k=>[k,sort(v[k])])):v;
 const eq=(a,b)=>JSON.stringify(sort(a))===JSON.stringify(sort(b));
 const withoutArm=({arm,...x})=>x;
 const lines=s=>s.split(/\r?\n/).map(l=>l.replace(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z /,""));
 const current=lines(log), prior=lines(priorLog);
 const one=(ls,key)=>{const a=ls.filter(l=>l.startsWith(key+" "));if(a.length!==1)return null;try{return JSON.parse(a[0].slice(key.length+1))}catch{return null}};
 const marker=k=>current.filter(l=>l===k).length===1;
 const PART="GT_GRADIENT_TEXTURE_POINTER_MATRIX_PARTIAL",FINAL="GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_CENSUS",INPUT="GT_GRADIENT_TEXTURE_MATRIX_INPUT_ADMISSION";
 const p=one(current,PART),h=one(prior,PART),q=one(current,FINAL),d=one(current,INPUT),a=p?.observed,t=a?.targets,r=a?.rows;
 const yes=(o,ks)=>ks.every(k=>o?.[k]===true),no=(o,ks)=>ks.every(k=>o?.[k]===false);
 const tests={};
 tests.controls=marker("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_CONTROLS_PASS=8");
 tests.stage_and_lock=marker("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_STAGED")&&marker("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_EXACT");
 tests.complete=!!p&&p.unity_outcome==="success"&&yes(p,["matrix_present","progress_present"])&&eq(p.progress,{phase:0,arm:2,kind:2,deletedGuidHistory:true})&&yes(a,["complete","nativeFilesRestored","originalPPtrUnchanged","originalPngPinsExact","sourcePinsExact"]);
 tests.prior_exact=!!h?.observed&&eq(a,h.observed);
 tests.targets=Array.isArray(t)&&t.length===3&&t.every((x,i)=>x.arm===i&&x.native===(i!==1)&&x.width===4096&&x.height===2048&&x.mips===1&&x.format===(i===1?25:10)&&x.serializerType===(i===1?3:2)&&yes(x,["loaded","guidExact","localIdExact","mainAsset","samplerExact","colorSpaceExact"])&&["rawReadable","rawExact","descriptorExact"].every(k=>x[k]===(i!==1)))&&eq(withoutArm(t[0]),withoutArm(t[2]));
 tests.rows=Array.isArray(r)&&r.length===9&&r.every((x,i)=>{const arm=Math.floor(i/3),kind=i%3,native=arm!==1,type=[native?2:3,3,2][kind],res=type===(native?2:3);return x.arm===arm&&x.kind===kind&&x.serializedType===type&&yes(x,["witnessLoaded","tupleUnchanged","deleted"])&&["referencePresent","guidExact","localIdExact","objectExact"].every(k=>x[k]===res)&&["rawReadable","rawExact"].every(k=>x[k]===(native&&res))})&&r.slice(0,3).every((x,i)=>eq(withoutArm(x),withoutArm(r[i+6])));
 const counts=d?.counts,rows=d?.rows;
 tests.input=!!d&&Array.isArray(rows)&&rows.length===5&&rows.every((x,i)=>x.slot===i&&(i<3?x.state==="code_exact":i===3?x.state==="config_exact":["config_exact","config_normalized"].includes(x.state)))&&eq(counts,{code_exact:3,code_drift:0,config_exact:rows[4].state==="config_exact"?2:1,config_normalized:rows[4].state==="config_normalized"?1:0,config_unproved:0})&&yes(d,["all_immutable_code_exact","config_semantics_exact"])&&d.all_original_staging_bytes_exact===(counts?.config_exact===2);
 tests.final_link=!!q&&q.scope==="original_referenced_texture_native_png_native_authored_pptr_type_matrix"&&eq(q.targets,t)&&eq(q.rows,r)&&eq(q.configuration_admission,d);
 tests.final_matrix=!!q&&yes(q,["original_gradient_input_unchanged","private_png_inputs_unchanged","exact_prior_matrix_replay","immutable_code_exact","native_replay_exact","original_type3_png_resolved","native_type2_resolved","native_importer_type_mismatch_observed"])&&no(q,["original_type3_native_resolved","png_type2_resolved"]);
 tests.final_toolchain=!!q&&yes(q,["pinned_manifest_exact","package_lock_bytes_exact","package_lock_graph_exact","pre_editor_manifest_change_only"])&&q.package_count===3&&q.source_free_toolchain_prior_run===48055627704;
 tests.saved_native=!!q&&yes(q,["independent_native_saved_payload_exact","independent_native_saved_sampler_exact","independent_native_meta_exact","independent_native_saved_complete"])&&q.native_saved_check_phase===0;
 tests.nonclaims=!!q&&no(q,["original_pointer_remapped","original_gradient_asset_loaded","callback_safety_verified","actual_android_rendering_verified","production","device","XAPK"]);
 tests.aggregate=marker("GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_INDEPENDENT_AGGREGATE_PASS");
 tests.cleanup=marker("GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_PRIVATE_CLEANUP_PASS");
 tests.order=(()=>{const keys=["GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_STAGED",PART,"GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_EXACT",INPUT,FINAL,"GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_INDEPENDENT_AGGREGATE_PASS","GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_PRIVATE_CLEANUP_PASS"];const ix=keys.map(k=>current.findIndex(l=>l===k||l.startsWith(k+" ")));return ix[0]>=0&&ix.every((x,i)=>i===0||x>ix[i-1])})();
 return {scope:"isolated_original_referenced_editor_matrix_log_only",pass:Object.values(tests).every(Boolean),tests,external_run_job_head_artifact_authentication_required:true,original_asset_load_or_game_repair_proved:false};
}
function selfTest(){
 const PART="GT_GRADIENT_TEXTURE_POINTER_MATRIX_PARTIAL",INPUT="GT_GRADIENT_TEXTURE_MATRIX_INPUT_ADMISSION",FINAL="GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_CENSUS";
 const t=[],r=[];for(let arm=0;arm<3;arm++){let n=arm!==1;let type=n?2:3;t.push({arm,native:n,width:4096,height:2048,mips:1,format:n?10:25,serializerType:type,loaded:true,guidExact:true,localIdExact:true,mainAsset:true,samplerExact:true,colorSpaceExact:true,rawReadable:n,rawExact:n,descriptorExact:n});for(let kind=0;kind<3;kind++){let st=[type,3,2][kind],res=st===type;r.push({arm,kind,serializedType:st,witnessLoaded:true,tupleUnchanged:true,deleted:true,referencePresent:res,guidExact:res,localIdExact:res,objectExact:res,rawReadable:n&&res,rawExact:n&&res})}}
 const p={unity_outcome:"success",matrix_present:true,progress_present:true,progress:{phase:0,arm:2,kind:2,deletedGuidHistory:true},observed:{complete:true,nativeFilesRestored:true,originalPPtrUnchanged:true,originalPngPinsExact:true,sourcePinsExact:true,targets:t,rows:r}};
 const d={counts:{code_exact:3,code_drift:0,config_exact:1,config_normalized:1,config_unproved:0},rows:["code_exact","code_exact","code_exact","config_exact","config_normalized"].map((state,slot)=>({slot,state})),all_immutable_code_exact:true,config_semantics_exact:true,all_original_staging_bytes_exact:false};
 const q={scope:"original_referenced_texture_native_png_native_authored_pptr_type_matrix",targets:t,rows:r,configuration_admission:d,package_count:3,source_free_toolchain_prior_run:48055627704,native_saved_check_phase:0};
 for(const k of ["original_gradient_input_unchanged","private_png_inputs_unchanged","exact_prior_matrix_replay","immutable_code_exact","native_replay_exact","original_type3_png_resolved","native_type2_resolved","native_importer_type_mismatch_observed","pinned_manifest_exact","package_lock_bytes_exact","package_lock_graph_exact","pre_editor_manifest_change_only","independent_native_saved_payload_exact","independent_native_saved_sampler_exact","independent_native_meta_exact","independent_native_saved_complete"])q[k]=true;
 for(const k of ["original_type3_native_resolved","png_type2_resolved","original_pointer_remapped","original_gradient_asset_loaded","callback_safety_verified","actual_android_rendering_verified","production","device","XAPK"])q[k]=false;
 const prior=PART+" "+JSON.stringify(p);
 const log=["GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_CONTROLS_PASS=8","GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_STAGED",prior,"GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_EXACT",INPUT+" "+JSON.stringify(d),FINAL+" "+JSON.stringify(q),"GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_INDEPENDENT_AGGREGATE_PASS","GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_PRIVATE_CLEANUP_PASS"];
 const check=(name,fn)=>[name,fn()];
 const checks=[check("positive",()=>audit(log.join("\n"),prior).pass)];
 for(let i=0;i<log.length;i++)checks.push(check("missing_"+i,()=>!audit(log.filter((_,j)=>j!==i).join("\n"),prior).pass));
 for(const k of ["independent_native_saved_payload_exact","independent_native_saved_sampler_exact","independent_native_meta_exact","package_lock_bytes_exact","original_gradient_asset_loaded","original_pointer_remapped","actual_android_rendering_verified"]){const l=log.slice();l[5]=FINAL+" "+JSON.stringify({...q,[k]:!q[k]});checks.push(check(k,()=>!audit(l.join("\n"),prior).pass))}
 checks.push(check("duplicate_final",()=>!audit(log.concat(log[5]).join("\n"),prior).pass),check("historical_observation_changed",()=>!audit(log.join("\n"),PART+" "+JSON.stringify({...p,observed:{...p.observed,complete:false}})).pass),check("command_echo_not_marker",()=>!audit(log.map((s,i)=>i===6?"\x1b[36;1m"+s+"\x1b[0m":s).join("\n"),prior).pass),check("reordered_markers",()=>!audit(log.slice(0,2).concat(log[3],log[2],log.slice(4)).join("\n"),prior).pass));
 return {passed:checks.filter(x=>x[1]).length,total:checks.length,failed:checks.filter(x=>!x[1]).map(x=>x[0])};
}
const args=process.argv.slice(2);
if(args.length===1&&args[0]==="--self-test"){const r=selfTest();console.log(JSON.stringify(r));process.exitCode=r.passed===r.total?0:2;}
else if(args.length===2){const r=audit(readFileSync(args[0],"utf8"),readFileSync(args[1],"utf8"));console.log(JSON.stringify(r));process.exitCode=r.pass?0:2;}
else {console.error("Expected --self-test or current and historical job log paths");process.exitCode=2;}
