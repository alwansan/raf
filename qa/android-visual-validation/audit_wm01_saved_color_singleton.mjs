// Safe aggregate guard for exact constructor + saved RGBA ordinals 3 and 4.
// Reproduces prior joint anchors; never interprets saved vectors as original runtime outputs.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const N=384, ord=[3,4];
const labels=["baseline","constructor_only","saved_3_only","saved_4_only","saved_pair_only","constructor_saved_3","constructor_saved_4","constructor_saved_pair","constructor_synthetic_fragment","baseline_rollback","constructor_saved_3_repeat","constructor_saved_4_repeat","constructor_saved_pair_repeat"];
const need=(v,m)=>{if(!v)throw Error(m);};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function auditSaved(o,p,f){
 need(p.status==="OBSERVED_SOURCE_CANDIDATE_JOINT_ANDROID"&&p.source_candidate_joint_contrasts_admitted===true&&p.source_only_explicit_candidate_nonblack===true,"prior joint");
 const prev=p.perturbation.rows;
 need([prev.baseline,prev.constructor_only,prev.saved_rgba_only,prev.constructor_saved_rgba,prev.constructor_synthetic_fragment].map(x=>x.finite_nonblack).join()==="0,0,0,192,192","prior anchors");
 need(f.status==="OBSERVED_COLOR_PROVIDER_FORMULA"&&f.ordinal===4&&f.formula.exact_provider_and_argument_expression===true&&f.original_runtime_numeric_value_verified===false,"formula anchor");
 need(o.status==="OBSERVED_SAVED_COLOR_SINGLETON_ANDROID"&&o.source_candidate_reference_reproduced===true&&o.saved_color_singleton_contrasts_admitted===true&&o.exact_original_il_literal_candidates_replayed===1&&o.saved_rgba_candidates_replayed===2,"admission");
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clear_control_exact","custom_cube_positive_control_exact","perturb_restore_exact","global_restore_exact","numeric_restore_exact","numeric_readback_exact_all_arms","source_uint_structural_candidate_admitted"])need(o[k]===true,k);
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_runtime_field_value_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])need(o[k]===false,k);
 need(o.perturb_source_names===40&&o.candidate_native_uploads_exact===5&&o.candidate_native_slices_exact===24&&o.source_stage_member_candidates.vertex===15&&o.source_stage_member_candidates.fragment===30,"input census");
 const q=o.perturbation,r=q.rows,rep=q.constructor_candidate_repeats;
 need(q.pixels_per_arm===N&&q.baseline_rollback_exact===true&&Object.keys(rep).sort().join()==="3,4,pair"&&Object.values(rep).every(x=>x===true)&&Object.keys(r).length===labels.length,"repeats");
 for(const l of labels){const x=r[l];need(x&&x.finite===N&&x.dual_clear_independent===N&&x.repeat_exact===true,l+" finite/repeat");const c=x.finite_nonblack;need(Number.isInteger(c)&&c>=0&&c<=N&&x.finite_changed_from_baseline===c&&x.new_finite_nonblack===c,l+" baseline accounting");}
 const n=l=>r[l].finite_nonblack;
 need(["baseline","constructor_only","saved_pair_only","constructor_saved_pair","constructor_synthetic_fragment"].map(n).join()==="0,0,0,192,192","reference counts");
 for(const [a,b] of [["baseline","baseline_rollback"],...["3","4","pair"].map(x=>["constructor_saved_"+x,"constructor_saved_"+x+"_repeat"])])need(eq(r[a],r[b]),"exact repeat accounting");
 const bounds=(a,b)=>[Math.abs(n(a)-n(b)),Math.min(N,n(a)+n(b))];
 const check=(v,a,b)=>{const [lo,hi]=bounds(a,b);need(v&&Number.isInteger(v.finite_changed)&&v.finite_changed>=lo&&v.finite_changed<=hi&&typeof v.exact_all_bytes==="boolean","RGB bounds");need(!v.exact_all_bytes||(v.finite_changed===0&&eq(r[a],r[b])),"byte equality contradiction");return v.finite_changed;};
 const results=[];need(q.saved_color_comparisons.length===2,"comparison count");
 for(let i=0;i<2;i++){const k=ord[i],z=q.saved_color_comparisons[i],a="saved_"+k+"_only",c="constructor_saved_"+k;need(z.ordinal===k,"ordinal");
  const da=check(z.alone_vs_baseline,a,"baseline"),dc=check(z.with_constructor_vs_constructor_only,c,"constructor_only"),dp=check(z.with_constructor_vs_pair,c,"constructor_saved_pair");
  need(Math.abs(dc-dp)<=192&&dc+dp>=192,"constructor/pair triangle");
  results.push({ordinal:k,alone_nonblack:da,with_constructor_nonblack:dc,changed_vs_pair:dp,exact_pair:z.with_constructor_vs_pair.exact_all_bytes,alone_exact_baseline:z.alone_vs_baseline.exact_all_bytes});
 }
 const sufficient=results.filter(x=>x.with_constructor_nonblack===192).map(x=>x.ordinal);
 need(eq(o.conditional_coverage_sufficient_saved_ordinals,sufficient),"sufficiency census");
 const [a,b]=results;let [lo,hi]=bounds("constructor_saved_3","constructor_saved_4");
 for(const k of ["with_constructor_nonblack","changed_vs_pair"]){lo=Math.max(lo,Math.abs(a[k]-b[k]));hi=Math.min(hi,a[k]+b[k]);}
 need(lo<=hi,"singleton pair triangle");
 for(const k of ["literal_only","saved_colors_only","combined"]){const x=o.numeric_candidate_contrasts[k];need(x.finite_both_pixels===1536&&x.finite_changed_pixels===0&&x.new_finite_nonblack_pixels===0,"prior numeric contrasts");}
 return {classification:"CONDITIONAL_SAVED_RGBA_SINGLETON_ONLY",results,coverage_sufficient_ordinals:sufficient,singleton_rgb_distance_bounds:[lo,hi],ordinal4_formula_available:true,original_runtime_value_verified:false,game_repair_verified:false};
}
function fixture(p,rule){
 const o={...p,status:"OBSERVED_SAVED_COLOR_SINGLETON_ANDROID",saved_color_singleton_contrasts_admitted:true,exact_original_il_literal_candidates_replayed:1};
 const masks=[0,33,64,128,192,97,161,225,63,0,97,161,225];
 const imgs=Object.fromEntries(labels.map((l,i)=>[l,Array.from({length:N},(_,j)=>rule(masks[i],j))]));
 const contrast=(a,b)=>{const n=imgs[a].filter((x,i)=>x!==imgs[b][i]).length;return {finite_changed:n,exact_all_bytes:n===0};};
 const rows=Object.fromEntries(labels.map(l=>{const n=imgs[l].filter(x=>x!==0).length;return [l,{finite:N,finite_nonblack:n,dual_clear_independent:N,repeat_exact:true,finite_changed_from_baseline:n,new_finite_nonblack:n}];}));
 o.conditional_coverage_sufficient_saved_ordinals=ord.filter(n=>rows["constructor_saved_"+n].finite_nonblack===192);
 o.perturbation={rows,pixels_per_arm:N,baseline_rollback_exact:true,constructor_candidate_repeats:{"3":true,"4":true,pair:true},saved_color_comparisons:ord.map(n=>({ordinal:n,alone_vs_baseline:contrast("baseline","saved_"+n+"_only"),with_constructor_vs_constructor_only:contrast("constructor_only","constructor_saved_"+n),with_constructor_vs_pair:contrast("constructor_saved_pair","constructor_saved_"+n)}))};return o;
}
function selfTest(p,f){
 let pass=0;const ck=(v,m)=>{need(v,m);pass++};
 const base=fixture(p,(m,i)=>[63,161,225].includes(m)?Number(i<192):0);
 const a=auditSaved(base,p,f);ck(eq(a.coverage_sufficient_ordinals,[4])&&a.results[1].exact_pair,"one sufficient");
 ck(eq(a.singleton_rgb_distance_bounds,[192,192]),"tight RGB bound");
 const synergy=fixture(p,(m,i)=>[63,225].includes(m)?Number(i<192):0);ck(auditSaved(synergy,p,f).coverage_sufficient_ordinals.length===0,"pair-only positive");
 const shift=fixture(p,(m,i)=>m===161?Number(i>=192):[63,225].includes(m)?Number(i<192):0);
 ck(auditSaved(shift,p,f).results[1].with_constructor_nonblack===192&&!auditSaved(shift,p,f).results[1].exact_pair,"count not image");
 const both=fixture(p,(m,i)=>[63,97,161,225].includes(m)?Number(i<192):0);ck(eq(auditSaved(both,p,f).coverage_sufficient_ordinals,[3,4]),"both sufficient");
 const alpha=JSON.parse(JSON.stringify(base));alpha.perturbation.saved_color_comparisons[1].with_constructor_vs_pair.exact_all_bytes=false;ck(!auditSaved(alpha,p,f).results[1].exact_pair,"zero RGB not bytes");
 for(const mutate of [o=>o.original_runtime_field_value_verified=true,o=>o.exact_original_il_literal_candidates_replayed=4,o=>o.saved_color_singleton_contrasts_admitted=false,o=>o.conditional_coverage_sufficient_saved_ordinals=[3],o=>o.perturbation.constructor_candidate_repeats["4"]=false,o=>o.perturbation.rows.constructor_saved_pair.finite_nonblack=191,o=>o.perturbation.rows.saved_3_only.finite=383,o=>delete o.perturbation.rows.saved_4_only,o=>o.perturbation.saved_color_comparisons[0].ordinal=4,o=>o.perturbation.saved_color_comparisons[0].with_constructor_vs_pair.exact_all_bytes=true,o=>o.perturbation.saved_color_comparisons[1].with_constructor_vs_pair.finite_changed=385,o=>o.numeric_candidate_contrasts.combined.finite_changed_pixels=1]){
  const v=JSON.parse(JSON.stringify(base));mutate(v);let refused=false;try{auditSaved(v,p,f)}catch{refused=true}ck(refused,"negative control");
 }
 return pass;
}
export {auditSaved,selfTest};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const load=p=>{const x=JSON.parse(readFileSync(p,"utf8"));return x.observation??x;};
 const [a,b,c]=process.argv.slice(2);need(a&&b&&c,"expected actual (or --self-test), prior joint, formula");
 console.log(JSON.stringify(a==="--self-test"?{source_free_controls:selfTest(load(b),load(c))}:auditSaved(load(a),load(b),load(c)),null,2));
}
