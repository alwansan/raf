// Independent public-safe log verifier; does not authenticate run/job/artifact API or private bytes.
// Usage: node qa/evidence/audit_wm_route_reasons.mjs JOB_LOG HISTORICAL_48025310191_JOB_LOG [RUN_ATTEMPT]
// Self test: node qa/evidence/audit_wm_route_reasons.mjs --self-test HISTORICAL_48025310191_JOB_LOG
import {readFileSync} from 'node:fs';
function extract(log,marker){return log.split(/\r?\n/).filter(l=>l.match(new RegExp("^\\S+ "+marker+" \\{"))).map(l=>JSON.parse(l.slice(l.indexOf(" {")+1)))}

function same(a,b){const normalize=x=>Array.isArray(x)?x.map(normalize):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,normalize(x[k])])):x;return JSON.stringify(normalize(a))===JSON.stringify(normalize(b))}

function need(v,m){if(!v)throw Error(m)}

function verify(log,history,run="48071044102-1"){
 const historical=extract(history,"WM01_FIFTH_ROUTE_TRANSPORT").filter(x=>x.status==="OBSERVED_FIFTH_ISOLATED_VULKAN_ROUTE_CENSUS"&&x.case_index===0);
 need(historical.length===1,"unique historic case0");
 const h=historical[0],all=extract(log,"WM01_FIFTH_ROUTE_REASON_ACTUAL");
 const controls=all.filter(x=>x.status==="AUTHORED_FIFTH_ROUTE_REASON_ACTUAL_CONTROLS");
 const actual=all.filter(x=>x.status==="OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS");
 need(controls.length===1&&controls[0].controls===4&&controls[0].errors===0&&controls[0].failures===0&&controls[0].actual_guest===false,"authored controls");
 need(actual.length===1&&all.length===2&&all[0]===controls[0]&&all[1]===actual[0],"unique ordered observation");
 const q=actual[0],s=q.selected_route;
 need(q.run_id===run&&q.case_index===0&&q.phase==="complete","identity");
 for(const [k,v] of Object.entries({layer_off_on_frames_exact:48,physical_frames:96,marker_windows:24,catalog_keys:564,draw_records:12,incomplete_records:8}))need(q[k]===v,"count "+k);
 for(const k of ["actual_guest","actual_unresolved_reason_observed","historical_raster_metrics_exact","historical_route_views_exact","both_clean_exit","original_isolation_gate_unchanged"])need(q[k]===true,"required "+k);
 for(const k of ["module_identity_from_reasons","original_module_identity_verified","full_aba_module_identity_verified","actual_engine_selected_module_pairs_verified","game_runtime","original_payload_exported","production_modified","white_mesh_repair_verified","physical_phone","XAPK"])need(q[k]===false,"scope "+k);
 need(s?.status===h.status&&s.case_index===0&&s.phase==="complete"&&s.full_aba_pair_evidence_views===0&&s.actual_engine_selected_module_pairs_verified===false,"selected route scope");
 for(const k of ["layer_off_on_frames_exact","marker_windows","catalog_keys","observed_draw_records","both_clean_exit","four_inputs_exact","receipt_pair_exact","historical_raster_metrics_exact","views"])need(same(s[k],h[k]),"historic replay "+k);
 const names=["stage_count_not_two","stage_array_absent","vertex_input_state_absent","shader_module_not_retained","entry_name_not_admitted","specialization_present","vertex_input_layout_not_admitted","vertex_stage_not_admitted","fragment_stage_not_admitted","dynamic_vertex_input","vertex_module_write_failed","fragment_module_write_failed"];
 const totals={},markers={};
 need(Array.isArray(q.arm_views)&&q.arm_views.length===6,"six arm views");
 for(let i=0;i<6;i++){
   const v=q.arm_views[i],view=Math.floor(i/3),arm=["baseline","candidate","rollback"][i%3],prefix=["a0","b0","a1"][i%3]+"v"+view;
   need(v.view===view&&v.arm===arm&&v.draw_records===2&&v.empty_draws===0&&v.draw_repeat_reason_exact===true,"arm identity "+i);
   const rr=v.rejection_reasons;
   need(Array.isArray(rr)&&rr.every((x,j)=>names.includes(x)&&(j===0||names.indexOf(rr[j-1])<names.indexOf(x))),"reason enum/order "+i);
   const ok=arm==="candidate";
   need(v.complete_draw_records===(ok?2:0)&&v.route_status===h.views[view][arm].status&&(ok?rr.length===0:rr.length>0),"arm scope "+i);
   if(rr.includes(names[10])||rr.includes(names[11]))need(rr.length===1,"write failure short circuit");
   if(!ok){for(const suffix of ["d","r"]){markers[prefix+suffix]={};for(const n of rr){markers[prefix+suffix][n]=1;totals[n]=(totals[n]??0)+1}}}
 }
 need(same(q.reason_counts,totals)&&same(q.marker_reason_counts,markers),"reason counts and marker parity");
 const admission=log.split(/\r?\n/).filter(l=>/^\S+ WM01_FIFTH_ROUTE_REASON_ADMISSION=PASS case=0 paired_frames=48 observed_rejection_only=true\s*$/.test(l));
 const observedLine=log.split(/\r?\n/).find(l=>/^\S+ WM01_FIFTH_ROUTE_REASON_ACTUAL \{/.test(l)&&JSON.parse(l.slice(l.indexOf(" {")+1)).status==="OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS");
 need(admission.length===1&&observedLine&&log.indexOf(admission[0])>log.indexOf(observedLine),"final admission");
 return {status:"PASS",scope:"OBSERVED_REJECTION_ONLY",draw_records:12,incomplete_records:8,reason_counts:totals};
}

function selfTest(history){
 const h=extract(history,"WM01_FIFTH_ROUTE_TRANSPORT").find(x=>x.status==="OBSERVED_FIFTH_ISOLATED_VULKAN_ROUTE_CENSUS"&&x.case_index===0);
 const c={status:"AUTHORED_FIFTH_ROUTE_REASON_ACTUAL_CONTROLS",controls:4,errors:0,failures:0,actual_guest:false};
 const q={status:"OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS",run_id:"48071044102-1",case_index:0,phase:"complete",layer_off_on_frames_exact:48,physical_frames:96,marker_windows:24,catalog_keys:564,draw_records:12,incomplete_records:8,actual_guest:true,actual_unresolved_reason_observed:true,historical_raster_metrics_exact:true,historical_route_views_exact:true,both_clean_exit:true,original_isolation_gate_unchanged:true,module_identity_from_reasons:false,original_module_identity_verified:false,full_aba_module_identity_verified:false,actual_engine_selected_module_pairs_verified:false,game_runtime:false,original_payload_exported:false,production_modified:false,white_mesh_repair_verified:false,physical_phone:false,XAPK:false,selected_route:h,arm_views:[],reason_counts:{specialization_present:8,fragment_stage_not_admitted:8},marker_reason_counts:{}};
 for(let i=0;i<6;i++){const view=Math.floor(i/3),arm=["baseline","candidate","rollback"][i%3],ok=i%3===1,prefix=["a0","b0","a1"][i%3]+"v"+view; q.arm_views.push({view,arm,draw_records:2,empty_draws:0,draw_repeat_reason_exact:true,rejection_reasons:ok?[]:["specialization_present","fragment_stage_not_admitted"],complete_draw_records:ok?2:0,route_status:h.views[view][arm].status});if(!ok)for(const suffix of ["d","r"])q.marker_reason_counts[prefix+suffix]={specialization_present:1,fragment_stage_not_admitted:1}}
 const mk=(x=q,ctl=c)=>"2026-01-01T00:00:00Z WM01_FIFTH_ROUTE_REASON_ACTUAL "+JSON.stringify(ctl)+"\n2026-01-01T00:00:01Z WM01_FIFTH_ROUTE_REASON_ACTUAL "+JSON.stringify(x)+"\n2026-01-01T00:00:02Z WM01_FIFTH_ROUTE_REASON_ADMISSION=PASS case=0 paired_frames=48 observed_rejection_only=true\n";
 const clone=x=>JSON.parse(JSON.stringify(x)); let passed=0,total=0;
 const test=(fn,expected)=>{total++;let ok=false;try{fn();ok=true}catch{}need(ok===expected,"synthetic control "+total);passed++};
 test(()=>verify(mk(),history),true);
 for(const [key,value] of [["run_id","bad"],["case_index",1],["incomplete_records",7],["physical_frames",48],["original_module_identity_verified",true],["white_mesh_repair_verified",true],["actual_guest",false],["historical_route_views_exact",false],["XAPK",true]])test(()=>verify(mk({...q,[key]:value}),history),false);
 for(const mutate of [x=>x.arm_views[0].rejection_reasons=[],x=>x.arm_views[1].rejection_reasons=["dynamic_vertex_input"],x=>x.arm_views[0].rejection_reasons=["unknown"],x=>x.arm_views[0].rejection_reasons.reverse(),x=>x.arm_views[0].draw_repeat_reason_exact=false,x=>x.reason_counts.specialization_present=7,x=>delete x.marker_reason_counts.a0v0d,x=>x.selected_route.views[0].baseline.status="ISOLATED_INDEXED_DRAW_PAIR",x=>x.arm_views.reverse(),x=>x.arm_views[0].complete_draw_records=2])test(()=>{const z=clone(q);mutate(z);verify(mk(z),history)},false);
 test(()=>verify(mk(q,{...c,failures:1}),history),false);
 test(()=>verify(mk()+mk(),history),false);
 test(()=>verify(mk().split("\n").slice(0,2).join("\n"),history),false);
 test(()=>verify(mk(),"not a historical log"),false);
 test(()=>{const l=mk().trim().split("\n");verify([l[0],l[2],l[1]].join("\n"),history)},false);
 test(()=>{const l=mk().trim().split("\n");l[1]=l[1].replace(JSON.stringify(q),JSON.stringify(q).replace('"case_index":0','"case_index": 0'));verify(l.join("\n"),history)},true);
 return {passed,total};
}

try { const [mode,history,run]=process.argv.slice(2); need(mode&&history,'arguments'); const h=readFileSync(history,'utf8'); console.log(JSON.stringify(mode==='--self-test'?selfTest(h):verify(readFileSync(mode,'utf8'),h,run))); } catch (err) { console.error('REJECT: '+err.message); process.exitCode=1; }
