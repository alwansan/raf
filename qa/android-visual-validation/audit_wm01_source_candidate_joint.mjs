// Independent aggregate-only guard for the eight-arm source-candidate factorial.
// No pixel retrieval, no assumption of original engine values or gameplay equivalence.
// Authenticate run/job/head, log/receipt equality and artifact separately.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const N=384;
const labels=["baseline","constructor_only","exact_literals_only","saved_rgba_only","exact_fragment_both","constructor_literals","constructor_saved_rgba","constructor_exact_both","fragment_only","constructor_synthetic_fragment","baseline_rollback","constructor_exact_repeat","constructor_synthetic_repeat"];
const targets=["exact_fragment_both","constructor_literals","constructor_saved_rgba","constructor_exact_both"];
const anchors=["baseline","constructor_only","constructor_synthetic_fragment"];
const need=(v,m)=>{if(!v)throw Error(m);};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function auditJoint(o,p){
 need(p.status==="OBSERVED_VERTEX_LITERAL_REPLAY_ANDROID"&&p.literal_candidate_contrasts_admitted===true&&p.exact_original_il_literal_candidates_replayed===2&&p.original_runtime_field_value_verified===false,"prior literal replay");
 const old=p.perturbation;
 need(old.pixels_per_arm===N&&old.baseline_rollback_exact===true&&old.constructor_repeat_exact===true&&[old.rows.baseline.finite_nonblack,old.rows.fragment_only.finite_nonblack,old.rows.constructor_candidate.finite_nonblack].join()==="0,4,192","prior anchors");
 need(o.status==="OBSERVED_SOURCE_CANDIDATE_JOINT_ANDROID"&&o.source_candidate_reference_reproduced===true&&o.source_candidate_joint_contrasts_admitted===true&&o.exact_original_il_literal_candidates_replayed===4&&o.saved_rgba_candidates_replayed===2,"joint admission");
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clear_control_exact","custom_cube_positive_control_exact","perturb_restore_exact","global_restore_exact","numeric_restore_exact","numeric_readback_exact_all_arms","source_uint_structural_candidate_admitted"])need(o[k]===true,k);
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_runtime_field_value_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])need(o[k]===false,k);
 need(o.perturb_source_names===40&&o.candidate_native_uploads_exact===5&&o.candidate_native_slices_exact===24&&o.source_stage_member_candidates.vertex===15&&o.source_stage_member_candidates.fragment===30,"input census");
 const q=o.perturbation,r=q.rows;
 need(q.pixels_per_arm===N&&q.baseline_rollback_exact===true&&q.constructor_exact_repeat===true&&q.constructor_synthetic_repeat===true&&Object.keys(r).length===labels.length,"repeat gates");
 for(const l of labels){const x=r[l];need(x&&x.finite===N&&x.dual_clear_independent===N&&x.repeat_exact===true,l+" finite/repeat");const c=x.finite_nonblack;need(Number.isInteger(c)&&c>=0&&c<=N&&x.finite_changed_from_baseline===c&&x.new_finite_nonblack===c,l+" baseline accounting");}
 const n=l=>r[l].finite_nonblack;
 need(n("baseline")===0&&n("fragment_only")===4&&n("constructor_synthetic_fragment")===192&&eq(r.baseline,r.baseline_rollback)&&eq(r.constructor_exact_both,r.constructor_exact_repeat)&&eq(r.constructor_synthetic_fragment,r.constructor_synthetic_repeat),"count/replay");
 need(o.source_only_explicit_candidate_nonblack===(n("constructor_exact_both")>0),"positive flag");
 const baseBounds=(a,b)=>[Math.abs(n(a)-n(b)),Math.min(N,n(a)+n(b))];
 const check=(v,a,b)=>{const [lo,hi]=baseBounds(a,b);need(v&&Number.isInteger(v.finite_changed)&&v.finite_changed>=lo&&v.finite_changed<=hi&&typeof v.exact_all_bytes==="boolean","RGB bound");need(!v.exact_all_bytes||(v.finite_changed===0&&eq(r[a],r[b])),"byte equality contradiction");return v.finite_changed;};
 const matrix=Object.fromEntries(labels.map(a=>[a,Object.fromEntries(labels.map(b=>[b,a===b?[0,0]:baseBounds(a,b)]))]));
 const set=(a,b,d)=>{matrix[a][b]=[d,d];matrix[b][a]=[d,d];};
 const results=[];
 need(q.source_candidate_comparisons.length===4,"comparison count");
 for(let i=0;i<4;i++){const v=q.source_candidate_comparisons[i],t=targets[i];need(v.candidate===t,"comparison order");const d=[v.vs_baseline,v.vs_constructor_only,v.vs_synthetic_fragment];d.forEach((x,j)=>set(t,anchors[j],check(x,t,anchors[j])));results.push({candidate:t,nonblack:n(t),changed_vs_constructor:d[1].finite_changed,changed_vs_synthetic:d[2].finite_changed,exact_synthetic:d[2].exact_all_bytes});}
 for(const [a,b] of [["baseline","baseline_rollback"],["constructor_exact_both","constructor_exact_repeat"],["constructor_synthetic_fragment","constructor_synthetic_repeat"]])set(a,b,0);
 // Iterated triangle tightening: conservative necessary RGB metric bounds,
 // never equality of images from a zero RGB distance alone.
 for(let pass=0;pass<labels.length;pass++){
  let changed=false;
  for(const a of labels)for(const b of labels)for(const c of labels){
   const [l,h]=matrix[a][b],[u,v]=matrix[a][c],[w,z]=matrix[c][b];
   const lo=Math.max(l,u-z,w-v,0),hi=Math.min(h,v+z);
   need(lo<=hi,"triangle contradiction");
   if(lo!==l||hi!==h){matrix[a][b]=matrix[b][a]=[lo,hi];changed=true;}
  }
  if(!changed)break;
 }
 for(const k of ["literal_only","saved_colors_only","combined"]){const x=o.numeric_candidate_contrasts[k];need(x.finite_both_pixels===1536&&x.finite_changed_pixels===0&&x.new_finite_nonblack_pixels===0,"prior numeric contrasts");}
 const factorLabels=["baseline","constructor_only","exact_literals_only","constructor_literals","saved_rgba_only","constructor_saved_rgba","exact_fragment_both","constructor_exact_both"];
 const factorial=factorLabels.map(n);
 const effects=[1,2,4].map((bit,i)=>({factor:["constructor","three_literals","two_saved_rgba"][i],coverage_deltas:factorial.flatMap((c,m)=>m&bit?[]:[factorial[m|bit]-c]),conditional_rgb_bounds:factorLabels.flatMap((l,m)=>m&bit?[]:[{off:l,on:factorLabels[m|bit],bounds:matrix[l][factorLabels[m|bit]]}])}));
 return {classification:"CONDITIONAL_SOURCE_CANDIDATE_JOINT_ONLY",factorial_nonblack:factorial,factor_effects:effects,results,constructor_vs_synthetic_bounds:matrix.constructor_only.constructor_synthetic_fragment,source_candidate_only_positive:o.source_only_explicit_candidate_nonblack,original_runtime_value_verified:false,game_repair_verified:false};
}
function fixture(p,rule){
 const o={...p,status:"OBSERVED_SOURCE_CANDIDATE_JOINT_ANDROID",source_candidate_reference_reproduced:true,source_candidate_joint_contrasts_admitted:true,exact_original_il_literal_candidates_replayed:4,saved_rgba_candidates_replayed:2};
 const masks=[0,33,64,128,192,97,161,225,30,63,0,225,63];
 const imgs=Object.fromEntries(labels.map((l,i)=>[l,Array.from({length:N},(_,j)=>rule(masks[i],j))]));
 const contrast=(a,b)=>{const n=imgs[a].filter((x,i)=>x!==imgs[b][i]).length;return {finite_changed:n,exact_all_bytes:n===0};};
 const rows=Object.fromEntries(labels.map(l=>{const n=imgs[l].filter(x=>x!==0).length;return [l,{finite:N,finite_nonblack:n,dual_clear_independent:N,repeat_exact:true,finite_changed_from_baseline:n,new_finite_nonblack:n}];}));
 o.source_only_explicit_candidate_nonblack=rows.constructor_exact_both.finite_nonblack>0;
 o.perturbation={rows,pixels_per_arm:N,baseline_rollback_exact:true,constructor_exact_repeat:true,constructor_synthetic_repeat:true,source_candidate_comparisons:targets.map(t=>({candidate:t,vs_baseline:contrast("baseline",t),vs_constructor_only:contrast("constructor_only",t),vs_synthetic_fragment:contrast("constructor_synthetic_fragment",t)}))};return o;
}
function selfTest(p){
 let pass=0;const ck=(v,m)=>{need(v,m);pass++};
 const f=fixture(p,(m,i)=>m===30?Number(i<4):m===63||m===225?Number(i<192):0);
 const a=auditJoint(f,p);ck(a.source_candidate_only_positive&&a.results[3].exact_synthetic,"positive joint");ck(a.factor_effects.every(x=>eq(x.coverage_deltas,[0,0,0,192])),"three-factor interaction");
 const neg=fixture(p,(m,i)=>m===30?Number(i<4):m===63?Number(i<192):0);ck(!auditJoint(neg,p).source_candidate_only_positive,"negative valid");
 const shift=fixture(p,(m,i)=>m===30?Number(i<4):m===63?Number(i<192):m===225?Number(i>=192):0);
 ck(auditJoint(shift,p).results[3].nonblack===192&&!auditJoint(shift,p).results[3].exact_synthetic,"same count not image");
 const alpha=JSON.parse(JSON.stringify(f));alpha.perturbation.source_candidate_comparisons[3].vs_synthetic_fragment.exact_all_bytes=false;ck(!auditJoint(alpha,p).results[3].exact_synthetic,"zero RGB not byte proof");
 for(const mutate of [
  o=>o.source_only_explicit_candidate_nonblack=false,o=>o.original_runtime_field_value_verified=true,o=>o.saved_rgba_candidates_replayed=1,
  o=>o.source_candidate_joint_contrasts_admitted=false,o=>o.perturbation.rows.constructor_only.finite=383,
  o=>o.perturbation.rows.constructor_synthetic_fragment.finite_nonblack=191,o=>o.perturbation.constructor_exact_repeat=false,
  o=>delete o.perturbation.rows.saved_rgba_only,o=>o.perturbation.rows.constructor_exact_both.new_finite_nonblack=0,
  o=>o.perturbation.source_candidate_comparisons[0].candidate="constructor_literals",
  o=>o.perturbation.source_candidate_comparisons[3].vs_synthetic_fragment.finite_changed=385,
  o=>o.perturbation.source_candidate_comparisons[0].vs_baseline.finite_changed=1,
  o=>o.perturbation.source_candidate_comparisons[3].vs_constructor_only.exact_all_bytes=true,
  o=>o.numeric_candidate_contrasts.combined.finite_changed_pixels=1
 ]){const v=JSON.parse(JSON.stringify(f));mutate(v);let refused=false;try{auditJoint(v,p)}catch{refused=true}ck(refused,"negative control");}
 return pass;
}
export {auditJoint,selfTest};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const load=p=>{const x=JSON.parse(readFileSync(p,"utf8"));return x.observation??x;};
 const [a,b]=process.argv.slice(2);need(a&&b,"expected actual (or --self-test), prior literal replay");
 console.log(JSON.stringify(a==="--self-test"?{source_free_controls:selfTest(load(b))}:auditJoint(load(a),load(b)),null,2));
}
