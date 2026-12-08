// Independent remaining cases log audit. Aggregate evidence only; authenticate official run/artifact separately.
// Usage: node qa/evidence/audit_wm_remaining_specialization.mjs JOB_LOG HISTORICAL_48025310191_LOG PINNED_HISTORICAL_JSON RUN-ATTEMPT
// --self-test HISTORICAL_LOG PINNED_HISTORICAL_JSON PINNED_CASE0_JSON
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function need(x,m){if(!x)throw Error(m)}

function norm(x){return Array.isArray(x)?x.map(norm):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x}

function same(a,b){return JSON.stringify(norm(a))===JSON.stringify(norm(b))}

function marks(log){return log.split(/\r?\n/).filter(s=>/^\d{4}-\d\d-\d\dT\S+Z WM01_/.test(s)).map(s=>s.slice(s.indexOf(" ")+1).trim())}

function rows(a,m){return a.map((s,i)=>[s,i]).filter(([s])=>s.startsWith(m+" {")).map(([s,i])=>[JSON.parse(s.slice(m.length+1)),i])}

function flags(q,keys,v){return keys.split(" ").every(k=>q[k]===v)}

function verify(log,historyLog,prior,run){
 const a=marks(log),h=marks(historyLog),old=rows(h,"WM01_FIFTH_ROUTE_TRANSPORT").map(([q])=>q),oldRaster=rows(h,"WM01_FIFTH_RASTER").map(([q])=>q);
 need(prior.run_id===48025310191&&prior.head_sha==="7b00393f687ef968a4a7299ec78863edd6735677"&&prior.conclusion==="success","historical run");
 need(prior.observation.case_count===3&&prior.observation.cases.length===3&&old.length===3&&oldRaster.length===3,"historical population");
 need([0,1,2].every(i=>old[i].case_index===i&&oldRaster[i].case_index===i&&same(old[i],prior.observation.cases[i])),"historical receipt replay");
 const rr=rows(a,"WM01_REMAINING_SPECIALIZATION"),[control,ci]=rr[0]??[];
 need(rr.length===3&&control.status==="AUTHORED_REMAINING_SPECIALIZATION_CONTROLS"&&control.controls===4&&control.errors===0&&control.failures===0&&control.actual_guest===false,"controls and actual population");
 const tr=rows(a,"WM01_TRACED_GUEST_TRANSPORT"),ras=rows(a,"WM01_FIFTH_RASTER");
 need(tr.length===4&&ras.length===2,"transport population");
 let prev=ci;
 const scopes="XAPK actual_engine_selected_module_pairs_verified full_pipeline_identity_verified game_runtime original_module_identity_verified original_payload_exported original_specialized_machine_code_verified physical_phone production_modified white_mesh_repair_verified";
 const topology=z=>z.empty0_draws===0&&z.empty1_draws===0&&z.draw_window_draws===1&&z.repeat_window_draws===1&&flags(z,"empty_windows_equal draw_repeat_commands_equal",true);
 const full="baseline_both_stages_specialized rollback_both_stages_specialized baseline_rollback_raw_pair_exact baseline_rollback_specialized_pair_exact baseline_rollback_mapping_exact";
 const summary=[];
 for(let i=0;i<2;i++){
  const caseId=i+1,[q,qi]=rr[i+1],[r,ri]=ras[i],pair=tr.slice(2*i,2*i+2);
  need(q.status==="OBSERVED_REMAINING_FIFTH_SPECIALIZATION_CENSUS"&&q.phase==="complete"&&q.run_id===run&&q.case_index===caseId,"case identity");
  need(prev<pair[0][1]&&pair[0][1]<ri&&ri<pair[1][1]&&pair[1][1]<qi,"receipt order");prev=qi;
  for(let j=0;j<2;j++){const t=pair[j][0];need(t.run_id===run&&t.layer_arm===["baseline","observed"][j]&&t.layer_disabled_exact===(j===0)&&t.layer_enabled_exact===(j===1)&&t.android_api===30&&t.requested_gpu==="lavapipe"&&flags(t,"clean_exit process_exit_observed four_input_byte_comparisons raster_pulled",true)&&t.fatal_signal_count===0&&t.java_fatal_count===0,"transport");need(["apk_sha256","layer_sha256"].every(k=>/^[a-f0-9]{64}$/.test(t[k])&&t[k]===tr[0][0][k]),"paired identity")}
  need(r.case_index===caseId&&r.status==="OBSERVED_FIFTH_SHADER_ANDROID_RASTER_ABA"&&r.phase==="complete"&&r.backend==="Vulkan"&&r.device_family==="lavapipe"&&r.guest_api===30&&r.private_frames===48&&flags(r,"android_runtime_draw_verified exact_repeat_rollback",true)&&same(r.views,oldRaster[caseId].views),"historical raster");
  need(flags(r,"original_lighting_verified actual_engine_selected_module_pairs_verified game_runtime original_payload_exported physical_phone production_modified white_mesh_repair_verified XAPK",false),"raster scope");
  need(Object.entries({layer_off_on_frames_exact:48,physical_frames:96,marker_windows:24,catalog_keys:564,draw_records:12,isolated_candidate_views:2,unique_candidate_key_views:2}).every(([k,v])=>q[k]===v),"case counts");
  need(q.distinct_module_pairs===old[caseId].distinct_module_pairs&&q.ambiguous_module_pairs===old[caseId].ambiguous_module_pairs,"catalog population");
  need(flags(q,"actual_guest historical_raster_metrics_exact receipt_pair_exact four_inputs_exact both_clean_exit",true)&&flags(q,scopes,false),"case scope");
  const c=q.raw_stage_catalog_census;
  need(q.views.length===2&&c.views.length===2&&flags(c,"baseline_is_engine_redirect raw_membership_only",true)&&c.private_hashes_exported===false&&Object.keys(c.cross_view).sort().join(",")==="a0,a1,b0","stage census scope");
  for(let v=0;v<2;v++){
    const x=q.views[v],raw=c.views[v],expect=old[caseId].views[v];
    need(x.view===v&&raw.view===v&&["baseline","candidate","rollback"].every(k=>topology(x[k])),"view topology");
    need(x.candidate_unspecialized===true&&same(x.candidate,expect.candidate)&&same(x.candidate_route,expect.candidate_route)&&x.candidate_route.unique_diagnostic_key===true,"historical B route");
    const bools=full+" original_raw_pair_observed rollback_raw_pair_observed baseline_rollback_full_draw_signature_exact full_observed_program_aba";
    need(bools.split(" ").every(k=>typeof x[k]==="boolean")&&x.full_observed_program_aba===flags(x,full,true),"view ABA");
    for(const [arm,role,flag,spec] of [["a0","baseline","original_raw_pair_observed","baseline_both_stages_specialized"],["b0","candidate",null,null],["a1","rollback","rollback_raw_pair_observed","rollback_both_stages_specialized"]]){
      const z=raw[arm],present=x[role].status==="ISOLATED_INDEXED_DRAW_PAIR";
      need(z.observed===present&&(flag===null||(x[flag]===present&&(!x[spec]||present))),"stage observation");
      if(present){const [np,nv,nf]=["raw_pair_matching_keys","vertex_raw_matching_keys","fragment_raw_matching_keys"].map(k=>z[k]);need([np,nv,nf].every(n=>Number.isInteger(n)&&n>=0&&n<=564)&&np<=Math.min(nv,nf)&&z.stage_membership_not_program_identity===true,"stage count bounds");}
      else need(Object.keys(z).join(",")==="observed","unresolved stage");
    }
    need(raw.b0.observed===true&&raw.b0.raw_pair_matching_keys===1,"unique B pair");
    if(x.original_raw_pair_observed)need(raw.a0.raw_pair_matching_keys===x.baseline_raw_catalog_route.matching_keys&&typeof x.baseline_candidate_raw_pair_equal==="boolean"&&typeof x.baseline_candidate_specialized_pair_equal==="boolean"&&(!x.baseline_candidate_specialized_pair_equal||x.baseline_candidate_raw_pair_equal),"baseline membership");
    else need(!["baseline_raw_catalog_route","baseline_candidate_raw_pair_equal","baseline_candidate_specialized_pair_equal"].some(k=>k in x),"unresolved baseline");
    need((x.original_raw_pair_observed&&x.rollback_raw_pair_observed)||!["baseline_rollback_raw_pair_exact","baseline_rollback_specialized_pair_exact","baseline_rollback_mapping_exact","baseline_rollback_full_draw_signature_exact"].some(k=>x[k]),"unresolved ABA");
    need(!x.baseline_rollback_specialized_pair_exact||x.baseline_rollback_raw_pair_exact,"specialized implies raw");
    need(!x.baseline_rollback_full_draw_signature_exact||(x.baseline_rollback_specialized_pair_exact&&x.baseline_rollback_mapping_exact),"full draw signature");
  }
  for(const [k,x] of Object.entries(c.cross_view)){
    need(["both_views_observed","mapped_program_pair_exact_across_views","raw_pair_exact_across_views"].every(n=>typeof x[n]==="boolean")&&x.both_views_observed===c.views.every(v=>v[k].observed)&&(!x.mapped_program_pair_exact_across_views||x.raw_pair_exact_across_views)&&(!x.raw_pair_exact_across_views||x.both_views_observed),"cross view");
  }
  const n=k=>q.views.filter(v=>v[k]).length;
  need(q.full_observed_program_aba_views===n("full_observed_program_aba")&&q.full_observed_program_aba_verified===(n("full_observed_program_aba")===2)&&q.original_raw_pair_observed_views===n("original_raw_pair_observed")&&q.original_both_stages_specialized_views===n("baseline_both_stages_specialized")&&q.original_specialization_capture_observed===(n("baseline_both_stages_specialized")>0),"case aggregation");
  need(q.reason_counts&&Object.values(q.reason_counts).every(x=>Number.isInteger(x)&&x>=0&&x<=12),"reason bounds");
  need(q.specialization_census&&["vertex","fragment"].every(k=>{const s=q.specialization_census,n=s[k+"_nonempty_records"]??0,m=s[k+"_mapped_entries"]??0;return Number.isInteger(n)&&n>=0&&n<=12&&Number.isInteger(m)&&m>=n&&m<=n*64&&[s[k+"_unknown_specid_entries"]??0,s[k+"_width_mismatch_entries"]??0].every(z=>Number.isInteger(z)&&z>=0&&z<=m)}),"specialization bounds");
  summary.push({case:caseId,full:q.full_observed_program_aba_views,raw:q.original_raw_pair_observed_views});
 }
 const ag=rows(a,"WM01_REMAINING_SPECIALIZATION_AGGREGATE");need(ag.length===1&&ag[0][1]>prev,"aggregate order");const [q,ai]=ag[0];
 need(q.status==="OBSERVED_REMAINING_FIFTH_SPECIALIZATION_AGGREGATE"&&q.phase==="complete"&&q.run_id===run&&same(q.cases,[1,2])&&Object.entries({case_count:2,paired_frames:96,physical_frames:192,marker_windows:48,draw_records:24,view_count:4,unique_candidate_key_views:4,full_observed_program_aba_views:summary.reduce((s,x)=>s+x.full,0),original_raw_pair_observed_views:summary.reduce((s,x)=>s+x.raw,0)}).every(([k,v])=>q[k]===v)&&flags(q,"case0_replayed game_runtime white_mesh_repair_verified original_payload_exported production_modified physical_phone XAPK",false),"aggregate scope/counts");
 const final=a.map((s,i)=>[s,i]).filter(([s])=>s.startsWith("WM01_REMAINING_SPECIALIZATION_ADMISSION="));
 need(final.length===1&&final[0][1]>ai&&final[0][0]==="WM01_REMAINING_SPECIALIZATION_ADMISSION=PASS cases=1,2 paired_frames=96 full_observed_program_aba_views="+q.full_observed_program_aba_views,"final gate");
 return {status:"PASS",scope:"ISOLATED_ANDROID_REMAINING_CASE_CAPTURE_ONLY",run,summary,paired_frames:96,full_observed_program_aba_views:q.full_observed_program_aba_views,game_runtime:false}
}

function fixture(historyLog,case0,run){
 const old=rows(marks(historyLog),"WM01_FIFTH_RASTER").map(([q])=>q),copy=x=>JSON.parse(JSON.stringify(x)),q=[1,2].map(i=>({...copy(case0.observation),case_index:i,status:"OBSERVED_REMAINING_FIFTH_SPECIALIZATION_CENSUS",run_id:run,raw_stage_catalog_census:{baseline_is_engine_redirect:true,raw_membership_only:true,private_hashes_exported:false,views:[0,1].map(view=>({view,a0:{observed:true,vertex_raw_matching_keys:0,fragment_raw_matching_keys:0,raw_pair_matching_keys:0,stage_membership_not_program_identity:true},b0:{observed:true,vertex_raw_matching_keys:1,fragment_raw_matching_keys:1,raw_pair_matching_keys:1,stage_membership_not_program_identity:true},a1:{observed:true,vertex_raw_matching_keys:0,fragment_raw_matching_keys:0,raw_pair_matching_keys:0,stage_membership_not_program_identity:true}})),cross_view:Object.fromEntries(["a0","b0","a1"].map(k=>[k,{both_views_observed:true,raw_pair_exact_across_views:true,mapped_program_pair_exact_across_views:true}]))}}));
 const t=[0,1].map(i=>({run_id:run,layer_arm:["baseline","observed"][i],layer_disabled_exact:i===0,layer_enabled_exact:i===1,android_api:30,requested_gpu:"lavapipe",clean_exit:true,process_exit_observed:true,four_input_byte_comparisons:true,raster_pulled:true,fatal_signal_count:0,java_fatal_count:0,apk_sha256:"a".repeat(64),layer_sha256:"b".repeat(64)}));
 const ag={status:"OBSERVED_REMAINING_FIFTH_SPECIALIZATION_AGGREGATE",phase:"complete",run_id:run,case_count:2,cases:[1,2],paired_frames:96,physical_frames:192,marker_windows:48,draw_records:24,view_count:4,full_observed_program_aba_views:4,unique_candidate_key_views:4,original_raw_pair_observed_views:4,case0_replayed:false,game_runtime:false,white_mesh_repair_verified:false,original_payload_exported:false,production_modified:false,physical_phone:false,XAPK:false};
 const c={status:"AUTHORED_REMAINING_SPECIALIZATION_CONTROLS",controls:4,errors:0,failures:0,actual_guest:false};return {q,t,ag,c,ras:old.slice(1)};
}

function makeLog(f){const j=(m,q)=>m+" "+JSON.stringify(q);return [j("WM01_REMAINING_SPECIALIZATION",f.c),...f.q.flatMap((q,i)=>[j("WM01_TRACED_GUEST_TRANSPORT",f.t[0]),j("WM01_FIFTH_RASTER",f.ras[i]),j("WM01_TRACED_GUEST_TRANSPORT",f.t[1]),j("WM01_REMAINING_SPECIALIZATION",q)]),j("WM01_REMAINING_SPECIALIZATION_AGGREGATE",f.ag),"WM01_REMAINING_SPECIALIZATION_ADMISSION=PASS cases=1,2 paired_frames=96 full_observed_program_aba_views="+f.ag.full_observed_program_aba_views].map(s=>"2026-12-08T16:00:00.000Z "+s).join("\n")}

function selfTest(h,p,c){const run="synthetic-1";let n=0;function t(mut,want){const f=fixture(h,c,run);mut(f);let ok=true;try{verify(makeLog(f),h,p,run)}catch(e){ok=false;if(want)throw e}need(ok===want,"control "+(n+1));n++}
 t(f=>{},true);
 t(f=>{const x=f.q[0].views[0];x.baseline_rollback_mapping_exact=false;x.baseline_rollback_full_draw_signature_exact=false;x.full_observed_program_aba=false;f.q[0].full_observed_program_aba_views=1;f.q[0].full_observed_program_aba_verified=false;f.ag.full_observed_program_aba_views=3},true);
 t(f=>{f.q[0].case_index=0},false);t(f=>{f.q[1].case_index=1},false);t(f=>{f.ag.full_observed_program_aba_views=5},false);t(f=>{f.ag.case0_replayed=true},false);t(f=>{f.q[0].game_runtime=true},false);t(f=>{f.q[0].views[0].candidate_route.unique_diagnostic_key=false},false);t(f=>{f.q[1].raw_stage_catalog_census.views[1].a0.raw_pair_matching_keys=1},false);t(f=>{f.q[0].raw_stage_catalog_census.views[0].b0.vertex_raw_matching_keys=0},false);t(f=>{f.q[0].raw_stage_catalog_census.cross_view.a0.raw_pair_exact_across_views=false},false);t(f=>{f.q[0].raw_stage_catalog_census.baseline_is_engine_redirect=false},false);t(f=>{f.q[0].views[0].original_raw_pair_observed=false},false);t(f=>{f.q[0].views[0].baseline_rollback_raw_pair_exact=false},false);t(f=>{f.t[1].layer_sha256="c".repeat(64)},false);t(f=>{f.ras[1].views[0].classification="invented"},false);t(f=>{f.q[0].reason_counts={invalid:13}},false);t(f=>{f.q[1].specialization_census.vertex_unknown_specid_entries=9},false);t(f=>{f.q[0].full_observed_program_aba_views=1},false);return {passed:n,total:n}}
function pinned(path,sha){const b=readFileSync(path);need(createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")===sha,"pinned receipt blob");return JSON.parse(b.toString("utf8"))}
try{const [mode,h,p,x]=process.argv.slice(2);need(mode&&h&&p&&x,"arguments");const prior=pinned(p,"09d376490078bdf836f771ac46aaf65c75ec226f"),history=readFileSync(h,"utf8");console.log(JSON.stringify(mode==="--self-test"?selfTest(history,prior,pinned(x,"4780cd4a187aa80eb30931c02cfbc9a6b8ba2b62")):verify(readFileSync(mode,"utf8"),history,prior,x)))}catch(e){console.error("REJECT: "+e.message);process.exitCode=1}
