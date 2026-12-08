// Independent aggregate-log audit; not a private pixel/byte or official run authentication tool.
// Usage: node qa/evidence/audit_wm_actual_specialization.mjs JOB_LOG HISTORICAL_48071044102_LOG PINNED_REASON_JSON RUN-ATTEMPT
// Self-test: replace JOB_LOG with --self-test (RUN-ATTEMPT not needed).
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function need(x,m){if(!x)throw Error(m)}

function norm(x){return Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x}

function same(a,b){return JSON.stringify(norm(a))===JSON.stringify(norm(b))}

function marks(log){return log.split(/\r?\n/).filter(x=>/^\d{4}-\d\d-\d\dT\S+Z WM01_/.test(x)).map(x=>x.slice(x.indexOf(" ")+1).trim())}

function verify(log,historicalLog,prior,run){
 const l=marks(log),h=marks(historicalLog);
 const rows=(a,m)=>a.map((s,i)=>[s,i]).filter(([s])=>s.startsWith(m+" {")).map(([s,i])=>[JSON.parse(s.slice(m.length+1)),i]);
 const single=(a,m)=>{const x=rows(a,m);need(x.length===1,m+" unique");return x[0]};
 const [old]=single(h,"WM01_FIFTH_RASTER");
 const oldMarks=rows(h,"WM01_FIFTH_ROUTE_REASON_ACTUAL").filter(([x])=>x.status==="OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS");
 need(prior.run_id===48071044102&&prior.conclusion==="success"&&prior.head_sha==="4f3369f2e0f8b1be6c7437126a0d799004017daa"&&oldMarks.length===1&&same(oldMarks[0][0],prior.observation),"pinned reason receipt replay");
 const expect=prior.observation.selected_route.views;
 need(prior.observation.run_id==="48071044102-1"&&prior.observation.case_index===0&&prior.observation.actual_guest===true&&prior.observation.incomplete_records===8&&expect.length===2,"historical scope");
 const a=rows(l,"WM01_FIFTH_SPECIALIZATION_ACTUAL");
 need(a.length===2,"control and actual receipt required");
 const [c,ci]=a[0],[q,qi]=a[1];
 need(c.status==="AUTHORED_FIFTH_SPECIALIZATION_ACTUAL_CONTROLS"&&c.controls===7&&c.failures===0&&c.errors===0&&c.actual_guest===false,"controls");
 need(q.status==="OBSERVED_FIFTH_SPECIALIZATION_PROGRAM_CENSUS"&&q.phase==="complete"&&q.run_id===run&&q.case_index===0,"actual identity");
 for(const [k,v] of Object.entries({layer_off_on_frames_exact:48,physical_frames:96,marker_windows:24,catalog_keys:564,draw_records:12,isolated_candidate_views:2,unique_candidate_key_views:2,distinct_module_pairs:472,ambiguous_module_pairs:76}))need(q[k]===v,"count "+k);
 for(const k of ["actual_guest","historical_raster_metrics_exact","receipt_pair_exact","four_inputs_exact","both_clean_exit"])need(q[k]===true,"required "+k);
 for(const k of ["original_specialized_machine_code_verified","full_pipeline_identity_verified","original_module_identity_verified","actual_engine_selected_module_pairs_verified","game_runtime","white_mesh_repair_verified","original_payload_exported","physical_phone","production_modified","XAPK"])need(q[k]===false,"scope "+k);
 const tr=rows(l,"WM01_TRACED_GUEST_TRANSPORT");need(tr.length===2,"two guest receipts");
 for(let i=0;i<2;i++){const [t]=tr[i];need(t.run_id===run&&t.layer_arm===["baseline","observed"][i]&&t.layer_disabled_exact===(i===0)&&t.layer_enabled_exact===(i===1)&&t.android_api===30&&t.requested_gpu==="lavapipe"&&t.clean_exit===true&&t.process_exit_observed===true&&t.four_input_byte_comparisons===true&&t.raster_pulled===true&&t.fatal_signal_count===0&&t.java_fatal_count===0,"transport "+i);
 for(const k of ["apk_sha256","layer_sha256"])need(/^[a-f0-9]{64}$/.test(t[k])&&t[k]===tr[0][0][k],"paired "+k)}
 const [r,ri]=single(l,"WM01_FIFTH_RASTER");
 need(old.status==="OBSERVED_FIFTH_SHADER_ANDROID_RASTER_ABA"&&r.status===old.status&&r.case_index===0&&r.phase==="complete"&&r.backend==="Vulkan"&&r.device_family==="lavapipe"&&r.guest_api===30&&r.private_frames===48&&r.android_runtime_draw_verified===true&&r.exact_repeat_rollback===true&&same(r.views,old.views),"historical raster metrics");
 for(const k of ["original_lighting_verified","actual_engine_selected_module_pairs_verified","game_runtime","white_mesh_repair_verified","original_payload_exported","physical_phone","production_modified","XAPK"])need(r[k]===false,"raster scope "+k);
 need(ci<tr[0][1]&&tr[0][1]<ri&&ri<tr[1][1]&&tr[1][1]<qi,"transport order");
 const integer=(v,min,max)=>Number.isInteger(v)&&v>=min&&v<=max;
 need(q.views.length===2,"view count");
 const bools=["candidate_unspecialized","original_raw_pair_observed","rollback_raw_pair_observed","baseline_both_stages_specialized","rollback_both_stages_specialized","baseline_rollback_raw_pair_exact","baseline_rollback_specialized_pair_exact","baseline_rollback_mapping_exact","baseline_rollback_full_draw_signature_exact","full_observed_program_aba"];
 for(let i=0;i<2;i++){
   const v=q.views[i];need(v.view===i&&bools.every(k=>typeof v[k]==="boolean"),"view flags");
   for(const k of ["baseline","candidate","rollback"]){const w=v[k];need(w.empty0_draws===0&&w.empty1_draws===0&&w.draw_window_draws===1&&w.repeat_window_draws===1&&w.empty_windows_equal===true&&w.draw_repeat_commands_equal===true,"topology "+k)}
   need(v.candidate_unspecialized&&same(v.candidate,expect[i].candidate)&&same(v.candidate_route,expect[i].candidate_route)&&v.candidate_route.unique_diagnostic_key===true,"historical B route");
   for(const [role,key,special] of [["baseline","original_raw_pair_observed","baseline_both_stages_specialized"],["rollback","rollback_raw_pair_observed","rollback_both_stages_specialized"]]){const w=v[role];need(v[key]===(w.status==="ISOLATED_INDEXED_DRAW_PAIR")&&(!v[special]||v[key]),"stage observation "+role)}
   const both=v.original_raw_pair_observed&&v.rollback_raw_pair_observed;
   need(both||!["baseline_rollback_raw_pair_exact","baseline_rollback_specialized_pair_exact","baseline_rollback_mapping_exact","baseline_rollback_full_draw_signature_exact"].some(k=>v[k]),"unresolved not promoted");
   need(!v.baseline_rollback_specialized_pair_exact||v.baseline_rollback_raw_pair_exact,"specialized implies raw");
   need(!v.baseline_rollback_full_draw_signature_exact||v.baseline_rollback_specialized_pair_exact&&v.baseline_rollback_mapping_exact,"full signature implies identity");
   need(v.full_observed_program_aba===["baseline_both_stages_specialized","rollback_both_stages_specialized","baseline_rollback_raw_pair_exact","baseline_rollback_specialized_pair_exact","baseline_rollback_mapping_exact"].every(k=>v[k]),"per-view ABA");
   if(v.original_raw_pair_observed){need(v.baseline_raw_catalog_route&&typeof v.baseline_candidate_raw_pair_equal==="boolean"&&typeof v.baseline_candidate_specialized_pair_equal==="boolean"&&(!v.baseline_candidate_specialized_pair_equal||v.baseline_candidate_raw_pair_equal)&&(!v.baseline_both_stages_specialized||!v.baseline_candidate_specialized_pair_equal),"separate raw and specialized identity")}
   else need(!["baseline_raw_catalog_route","baseline_candidate_raw_pair_equal","baseline_candidate_specialized_pair_equal"].some(k=>k in v),"unresolved catalog promotion");
 }
 const count=k=>q.views.filter(v=>v[k]).length;
 need(q.full_observed_program_aba_views===count("full_observed_program_aba")&&q.full_observed_program_aba_verified===(q.full_observed_program_aba_views===2)&&q.original_raw_pair_observed_views===count("original_raw_pair_observed")&&q.original_both_stages_specialized_views===count("baseline_both_stages_specialized")&&q.original_specialization_capture_observed===(q.original_both_stages_specialized_views>0),"aggregate view flags");
 need(q.reason_counts&&q.specialization_census&&Object.values(q.reason_counts).every(x=>integer(x,0,12)),"reason census bounds");
 for(const stage of ["vertex","fragment"]){const s=q.specialization_census,n=s[stage+"_nonempty_records"]??0,m=s[stage+"_mapped_entries"]??0;need(integer(n,0,12)&&integer(m,n,n*64)&&(s[stage+"_unknown_specid_entries"]??0)===0&&(s[stage+"_width_mismatch_entries"]??0)===0,"mapped declaration census")}
 const final=l.map((s,i)=>[s,i]).filter(([s])=>s.startsWith("WM01_FIFTH_SPECIALIZATION_ADMISSION="));need(final.length===1&&final[0][1]>qi&&final[0][0]==="WM01_FIFTH_SPECIALIZATION_ADMISSION=PASS case=0 paired_frames=48 full_observed_program_aba_views="+q.full_observed_program_aba_views,"final gate");
 return {status:"PASS",scope:"ISOLATED_ANDROID_CAPTURE_ONLY",run,full_observed_program_aba_views:q.full_observed_program_aba_views,original_both_stages_specialized_views:q.original_both_stages_specialized_views,paired_frames:48,draw_records:12,game_runtime:false};
}

function selfTest(history,prior){
 const h=marks(history).find(s=>s.startsWith("WM01_FIFTH_RASTER {")),r=JSON.parse(h.slice(h.indexOf(" ")+1)),old=prior.observation.selected_route.views;
 const run="synthetic-1";
 const c={status:"AUTHORED_FIFTH_SPECIALIZATION_ACTUAL_CONTROLS",controls:7,failures:0,errors:0,actual_guest:false};
 const q={status:"OBSERVED_FIFTH_SPECIALIZATION_PROGRAM_CENSUS",phase:"complete",run_id:run,case_index:0,layer_off_on_frames_exact:48,physical_frames:96,marker_windows:24,catalog_keys:564,draw_records:12,isolated_candidate_views:2,unique_candidate_key_views:2,distinct_module_pairs:472,ambiguous_module_pairs:76,actual_guest:true,historical_raster_metrics_exact:true,receipt_pair_exact:true,four_inputs_exact:true,both_clean_exit:true,reason_counts:{},specialization_census:{vertex_nonempty_records:8,vertex_mapped_entries:8,fragment_nonempty_records:8,fragment_mapped_entries:8},full_observed_program_aba_views:2,full_observed_program_aba_verified:true,original_raw_pair_observed_views:2,original_both_stages_specialized_views:2,original_specialization_capture_observed:true};
 for(const k of ["original_specialized_machine_code_verified","full_pipeline_identity_verified","original_module_identity_verified","actual_engine_selected_module_pairs_verified","game_runtime","white_mesh_repair_verified","original_payload_exported","physical_phone","production_modified","XAPK"])q[k]=false;
 q.views=old.map((v,i)=>({view:i,baseline:structured(v.candidate),candidate:structured(v.candidate),rollback:structured(v.candidate),candidate_route:structured(v.candidate_route),candidate_unspecialized:true,original_raw_pair_observed:true,rollback_raw_pair_observed:true,baseline_both_stages_specialized:true,rollback_both_stages_specialized:true,baseline_rollback_raw_pair_exact:true,baseline_rollback_specialized_pair_exact:true,baseline_rollback_mapping_exact:true,baseline_rollback_full_draw_signature_exact:true,full_observed_program_aba:true,baseline_raw_catalog_route:{catalog_module_pair_matched:false},baseline_candidate_raw_pair_equal:false,baseline_candidate_specialized_pair_equal:false}));
 function structured(v){return JSON.parse(JSON.stringify(v))}
 const tr=[0,1].map(i=>({run_id:run,layer_arm:["baseline","observed"][i],layer_disabled_exact:i===0,layer_enabled_exact:i===1,android_api:30,requested_gpu:"lavapipe",clean_exit:true,process_exit_observed:true,four_input_byte_comparisons:true,raster_pulled:true,fatal_signal_count:0,java_fatal_count:0,apk_sha256:"a".repeat(64),layer_sha256:"b".repeat(64)}));
 const j=(m,x)=>m+" "+JSON.stringify(x);
 function make(x=q,rr=r,tt=tr){return [j("WM01_FIFTH_SPECIALIZATION_ACTUAL",c),j("WM01_TRACED_GUEST_TRANSPORT",tt[0]),j("WM01_FIFTH_RASTER",rr),j("WM01_TRACED_GUEST_TRANSPORT",tt[1]),j("WM01_FIFTH_SPECIALIZATION_ACTUAL",x),"WM01_FIFTH_SPECIALIZATION_ADMISSION=PASS case=0 paired_frames=48 full_observed_program_aba_views="+x.full_observed_program_aba_views].map(s=>"2026-12-08T15:00:00.0000000Z "+s).join("\n")}
 let count=0;function t(f,ok){let pass=false;try{f();pass=true}catch{}need(pass===ok,"synthetic "+(count+1));count++}
 t(()=>verify(make(),history,prior,run),true);
 const partial=structured(q);partial.views[0].baseline_rollback_specialized_pair_exact=false;partial.views[0].baseline_rollback_full_draw_signature_exact=false;partial.views[0].full_observed_program_aba=false;partial.full_observed_program_aba_views=1;partial.full_observed_program_aba_verified=false;
 t(()=>verify(make(partial),history,prior,run),true);
 const zero=structured(partial);zero.views[1].baseline_rollback_mapping_exact=false;zero.views[1].baseline_rollback_full_draw_signature_exact=false;zero.views[1].full_observed_program_aba=false;zero.full_observed_program_aba_views=0;
 t(()=>verify(make(zero),history,prior,run),true);
 for(const [k,v] of [["actual_guest",false],["game_runtime",true],["full_pipeline_identity_verified",true],["original_module_identity_verified",true],["layer_off_on_frames_exact",47],["draw_records",11],["run_id","stale"],["full_observed_program_aba_views",1],["full_observed_program_aba_verified",false]])t(()=>verify(make({...q,[k]:v}),history,prior,run),false);
 for(const [k,v] of [["baseline_rollback_raw_pair_exact",false],["baseline_rollback_specialized_pair_exact",false],["baseline_rollback_mapping_exact",false],["candidate_unspecialized",false],["original_raw_pair_observed",false]]){const z=structured(q);z.views[0][k]=v;t(()=>verify(make(z),history,prior,run),false)}
 const drift=structured(q);drift.views[0].candidate_route.unique_diagnostic_key=false;t(()=>verify(make(drift),history,prior,run),false);
 const wrong=structured(r);wrong.views[0].view=9;t(()=>verify(make(q,wrong),history,prior,run),false);
 const bad=structured(tr);bad[1].layer_sha256="c".repeat(64);t(()=>verify(make(q,r,bad),history,prior,run),false);
 t(()=>verify(make().replace(/\n[^\n]+$/,""),history,prior,run),false);
 t(()=>verify(history,history,prior,run),false);
 return {passed:count,total:count};
}
try { const [mode,h,p,run]=process.argv.slice(2);need(mode&&h&&p,'arguments');const b=readFileSync(p);need(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')==='d84df10e2d7ee22a305eb88973fcae83d07ede8c','historical receipt Git blob');const history=readFileSync(h,'utf8'),prior=JSON.parse(b.toString('utf8'));console.log(JSON.stringify(mode==='--self-test'?selfTest(history,prior):verify(readFileSync(mode,'utf8'),history,prior,run))); } catch(e) { console.error('REJECT: '+e.message); process.exitCode=1; }
