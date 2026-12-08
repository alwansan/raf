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
try {
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==="--self-test")console.log(JSON.stringify(selfTest()));
 else if(args.length===2)console.log(JSON.stringify(audit(JSON.parse(readFileSync(args[1],"utf8")),args[0])));
 else throw Error("usage: node audit_wm_factorial_color_census.mjs RUN-ATTEMPT CENSUS.json | --self-test");
} catch(e){console.error("INCONCLUSIVE: "+e.message);process.exitCode=2;}
