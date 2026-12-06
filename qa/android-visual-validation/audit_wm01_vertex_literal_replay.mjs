// Aggregate-only verifier; authenticate official run, head, log and artifact separately.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const need=(v,m)=>{if(!v)throw Error(m);};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const N=384, candidates=["constructor_candidate","other_literal_candidate"];
const labels=["baseline","fragment_only","full",...candidates,"baseline_rollback","full_repeat","constructor_repeat","other_literal_repeat"];
function priorGate(s,f){
 need(s.status==="OBSERVED_VERTEX_SINGLETON_ANDROID"&&s.conditional_vertex_contrasts_admitted===true,"prior singleton");
 const q=s.perturbation;
 need(q.pixels_per_arm===N&&q.baseline_rollback_exact===true&&q.full_repeat_exact===true&&[q.rows.baseline.finite_nonblack,q.rows.fragment_only.finite_nonblack,q.rows.add_v0.finite_nonblack].join()==="0,4,192","prior anchors");
 need(f.status==="OBSERVED_VERTEX_FIELD_PROVIDERS"&&f.exact_field_definitions===4&&f.actual_numeric_values_verified===false&&f.runtime_field_write_order_verified===false,"prior fields");
 const v=f.vertex_provider_rows.filter(x=>x.ordinal===2);
 need(v.length===1&&v[0].operand_kind==="direct_this_field","ordinal2");
 const d=v[0].exact_field;
 need(d.definition_count===1&&d.field_type==="float"&&d.store_sites===4&&d.finite_literal_stores===2&&d.distinct_finite_literal_values===2&&d.constructor_stores===1&&d.metadata_serialization_candidate===true,"writer boundary");
}
function auditLiteral(o,s,f){
 priorGate(s,f);
 need(o.status==="OBSERVED_VERTEX_LITERAL_REPLAY_ANDROID"&&o.singleton_count_reproduced===true&&o.literal_candidate_contrasts_admitted===true&&o.exact_original_il_literal_candidates_replayed===2,"admission");
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clear_control_exact","custom_cube_positive_control_exact","perturb_restore_exact","global_restore_exact","numeric_restore_exact","numeric_readback_exact_all_arms","source_uint_structural_candidate_admitted"])need(o[k]===true,k);
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_runtime_field_value_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])need(o[k]===false,k);
 need(o.perturb_source_names===40&&o.candidate_native_uploads_exact===5&&o.candidate_native_slices_exact===24&&o.source_stage_member_candidates.vertex===15&&o.source_stage_member_candidates.fragment===30,"input population");
 const q=o.perturbation,r=q.rows;
 need(q.pixels_per_arm===N&&q.baseline_rollback_exact===true&&q.full_repeat_exact===true&&q.constructor_repeat_exact===true&&q.other_literal_repeat_exact===true&&Object.keys(r).length===labels.length,"repeat gates");
 for(const l of labels){
   const x=r[l];need(x&&x.finite===N&&x.dual_clear_independent===N&&x.repeat_exact===true,l+" finite/repeat");
   const c=x.finite_nonblack;need(Number.isInteger(c)&&c>=0&&c<=N&&x.finite_changed_from_baseline===c&&x.new_finite_nonblack===c,l+" baseline accounting");
 }
 const n=l=>r[l].finite_nonblack;
 need(n("baseline")===0&&n("fragment_only")===4&&n("full")===192&&eq(r.baseline,r.baseline_rollback)&&eq(r.full,r.full_repeat)&&eq(r.constructor_candidate,r.constructor_repeat)&&eq(r.other_literal_candidate,r.other_literal_repeat),"anchors/replay");
 const bounds=(a,b)=>[Math.abs(n(a)-n(b)),Math.min(N,n(a)+n(b))];
 const check=(v,a,b)=>{const [lo,hi]=bounds(a,b);need(v&&Number.isInteger(v.finite_changed)&&v.finite_changed>=lo&&v.finite_changed<=hi&&typeof v.exact_all_bytes==="boolean","RGB distance bound");need(!v.exact_all_bytes||(v.finite_changed===0&&eq(r[a],r[b])),"byte equality contradiction");return v.finite_changed;};
 let [lo,hi]=bounds("fragment_only","full"),[cl,ch]=bounds(...candidates);
 const results=[];
 need(q.literal_candidate_comparisons.length===2,"candidate census");
 for(let i=0;i<2;i++){
   const a=q.literal_candidate_comparisons[i],c=candidates[i];need(a.candidate===c,"candidate order");
   const df=check(a.vs_fragment,c,"fragment_only"),ds=check(a.vs_synthetic,c,"full");
   lo=Math.max(lo,Math.abs(df-ds));hi=Math.min(hi,df+ds);
   results.push({candidate:c,nonblack:n(c),rgb_changed_vs_fragment:df,rgb_changed_vs_synthetic:ds,exact_fragment:a.vs_fragment.exact_all_bytes,exact_synthetic:a.vs_synthetic.exact_all_bytes,recovers_synthetic_count:n(c)===192});
 }
 need(lo<=hi,"anchor triangle contradiction");
 const [a,b]=results;
 for(const k of ["rgb_changed_vs_fragment","rgb_changed_vs_synthetic"]){cl=Math.max(cl,Math.abs(a[k]-b[k]));ch=Math.min(ch,a[k]+b[k]);}
 need(cl<=ch,"candidate triangle contradiction");
 for(const k of ["literal_only","saved_colors_only","combined"]){const x=o.numeric_candidate_contrasts[k];need(x.finite_both_pixels===1536&&x.finite_changed_pixels===0&&x.new_finite_nonblack_pixels===0,"previous candidate contrast");}
 return {classification:"CONDITIONAL_ORIGINAL_IL_LITERAL_CONTRAST_ONLY",fragment_full_rgb_distance_bounds:[lo,hi],candidate_pair_rgb_distance_bounds:[cl,ch],candidates:results,original_runtime_value_verified:false,game_repair_verified:false};
}
function fixture(s,rule){
 const o={...s,status:"OBSERVED_VERTEX_LITERAL_REPLAY_ANDROID",singleton_count_reproduced:true,literal_candidate_contrasts_admitted:true,exact_original_il_literal_candidates_replayed:2,original_runtime_field_value_verified:false};
 const masks=[0,30,31,63,95,0,31,63,95];
 const imgs=Object.fromEntries(labels.map((l,i)=>[l,Array.from({length:N},(_,p)=>rule(masks[i],p))]));
 const contrast=(a,b)=>{const n=imgs[a].filter((x,i)=>x!==imgs[b][i]).length;return {finite_changed:n,exact_all_bytes:n===0};};
 const rows=Object.fromEntries(labels.map(l=>{const n=imgs[l].filter(x=>x!==0).length;return [l,{finite:N,finite_nonblack:n,dual_clear_independent:N,repeat_exact:true,finite_changed_from_baseline:n,new_finite_nonblack:n}];}));
 o.perturbation={rows,pixels_per_arm:N,baseline_rollback_exact:true,full_repeat_exact:true,constructor_repeat_exact:true,other_literal_repeat_exact:true,literal_candidate_comparisons:candidates.map(c=>({candidate:c,vs_fragment:contrast(c,"fragment_only"),vs_synthetic:contrast(c,"full")}))};return o;
}
function selfTest(s,f){
 let pass=0;const ck=(v,m)=>{need(v,m);pass++};
 const base=fixture(s,(m,i)=>!m?0:m===30||m===95?Number(i<4):Number(i<192)),a=auditLiteral(base,s,f);
 ck(a.candidates[0].exact_synthetic&&a.candidates[1].exact_fragment,"different outcomes");
 ck(eq(a.fragment_full_rgb_distance_bounds,[188,188])&&eq(a.candidate_pair_rgb_distance_bounds,[188,188]),"tight bounds");
 const shift=fixture(s,(m,i)=>!m?0:m===30?Number(i<4):m===63?Number(i>=192):Number(i<192));
 const b=auditLiteral(shift,s,f);ck(b.candidates[0].recovers_synthetic_count&&!b.candidates[0].exact_synthetic,"count not image");
 const alpha=JSON.parse(JSON.stringify(base));alpha.perturbation.literal_candidate_comparisons[0].vs_synthetic.exact_all_bytes=false;ck(!auditLiteral(alpha,s,f).candidates[0].exact_synthetic,"RGB equality not byte identity");
 for(const mutate of [
  o=>o.original_runtime_field_value_verified=true,o=>o.exact_original_il_literal_candidates_replayed=1,o=>o.literal_candidate_contrasts_admitted=false,
  o=>o.perturbation.rows.constructor_candidate.finite=383,o=>o.perturbation.rows.full.finite_nonblack=191,o=>o.perturbation.constructor_repeat_exact=false,
  o=>o.perturbation.rows.other_literal_candidate.new_finite_nonblack=0,o=>delete o.perturbation.rows.other_literal_repeat,
  o=>o.perturbation.literal_candidate_comparisons[0].candidate="other_literal_candidate",
  o=>o.perturbation.literal_candidate_comparisons[0].vs_fragment.finite_changed=385,
  o=>o.perturbation.literal_candidate_comparisons[0].vs_fragment.exact_all_bytes=true,
  o=>o.perturbation.literal_candidate_comparisons[0].vs_fragment.finite_changed=0,
  o=>o.numeric_candidate_contrasts.combined.finite_changed_pixels=1
 ]){const v=JSON.parse(JSON.stringify(base));mutate(v);let refused=false;try{auditLiteral(v,s,f)}catch{refused=true}ck(refused,"negative control");}
 return pass;
}
export {auditLiteral,selfTest};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const load=p=>{const x=JSON.parse(readFileSync(p,"utf8"));return x.observation??x;};
 const [a,b,c]=process.argv.slice(2);need(a&&b&&c,"expected actual (or --self-test), singleton, fields");
 console.log(JSON.stringify(a==="--self-test"?{source_free_controls:selfTest(load(b),load(c))}:auditLiteral(load(a),load(b),load(c)),null,2));
}
