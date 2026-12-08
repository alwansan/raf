// Independent aggregate-only audit. No private assets/frames are needed.
// Source contract: WM wm01_factorial_raster_summary.py blob d4a6f57ccfcee26ea3f5ab054b00d3a3b62a1fc3.
// Verify official job/head/upload/API and the four case receipts separately.
// A PASS does not establish raster provenance, depth coverage or game repair.
import {readFileSync} from "node:fs";
function audit(c,runId){
 const fail=(ok,label)=>{if(!ok)throw Error(label)};
 const int=(v,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=0&&v<=max;
 const pairs=[["A","N"],["A","S"],["N","SN"],["S","SN"],["A","SN"]];
 const flags=["depth_fragment_coverage_verified","original_pc_pixel_parity","original_lighting_verified","game_runtime","physical_phone","white_mesh_repair_verified","XAPK"];
 fail(c.status==="OBSERVED_FOUR_CASE_FACTORIAL_COLOR_CONTRIBUTION_CENSUS"&&c.run_id===runId,"run/status");
 fail(flags.every(k=>c[k]===false)&&c.authored_guest_control_admitted===true&&c.exact_repeat_rollback===true,"scope");
 fail(c.case_count===4&&c.views===8&&c.private_frames===448&&c.actual_scene_loads===28&&c.actual_exposed_slots_exact===252,"population");
 fail(Array.isArray(c.cases)&&c.cases.length===4&&c.cases.every((x,i)=>x.case_index===i&&typeof x.all_arms_visible_in_both_views==="boolean"&&typeof x.candidate_no_magenta==="boolean"&&Array.isArray(x.views)&&x.views.length===2&&x.views.every((v,j)=>v.view===j)),"case/view identity");
 let views=c.cases.flatMap(x=>x.views),max=128*128;
 function classify(r){
  if(!r.baseline_union||!r.candidate_union)return "EMPTY_CONTRIBUTION_ARM";
  if(r.candidate_magenta_like)return "CANDIDATE_MAGENTA_LIKE_PRESENT";
  if(!r.mask_equal)return "COLOR_CONTRIBUTION_MASK_CHANGED";
  if(r.background_dependent_positions_sum)return "BACKGROUND_DEPENDENT_COLOR_CONTRIBUTION";
  if(r.white_to_chromatic)return "WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION";
  if(r.common_rgb_changed)return "RGB_CHANGE_WITHOUT_WHITE_TO_CHROMATIC_EVIDENCE";
  return "NO_OBSERVED_RGB_CHANGE";
 }
 const countFields=["baseline_union","candidate_union","common_contribution","baseline_exact_white","candidate_magenta_like","white_to_chromatic","white_to_black","white_to_unobserved","common_rgb_changed","common_max_rgb_error_gt32"];
 for(const v of views){
  fail(Array.isArray(v.comparisons)&&v.comparisons.length===5,"pair count");
  for(let j=0;j<5;j++){
   const r=v.comparisons[j];
   fail(r.first===pairs[j][0]&&r.second===pairs[j][1],"pair order");
   fail(countFields.every(k=>int(r[k],max))&&int(r.background_dependent_positions_sum,2*max)&&int(r.common_max_rgb_error_sum,255*max),"count domain");
   fail(r.common_contribution<=Math.min(r.baseline_union,r.candidate_union)&&r.baseline_union+r.candidate_union-r.common_contribution<=max&&r.baseline_exact_white<=r.baseline_union&&r.candidate_magenta_like<=r.candidate_union,"coverage bounds");
   fail(r.mask_equal===(r.common_contribution===r.baseline_union&&r.common_contribution===r.candidate_union),"mask equality");
   fail(r.white_to_chromatic+r.white_to_black+r.white_to_unobserved<=r.baseline_exact_white&&r.white_to_chromatic+r.white_to_black<=r.common_contribution&&r.white_to_unobserved<=r.baseline_union-r.common_contribution,"white partition bounds");
   fail(r.common_max_rgb_error_gt32<=r.common_rgb_changed&&r.common_rgb_changed<=r.common_contribution&&r.common_rgb_changed<=r.common_max_rgb_error_sum&&r.common_max_rgb_error_sum<=255*r.common_rgb_changed,"RGB bounds");
   fail(r.classification===classify(r),"classification");
  }
  const [an,as,ns,ss,asn]=v.comparisons;
  fail(an.baseline_union===as.baseline_union&&as.baseline_union===asn.baseline_union&&an.candidate_union===ns.baseline_union&&as.candidate_union===ss.baseline_union&&ns.candidate_union===ss.candidate_union&&ss.candidate_union===asn.candidate_union,"cross-pair coverage identity");
  fail(an.baseline_exact_white===as.baseline_exact_white&&as.baseline_exact_white===asn.baseline_exact_white&&ns.candidate_magenta_like===ss.candidate_magenta_like&&ss.candidate_magenta_like===asn.candidate_magenta_like,"cross-pair color identity");
  const t=v.interaction;
  fail(int(t.common_four_arm_contribution_positions,max)&&int(t.nonzero_interaction_positions,max)&&int(t.max_channel_absolute_interaction_sum,510*max)&&t.nonzero_interaction_positions<=t.common_four_arm_contribution_positions&&t.common_four_arm_contribution_positions<=Math.min(...v.comparisons.map(r=>r.common_contribution))&&t.nonzero_interaction_positions<=t.max_channel_absolute_interaction_sum&&t.max_channel_absolute_interaction_sum<=510*t.nonzero_interaction_positions,"interaction bounds");
 }
 for(const x of c.cases){
  const visible=x.views.every(v=>v.comparisons.every(r=>r.baseline_union>0&&r.candidate_union>0));
  const noMagenta=x.views.every(v=>v.comparisons.filter(r=>["S","SN"].includes(r.second)).every(r=>r.candidate_magenta_like===0));
  fail(x.all_arms_visible_in_both_views===visible&&x.candidate_no_magenta===noMagenta,"case flags");
 }
 fail(c.all_arms_visible_cases===c.cases.filter(x=>x.all_arms_visible_in_both_views).length&&c.candidate_no_magenta_cases===c.cases.filter(x=>x.candidate_no_magenta).length,"case totals");
 fail(Array.isArray(c.pairs)&&c.pairs.length===5,"total pairs");
 const sum=(rows,k)=>rows.reduce((n,r)=>n+r[k],0);
 for(let j=0;j<5;j++){
  const t=c.pairs[j],rows=views.map(v=>v.comparisons[j]),accepted=rows.filter(r=>r.classification==="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION");
  const counts={};for(const r of rows)counts[r.classification]=(counts[r.classification]||0)+1;
  fail(t.first===pairs[j][0]&&t.second===pairs[j][1],"total pair order");
  fail(t.classification_view_counts&&Object.keys(t.classification_view_counts).length===Object.keys(counts).length&&Object.entries(counts).every(([k,n])=>t.classification_view_counts[k]===n),"classification totals");
  fail(t.mask_equal_views===rows.filter(r=>r.mask_equal).length&&t.white_to_chromatic_positions_observed===sum(rows,"white_to_chromatic")&&t.conservative_white_to_chromatic_positions===sum(accepted,"white_to_chromatic")&&t.conservative_white_to_chromatic_views===accepted.length&&t.white_to_unobserved_positions===sum(rows,"white_to_unobserved")&&t.common_rgb_changed_positions===sum(rows,"common_rgb_changed")&&t.candidate_magenta_like_positions===sum(rows,"candidate_magenta_like"),"pair totals");
 }
 fail(c.interaction_common_positions===sum(views.map(v=>v.interaction),"common_four_arm_contribution_positions")&&c.interaction_nonzero_positions===sum(views.map(v=>v.interaction),"nonzero_interaction_positions"),"interaction totals");
 return {status:"PASS_AGGREGATE_ONLY",run_id:runId,cases:4,views:8,comparisons:40,original_game_repair_verified:false};
}
function fixture(){
 const pairs=[["A","N"],["A","S"],["N","SN"],["S","SN"],["A","SN"]];
 const cases=Array.from({length:4},(_,case_index)=>({case_index,all_arms_visible_in_both_views:true,candidate_no_magenta:true,views:[0,1].map(view=>({view,comparisons:pairs.map(([first,second],i)=>({first,second,classification:i===0?"NO_OBSERVED_RGB_CHANGE":i===3?"RGB_CHANGE_WITHOUT_WHITE_TO_CHROMATIC_EVIDENCE":"WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION",baseline_union:10,candidate_union:10,common_contribution:10,mask_equal:true,baseline_exact_white:i===3?0:10,candidate_magenta_like:0,white_to_chromatic:[1,2,4].includes(i)?10:0,white_to_black:0,white_to_unobserved:0,common_rgb_changed:i===0?0:10,common_max_rgb_error_sum:i===0?0:1000,common_max_rgb_error_gt32:i===0?0:10,background_dependent_positions_sum:0})),interaction:{common_four_arm_contribution_positions:10,nonzero_interaction_positions:10,max_channel_absolute_interaction_sum:1000}}))}));
 const totals=pairs.map(([first,second],i)=>({first,second,classification_view_counts:{[cases[0].views[0].comparisons[i].classification]:8},mask_equal_views:8,white_to_chromatic_positions_observed:[1,2,4].includes(i)?80:0,conservative_white_to_chromatic_positions:[1,2,4].includes(i)?80:0,conservative_white_to_chromatic_views:[1,2,4].includes(i)?8:0,white_to_unobserved_positions:0,common_rgb_changed_positions:i===0?0:80,candidate_magenta_like_positions:0}));
 return {status:"OBSERVED_FOUR_CASE_FACTORIAL_COLOR_CONTRIBUTION_CENSUS",run_id:"fixture-1",case_count:4,views:8,private_frames:448,actual_scene_loads:28,actual_exposed_slots_exact:252,exact_repeat_rollback:true,all_arms_visible_cases:4,candidate_no_magenta_cases:4,pairs:totals,interaction_common_positions:80,interaction_nonzero_positions:80,cases,authored_guest_control_admitted:true,depth_fragment_coverage_verified:false,original_pc_pixel_parity:false,original_lighting_verified:false,game_runtime:false,physical_phone:false,white_mesh_repair_verified:false,XAPK:false};
}
function selfTest(){
 let valid=audit(fixture(),"fixture-1");
 const mutations=[x=>x.run_id="wrong",x=>x.white_mesh_repair_verified=true,x=>x.cases.pop(),x=>x.private_frames=447,x=>x.cases[0].views[0].comparisons[4].second="N",x=>x.cases[0].views[0].comparisons[1].mask_equal=false,x=>x.cases[0].views[0].comparisons[1].white_to_chromatic=11,x=>x.cases[0].views[0].comparisons[1].candidate_magenta_like=1,x=>x.cases[0].views[0].comparisons[1].classification="NO_OBSERVED_RGB_CHANGE",x=>x.cases[0].views[0].comparisons[1].common_max_rgb_error_sum=3000,x=>x.cases[0].views[0].interaction.nonzero_interaction_positions=11,x=>x.pairs[4].conservative_white_to_chromatic_positions=81,x=>x.interaction_nonzero_positions=81,x=>x.cases[0].all_arms_visible_in_both_views=false,x=>x.cases[0].views[0].comparisons[4].baseline_union=11];
 let rejected=0;for(const m of mutations){let x=fixture();m(x);try{audit(x,"fixture-1")}catch(e){rejected++}}
 if(rejected!==mutations.length)throw Error("negative fixture not rejected");
 return {valid,negative_rejected:rejected,negative_total:mutations.length};
}
function auditReceipts(c,rs){
 const need=(v,k)=>{if(!v)throw Error(k)};
 const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const names=["A","N","A_normal_rollback","S","SN","S_normal_rollback","A_final_rollback"];
 const flags=["game_runtime","physical_phone","white_mesh_repair_verified","original_lighting_verified","actual_engine_selected_module_pairs_verified","original_payload_exported","production_modified","XAPK"];
 const kPairs=[["baseline_union","baseline_union"],["candidate_union","candidate_union"],["common_contribution","union_intersection"],["mask_equal","dual_background_union_mask_equal"],["white_to_chromatic","baseline_white_to_candidate_chromatic_same_pixel"],["white_to_black","baseline_white_to_candidate_black_same_pixel"],["white_to_unobserved","baseline_white_to_candidate_unobserved"]];
 need(Array.isArray(rs)&&rs.length===4,"four individual receipts");
 for(let i=0;i<4;i++){
  let r=rs[i],x=c.cases[i],p=r.guest_progress;
  need(r.case_index===i&&r.status==="OBSERVED_SEVEN_ARM_ASTC_SHADER_ANDROID_VULKAN_RASTER"&&r.phase==="complete"&&flags.every(k=>r[k]===false),"case receipt status/scope");
  need(r.backend==="Vulkan"&&r.device_family==="lavapipe"&&r.guest_api===30&&r.private_frames===112&&r.actual_scene_loads===7&&r.actual_exposed_slots_exact===63&&r.native_bound_arms===2,"case guest identity/counts");
  need(["exact_repeat_rollback","all_bindings_stable","transport_clean_exit","transport_eight_input_byte_comparisons","transport_raster_pulled"].every(k=>r[k]===true),"case transport and rollback");
  need(p.status==="OBSERVED"&&p.phase==="complete"&&equal(p.arms.map(a=>a.name),names),"case arm order/status");
  need(p.arms.every((a,j)=>a.captured_frames===16&&a.exposed_slot_rows===9&&a.uv_exact===9&&a.nonnull_exact+a.null_exact===9&&a.nonnull_exact>=1&&a.nonnull_exact<=8&&a.nonnull_exact===a.texture_partition&&a.nonnull_exact===a.texture_shapes_exact&&a.bundle_sha_exact&&a.bindings_stable&&a.scene_loaded&&a.scene_unloaded&&a.scene_active_exact&&a.native_bump_exact===[1,4].includes(j)&&a.bump_native_expected===[1,4].includes(j)&&a.bump_sampler_exact===[1,4].includes(j)),"arm evidence");
  need(r.android_runtime_draw_verified===x.all_arms_visible_in_both_views&&r.candidate_no_magenta===x.candidate_no_magenta&&r.views.length===2,"case flags");
  for(let j=0;j<2;j++){
   let v=r.views[j],s=x.views[j];
   need(v.view===j&&s.view===j&&v.comparisons.length===4,"view identity");
   for(let k=0;k<4;k++){
    let a=v.comparisons[k],b=s.comparisons[k],z=a.coverage;
    need(a.first===b.first&&a.second===b.second&&kPairs.every(([f,g])=>b[f]===z[g]),"pair coverage replay");
    need(b.common_rgb_changed===a.common_covered_rgb_changed&&b.common_max_rgb_error_sum===a.common_covered_max_rgb_error_sum&&b.common_max_rgb_error_gt32===a.common_covered_max_rgb_error_gt32&&b.background_dependent_positions_sum===z.baseline_background_dependent_union+z.candidate_background_dependent_union,"pair RGB replay");
    need(b.baseline_exact_white===v.metrics[a.first].exact_white&&b.candidate_magenta_like===v.metrics[a.second].magenta_like,"pair metrics replay");
   }
   // Combined A->SN is measured separately from private frames by the producer.
   // Do not fabricate it from the four historical pairs.
   const d=s.comparisons[4];
   need(d.baseline_exact_white===v.metrics.A.exact_white&&d.candidate_magenta_like===v.metrics.SN.magenta_like,"direct A-SN endpoint metrics");
   need(["common_four_arm_contribution_positions","nonzero_interaction_positions","max_channel_absolute_interaction_sum"].every(k=>s.interaction[k]===v.interaction[k]),"interaction replay");
  }
 }
 return {status:"PASS_CASE_RECEIPT_REPLAY_ONLY",cases:4,views:8,replayed_pair_comparisons:32,direct_combined_pairs_separately_measured_not_raw_reverified:8,run_binding_requires_official_log_and_artifact:true};
}
try {
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==="--self-test")console.log(JSON.stringify(selfTest()));
 else if(args.length===2||args.length===6){const census=JSON.parse(readFileSync(args[1],"utf8"));const result=audit(census,args[0]);if(args.length===6)result.case_receipts=auditReceipts(census,args.slice(2).map(p=>JSON.parse(readFileSync(p,"utf8"))));console.log(JSON.stringify(result));}
 else throw Error("usage: node audit_wm_factorial_color_census.mjs RUN-ATTEMPT CENSUS.json [CASE0.json CASE1.json CASE2.json CASE3.json] | --self-test");
} catch(e){console.error("INCONCLUSIVE: "+e.message);process.exitCode=2;}
