// Independent public-safe authored CPU Vulkan canary log audit. Not an official metadata or private-byte verifier.
// Usage: node qa/evidence/audit_wm_specialization_cpu_canary.mjs JOB_LOG RUN-ATTEMPT
// Self-test: node qa/evidence/audit_wm_specialization_cpu_canary.mjs --self-test
import {readFileSync} from 'node:fs';
function need(ok,msg){if(!ok)throw Error(msg)}

function emitted(log){return log.split(/\r?\n/).filter(x=>/^\d{4}-\d\d-\d\dT\S+Z WM01_SPECIALIZATION_/.test(x)).map(x=>x.slice(x.indexOf(" ")+1).trim())}

function verify(log,run){
 const lines=emitted(log),prefix="WM01_SPECIALIZATION_",receipt=prefix+"VULKAN_CANARY_RECEIPT ";
 const uniq=(predicate,name)=>{const hits=lines.map((s,i)=>[s,i]).filter(([s])=>predicate(s));need(hits.length===1,name+" expected unique");return hits[0]};
 const exact=s=>uniq(x=>x===prefix+s,s)[1];
 const rows=lines.map((s,i)=>[s,i]).filter(([s])=>s.startsWith(receipt)).map(([s,i])=>[JSON.parse(s.slice(receipt.length)),i]);
 need(rows.length===2,"control and observed receipt required");
 const [c,ci]=rows[0],[q,qi]=rows[1];
 need(c.status==="AUTHORED_SPECIALIZATION_VULKAN_CANARY_CONTROLS"&&c.controls===2&&c.errors===0&&c.failures===0&&c.actual_guest===false,"authored controls");
 need(q.status==="OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY"&&q.phase==="complete"&&q.run_id===run,"observed identity");
 for(const [k,v] of Object.entries({paired_frames:12,physical_frames:24,exact_expected_rgba_pixels:3072,marker_windows:12,draw_records:6,isolated_arms:3}))need(q[k]===v,"count "+k);
 for(const k of ["real_vulkan","cpu_vulkan","authored_only","rollback_pixels_exact","distinct_specialized_colors","raw_module_pair_exact_all_arms","specialized_pair_a_rollback_exact","specialized_pair_b_distinct","mapped_values_and_offsets_exact","unmapped_padding_not_exported","old_schema_gate_not_reused_as_identity"])need(q[k]===true,"required "+k);
 for(const k of ["actual_original_specialization_observed","actual_guest","original_module_identity_verified","original_payload_exported","production_modified","game_runtime","XAPK"])need(q[k]===false,"scope "+k);
 const pkgs=lines.map((s,i)=>[s,i]).filter(([s])=>s.startsWith(prefix+"PACKAGE="));
 const names=["libvulkan-dev","mesa-vulkan-drivers","glslang-tools","spirv-tools"];
 need(pkgs.length===4&&names.every(n=>pkgs.filter(([s])=>s.startsWith(prefix+"PACKAGE="+n+" version=")&&/ version=\S+$/.test(s)).length===1),"required package census");
 const p=exact("PACKAGE_SETUP=PASS");need(pkgs.every(([,i])=>i>ci&&i<p),"package marker order");
 const [missing,mi]=uniq(s=>/^WM01_SPECIALIZATION_PACKAGES_MISSING=[0-4]$/.test(s),"missing count");need(mi>ci&&mi<Math.min(...pkgs.map(([,i])=>i)),"missing census order");
 const [icd,ii]=uniq(s=>/^WM01_SPECIALIZATION_ICD_SELECTED=lvp_icd(?:\.[A-Za-z0-9_-]+)?\.json$/.test(s),"lavapipe manifest");
 const order=[ci,mi,p,exact("BUILD_PHASE=stage_observer"),exact("STAGE=PASS schema=2 dispatch_unchanged=true"),exact("BUILD_PHASE=compile_observer"),exact("BUILD_PHASE=compile_canary"),exact("BUILD_PHASE=compile_shaders"),exact("REAL_VULKAN_BUILD=PASS"),exact("PHASE=icd_discovery"),exact("ICD_CANDIDATES=1"),ii,exact("PHASE=icd_selected"),exact("PHASE=off_launch"),exact("VULKAN_CANARY=PASS arm=off frames=12 cpu_vulkan=true clean_exit=true"),exact("PHASE=on_launch"),exact("VULKAN_CANARY=PASS arm=on frames=12 cpu_vulkan=true clean_exit=true"),exact("PHASE=paired_compare"),exact("PHASE=paired_compare_pass"),qi];
 need(order.every((x,i)=>i===0||x>order[i-1]),"phase order");
 return {status:"PASS",scope:"AUTHORED_CPU_VULKAN_ONLY",run,paired_frames:q.paired_frames,physical_frames:q.physical_frames,draw_records:q.draw_records,icd:icd.split("=")[1],packages:4};
}

function selfTest(){
 const r="48082277370-1",p="WM01_SPECIALIZATION_";
 const controls={status:"AUTHORED_SPECIALIZATION_VULKAN_CANARY_CONTROLS",controls:2,errors:0,failures:0,actual_guest:false};
 const q={status:"OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY",phase:"complete",run_id:r,paired_frames:12,physical_frames:24,exact_expected_rgba_pixels:3072,marker_windows:12,draw_records:6,isolated_arms:3};
 for(const k of ["real_vulkan","cpu_vulkan","authored_only","rollback_pixels_exact","distinct_specialized_colors","raw_module_pair_exact_all_arms","specialized_pair_a_rollback_exact","specialized_pair_b_distinct","mapped_values_and_offsets_exact","unmapped_padding_not_exported","old_schema_gate_not_reused_as_identity"])q[k]=true;
 for(const k of ["actual_original_specialization_observed","actual_guest","original_module_identity_verified","original_payload_exported","production_modified","game_runtime","XAPK"])q[k]=false;
 const phases=["VULKAN_CANARY_RECEIPT "+JSON.stringify(controls),"PACKAGES_MISSING=1",...["libvulkan-dev","mesa-vulkan-drivers","glslang-tools","spirv-tools"].map(n=>"PACKAGE="+n+" version=1.0"),"PACKAGE_SETUP=PASS","BUILD_PHASE=stage_observer","STAGE=PASS schema=2 dispatch_unchanged=true","BUILD_PHASE=compile_observer","BUILD_PHASE=compile_canary","BUILD_PHASE=compile_shaders","REAL_VULKAN_BUILD=PASS","PHASE=icd_discovery","ICD_CANDIDATES=1","ICD_SELECTED=lvp_icd.json","PHASE=icd_selected","PHASE=off_launch","VULKAN_CANARY=PASS arm=off frames=12 cpu_vulkan=true clean_exit=true","PHASE=on_launch","VULKAN_CANARY=PASS arm=on frames=12 cpu_vulkan=true clean_exit=true","PHASE=paired_compare","PHASE=paired_compare_pass"];
 const make=(a=phases,b=q)=>[...a,"VULKAN_CANARY_RECEIPT "+JSON.stringify(b)].map(x=>"2026-12-08T14:00:00.0000000Z "+p+x).join("\n");
 let count=0;function t(f,expect){let pass=false;try{f();pass=true}catch{}need(pass===expect,"synthetic "+(count+1));count++}
 t(()=>verify(make(),r),true);
 t(()=>verify(make(phases.map(s=>s==="ICD_SELECTED=lvp_icd.json"?"ICD_SELECTED=lvp_icd.x86_64.json":s)),r),true);
 for(const [k,v] of [["actual_guest",true],["actual_original_specialization_observed",true],["game_runtime",true],["specialized_pair_b_distinct",false],["mapped_values_and_offsets_exact",false],["paired_frames",24],["draw_records",5],["run_id","wrong"],["XAPK",true]])t(()=>verify(make(phases,{...q,[k]:v}),r),false);
 for(const prefix of ["PACKAGE_SETUP","PACKAGE=libvulkan-dev","PHASE=off_launch","PHASE=paired_compare_pass","VULKAN_CANARY=PASS arm=on","ICD_CANDIDATES"])t(()=>verify(make(phases.filter(s=>!s.startsWith(prefix))),r),false);
 t(()=>verify(make(phases.map(s=>s==="ICD_CANDIDATES=1"?"ICD_CANDIDATES=2":s)),r),false);
 t(()=>verify(make(phases.map(s=>s==="ICD_SELECTED=lvp_icd.json"?"ICD_SELECTED=intel_icd.json":s)),r),false);
 t(()=>{const a=[...phases],i=a.indexOf("PHASE=off_launch"),j=a.indexOf("PHASE=on_launch");[a[i],a[j]]=[a[j],a[i]];verify(make(a),r)},false);
 t(()=>verify(make([...phases,"PHASE=paired_compare_pass"]),r),false);
 t(()=>verify(make().replace(/\n[^\n]+$/,""),r),false);
 return {passed:count,total:count};
}
try { const [mode,run]=process.argv.slice(2); need(mode,'mode'); console.log(JSON.stringify(mode==='--self-test'?selfTest():verify(readFileSync(mode,'utf8'),run))); } catch(e) { console.error('REJECT: '+e.message); process.exitCode=1; }
