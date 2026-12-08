// Independent public-safe authored CPU Vulkan canary log audit. Not an official metadata or private-byte verifier.
// Usage: node qa/evidence/audit_wm_specialization_cpu_canary.mjs JOB_LOG RUN-ATTEMPT
// Private sysroot: node qa/evidence/audit_wm_specialization_cpu_canary.mjs --private-sysroot JOB_LOG RUN-ATTEMPT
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
// Private pinned sysroot workflow (no system dpkg install); keep distinct from legacy package admission.
function verifyPrivate(log,run){
 const lines=log.split(/\r?\n/).filter(x=>/^\d{4}-\d\d-\d\dT\S+Z WM01_(?:SPECIALIZATION_|PRIVATE_)/.test(x)).map(x=>x.slice(x.indexOf(" ")+1).trim());
 const one=(f,n)=>{const hits=lines.map((s,i)=>[s,i]).filter(([s])=>f(s));need(hits.length===1,n+" expected unique");return hits[0]};
 const exact=s=>one(x=>x===s,s)[1],jsonRows=p=>lines.map((s,i)=>[s,i]).filter(([s])=>s.startsWith(p)).map(([s,i])=>[JSON.parse(s.slice(p.length)),i]);
 const p="WM01_SPECIALIZATION_",v="WM01_PRIVATE_",rr=jsonRows(p+"VULKAN_CANARY_RECEIPT ");
 need(rr.length===2,"control and observed receipt required");
 const [c,ci]=rr[0],[q,qi]=rr[1];
 need(c.status==="AUTHORED_SPECIALIZATION_VULKAN_CANARY_CONTROLS"&&c.controls===2&&c.errors===0&&c.failures===0&&c.actual_guest===false,"authored controls");
 need(q.status==="OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY"&&q.phase==="complete"&&q.run_id===run,"observed identity");
 for(const [k,w] of Object.entries({paired_frames:12,physical_frames:24,exact_expected_rgba_pixels:3072,marker_windows:12,draw_records:6,isolated_arms:3}))need(q[k]===w,"count "+k);
 for(const k of ["real_vulkan","cpu_vulkan","authored_only","rollback_pixels_exact","distinct_specialized_colors","raw_module_pair_exact_all_arms","specialized_pair_a_rollback_exact","specialized_pair_b_distinct","mapped_values_and_offsets_exact","unmapped_padding_not_exported","old_schema_gate_not_reused_as_identity"])need(q[k]===true,"required "+k);
 for(const k of ["actual_original_specialization_observed","actual_guest","original_module_identity_verified","original_payload_exported","production_modified","game_runtime","XAPK"])need(q[k]===false,"scope "+k);
 const prep=jsonRows(v+"VULKAN_PACKAGE_SETUP ");need(prep.length===1,"private package receipt");const [s,si]=prep[0];
 need(s.status==="PREPARED_AUTHORED_VULKAN_PRIVATE_PACKAGE_SYSROOT"&&/^lvp_icd(?:\.[A-Za-z0-9_-]+)?\.json$/.test(s.icd_manifest),"private package scope/ICD");
 for(const k of ["unique_lavapipe_manifest","absolute_icd_library_private","shared_dependencies_resolved"])need(s[k]===true,"package "+k);
 for(const k of ["global_install","original_payload_exported","actual_guest","real_vulkan_render_verified"])need(s[k]===false,"package "+k);
 const pins=[["libvulkan-dev","1.3.275.0-1build1"],["libvulkan1","1.3.275.0-1build1"],["mesa-vulkan-drivers","25.2.8-0ubuntu0.24.04.5"],["glslang-tools","15.1.0-2~ubuntu0.24.04.2"],["spirv-tools","2025.1~rc1-1~ubuntu0.24.04.2"]];
 need(Array.isArray(s.packages)&&s.packages.length===pins.length,"five pinned packages");
 let last=exact(v+"VULKAN_SIGNED_INDEX=PASS");need(ci<exact(v+"VULKAN_PHASE=signed_index_refresh")&&exact(v+"VULKAN_PHASE=signed_index_refresh")<last,"signed index order");
 for(let i=0;i<pins.length;i++){
   const [name,version]=pins[i],a=s.packages[i];
   need(a.name===name&&a.version===version&&Number.isSafeInteger(a.bytes)&&a.bytes>0&&a.bytes<=100*1024*1024&&a.sha256_verified===true&&a.package_identity_verified===true,"package pin "+name);
   const mi=exact(v+"PACKAGE_METADATA=PASS name="+name+" version="+version+" bytes="+a.bytes),ei=exact(v+"PACKAGE_EXTRACT=PASS name="+name);
   need(last<mi&&mi<ei&&ei<si,"package order "+name);
   const starts=lines.map((x,j)=>[x,j]).filter(([x])=>x.startsWith(v+"PACKAGE_DOWNLOAD name="+name+" mirror="));
   const ends=lines.map((x,j)=>[x,j]).filter(([x])=>x.startsWith(v+"PACKAGE_DOWNLOAD_RESULT name="+name+" mirror="));
   need(starts.length===ends.length&&starts.length>=1&&starts.length<=3,"mirror attempts "+name);
   let end=mi;
   for(let k=0;k<starts.length;k++){
     const m=k+1,[start,st]=starts[k],[finish,fi]=ends[k];
     need(start===v+"PACKAGE_DOWNLOAD name="+name+" mirror="+m&&end<st&&st<fi&&fi<ei,"mirror order "+name);
     const match=finish.match(/^WM01_PRIVATE_PACKAGE_DOWNLOAD_RESULT name=\S+ mirror=([1-3]) exit=(\d+) integrity=(true|false)$/);
     need(match&&Number(match[1])===m,"mirror result "+name);
     need(k===starts.length-1?(match[2]==="0"&&match[3]==="true"):match[3]==="false","mirror integrity "+name);
     end=fi;
   }
   last=ei;
 }
 const order=[last,si,exact(p+"BUILD_PHASE=stage_observer"),exact(p+"STAGE=PASS schema=2 dispatch_unchanged=true"),exact(p+"BUILD_PHASE=compile_observer"),exact(p+"BUILD_PHASE=compile_canary"),exact(p+"BUILD_PHASE=compile_shaders"),exact(p+"REAL_VULKAN_BUILD=PASS"),exact(p+"PHASE=private_icd_selected"),exact(p+"PHASE=off_launch"),exact(p+"VULKAN_CANARY=PASS arm=off frames=12 cpu_vulkan=true clean_exit=true"),exact(p+"PHASE=on_launch"),exact(p+"VULKAN_CANARY=PASS arm=on frames=12 cpu_vulkan=true clean_exit=true"),exact(p+"PHASE=paired_compare"),exact(p+"PHASE=paired_compare_pass"),qi];
 need(order.every((n,i)=>i===0||n>order[i-1]),"phase order");
 return {status:"PASS",scope:"AUTHORED_CPU_VULKAN_ONLY",setup:"PRIVATE_PINNED_SYSROOT",run,paired_frames:q.paired_frames,physical_frames:q.physical_frames,draw_records:q.draw_records,icd:s.icd_manifest,packages:5};
}

function privateSelfTest(){
 const run="48084440372-1",p="WM01_SPECIALIZATION_",v="WM01_PRIVATE_";
 const c={status:"AUTHORED_SPECIALIZATION_VULKAN_CANARY_CONTROLS",controls:2,errors:0,failures:0,actual_guest:false},q={status:"OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY",phase:"complete",run_id:run,paired_frames:12,physical_frames:24,exact_expected_rgba_pixels:3072,marker_windows:12,draw_records:6,isolated_arms:3};
 for(const k of ["real_vulkan","cpu_vulkan","authored_only","rollback_pixels_exact","distinct_specialized_colors","raw_module_pair_exact_all_arms","specialized_pair_a_rollback_exact","specialized_pair_b_distinct","mapped_values_and_offsets_exact","unmapped_padding_not_exported","old_schema_gate_not_reused_as_identity"])q[k]=true;
 for(const k of ["actual_original_specialization_observed","actual_guest","original_module_identity_verified","original_payload_exported","production_modified","game_runtime","XAPK"])q[k]=false;
 const packages=[["libvulkan-dev","1.3.275.0-1build1"],["libvulkan1","1.3.275.0-1build1"],["mesa-vulkan-drivers","25.2.8-0ubuntu0.24.04.5"],["glslang-tools","15.1.0-2~ubuntu0.24.04.2"],["spirv-tools","2025.1~rc1-1~ubuntu0.24.04.2"]].map(([name,version])=>({name,version,bytes:256,sha256_verified:true,package_identity_verified:true}));
 const setup={status:"PREPARED_AUTHORED_VULKAN_PRIVATE_PACKAGE_SYSROOT",packages,icd_manifest:"lvp_icd.json",unique_lavapipe_manifest:true,absolute_icd_library_private:true,shared_dependencies_resolved:true,global_install:false,original_payload_exported:false,actual_guest:false,real_vulkan_render_verified:false};
 const head=[p+"VULKAN_CANARY_RECEIPT "+JSON.stringify(c),v+"VULKAN_PHASE=signed_index_refresh",v+"VULKAN_SIGNED_INDEX=PASS",...packages.flatMap(a=>[v+"PACKAGE_METADATA=PASS name="+a.name+" version="+a.version+" bytes="+a.bytes,v+"PACKAGE_DOWNLOAD name="+a.name+" mirror=1",v+"PACKAGE_DOWNLOAD_RESULT name="+a.name+" mirror=1 exit=0 integrity=true",v+"PACKAGE_EXTRACT=PASS name="+a.name])];
 const tail=["BUILD_PHASE=stage_observer","STAGE=PASS schema=2 dispatch_unchanged=true","BUILD_PHASE=compile_observer","BUILD_PHASE=compile_canary","BUILD_PHASE=compile_shaders","REAL_VULKAN_BUILD=PASS","PHASE=private_icd_selected","PHASE=off_launch","VULKAN_CANARY=PASS arm=off frames=12 cpu_vulkan=true clean_exit=true","PHASE=on_launch","VULKAN_CANARY=PASS arm=on frames=12 cpu_vulkan=true clean_exit=true","PHASE=paired_compare","PHASE=paired_compare_pass"].map(x=>p+x);
 const make=(h=head,s=setup,t=tail,o=q)=>[...h,v+"VULKAN_PACKAGE_SETUP "+JSON.stringify(s),...t,p+"VULKAN_CANARY_RECEIPT "+JSON.stringify(o)].map(x=>"2026-12-08T14:00:00.0000000Z "+x).join("\n");
 let count=0;function t(f,expected){let pass=false;try{f();pass=true}catch{}need(pass===expected,"private synthetic "+(count+1));count++}
 t(()=>verifyPrivate(make(),run),true);
 t(()=>verifyPrivate(make(head,{...setup,icd_manifest:"lvp_icd.x86_64.json"}),run),true);
 const name=packages[0].name,fail=v+"PACKAGE_DOWNLOAD_RESULT name="+name+" mirror=1 exit=28 integrity=false",start2=v+"PACKAGE_DOWNLOAD name="+name+" mirror=2",good2=v+"PACKAGE_DOWNLOAD_RESULT name="+name+" mirror=2 exit=0 integrity=true";
 t(()=>verifyPrivate(make(head.flatMap(x=>x===v+"PACKAGE_DOWNLOAD_RESULT name="+name+" mirror=1 exit=0 integrity=true"?[fail,start2,good2]:[x])),run),true);
 for(const [k,w] of [["global_install",true],["actual_guest",true],["real_vulkan_render_verified",true],["shared_dependencies_resolved",false],["unique_lavapipe_manifest",false],["icd_manifest","intel_icd.json"]])t(()=>verifyPrivate(make(head,{...setup,[k]:w}),run),false);
 for(const [k,w] of [["sha256_verified",false],["package_identity_verified",false],["version","unknown"],["bytes",0]])t(()=>verifyPrivate(make(head,{...setup,packages:[{...packages[0],[k]:w},...packages.slice(1)]}),run),false);
 t(()=>verifyPrivate(make(head,{...setup,packages:packages.slice(1)}),run),false);
 for(const m of [v+"VULKAN_SIGNED_INDEX=PASS",v+"PACKAGE_EXTRACT=PASS name="+name,v+"PACKAGE_DOWNLOAD_RESULT name="+name+" mirror=1 exit=0 integrity=true"])t(()=>verifyPrivate(make(head.filter(x=>x!==m)),run),false);
 t(()=>verifyPrivate(make(head.map(x=>x===v+"PACKAGE_DOWNLOAD_RESULT name="+name+" mirror=1 exit=0 integrity=true"?fail:x)),run),false);
 t(()=>verifyPrivate(make(head,setup,tail.filter(x=>x!==p+"PHASE=private_icd_selected")),run),false);
 t(()=>verifyPrivate(make(head,setup,tail,{...q,original_module_identity_verified:true}),run),false);
 t(()=>verifyPrivate(make(head,setup,tail,{...q,raw_module_pair_exact_all_arms:false}),run),false);
 t(()=>verifyPrivate(make(head,setup,tail,{...q,run_id:"wrong"}),run),false);
 t(()=>verifyPrivate(make().replace(/\n[^\n]+$/,""),run),false);
 return {passed:count,total:count};
}

try { const [mode,arg,run]=process.argv.slice(2); need(mode,'mode'); const result=mode==='--self-test'?{system:selfTest(),private:privateSelfTest()}:mode==='--private-sysroot'?(need(arg&&run,'JOB_LOG RUN-ATTEMPT'),verifyPrivate(readFileSync(arg,'utf8'),run)):verify(readFileSync(mode,'utf8'),arg); console.log(JSON.stringify(result)); } catch(e) { console.error('REJECT: '+e.message); process.exitCode=1; }
