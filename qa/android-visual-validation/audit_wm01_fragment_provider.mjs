// Aggregate-only audit. Authenticate run/job/head, official receipt and artifact separately.
// No original values, pixel payload, or game equivalence inferred.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const groups=["fields","methods","literals","other"];
const labels=["baseline","vertex2_only","full",...groups.map(g=>"add_"+g),...groups.map(g=>"drop_"+g),"baseline_rollback","full_repeat"];
const need=(x,m)=>{if(!x)throw Error(m);};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function providerGroups(p){
  need(p.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&p.all_scalar_names_exact_owner_setter===true,"prior provenance");
  const rows=p.provenance.anonymous_rows;
  need(rows.length===33&&new Set(rows.map(x=>x.ordinal)).size===33,"scalar census");
  const out=Object.fromEntries(groups.map(g=>[g,[]]));
  let v=[],shared=[];
  for(const r of rows){
    need(Number.isInteger(r.ordinal)&&r.ordinal>=0&&r.ordinal<40&&[1,3,4].includes(r.dimension),"ordinal/dimension");
    if(r.group==="vertex_only"){need(r.dimension===1,"vertex dimension");v.push(r.ordinal);continue;}
    if(r.group==="shared"){shared.push(r.ordinal);continue;}
    need(r.group==="fragment_only","group");
    const k=Object.keys(r.operand_kinds);
    const g=k.length===1&&k[0]==="direct_this_field"?"fields":k.length===1&&k[0]==="method_result"?"methods":k.length===1&&k[0]==="literal_f32"&&r.unique_finite_f32_literal===true?"literals":"other";
    out[g].push(r.ordinal);
  }
  need(same(v.sort((a,b)=>a-b),[2,6,7,37])&&same(shared,[21]),"prior stage ordinals");
  for(const g of groups)out[g].sort((a,b)=>a-b);
  need(same(groups.map(g=>out[g].length),[15,8,3,2]),"provider population");
  return out;
}
function auditFragment(o,prior,p){
  const ordinals=providerGroups(p);
  need(prior.status==="OBSERVED_VERTEX_SINGLETON_ANDROID"&&prior.conditional_vertex_contrasts_admitted===true,"prior singleton");
  const old=prior.perturbation;
  need(old.pixels_per_arm===384&&old.baseline_rollback_exact===true&&old.full_repeat_exact===true&&old.rows.baseline.finite_nonblack===0&&old.rows.add_v0.finite_nonblack===192,"prior count");
  need(o.status==="OBSERVED_FRAGMENT_PROVIDER_PARTITION_ANDROID"&&o.conditional_fragment_provider_contrasts_admitted===true&&o.singleton_count_reproduced===true,"admission");
  for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clear_control_exact","custom_cube_positive_control_exact","perturb_restore_exact","global_restore_exact","numeric_restore_exact","numeric_readback_exact_all_arms","source_uint_structural_candidate_admitted"])need(o[k]===true,k);
  for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])need(o[k]===false,k);
  need(o.perturb_source_names===40&&o.candidate_native_uploads_exact===5&&o.candidate_native_slices_exact===24&&o.source_stage_member_candidates.vertex===15&&o.source_stage_member_candidates.fragment===30,"inputs");
  const q=o.perturbation,r=q.rows,N=384;
  need(q.pixels_per_arm===N&&q.baseline_rollback_exact===true&&q.full_repeat_exact===true&&Object.keys(r).length===labels.length,"setup");
  for(const l of labels){
    const a=r[l];need(a&&a.finite===N&&a.dual_clear_independent===N&&a.repeat_exact===true,l+" finite/dual/repeat");
    const c=a.finite_nonblack;
    need(Number.isInteger(c)&&c>=0&&c<=N&&a.finite_changed_from_baseline===c&&a.new_finite_nonblack===c,l+" black-baseline accounting");
  }
  need(r.baseline.finite_nonblack===0&&r.baseline_rollback.finite_nonblack===0&&r.full.finite_nonblack===192&&same(r.full,r.full_repeat),"count replay");
  const n=l=>r[l].finite_nonblack;
  const bounds=(a,b)=>[Math.abs(n(a)-n(b)),Math.min(N,n(a)+n(b))];
  const check=(v,a,b)=>{const [lo,hi]=bounds(a,b);need(v&&Number.isInteger(v.finite_changed)&&v.finite_changed>=lo&&v.finite_changed<=hi&&typeof v.exact_all_bytes==="boolean","RGB contrast bound");need(!v.exact_all_bytes||(v.finite_changed===0&&same(r[a],r[b])),"byte equality contradiction");return v.finite_changed;};
  let [lo,hi]=bounds("vertex2_only","full");
  const results=[];
  need(q.fragment_provider_comparisons.length===4,"comparison census");
  for(let i=0;i<4;i++){
    const g=groups[i],a=q.fragment_provider_comparisons[i];need(a.group===g,"group order");
    const av=check(a.add_vs_vertex,"add_"+g,"vertex2_only"),df=check(a.drop_vs_full,"drop_"+g,"full"),af=check(a.add_vs_full,"add_"+g,"full");
    lo=Math.max(lo,Math.abs(av-af));hi=Math.min(hi,av+af);
    results.push({group:g,ordinals:ordinals[g],add_nonblack:n("add_"+g),drop_nonblack:n("drop_"+g),add_rgb_changed:av,drop_rgb_changed:df,add_vs_full_rgb_changed:af,add_recovers_full_count:n("add_"+g)===n("full"),add_recovers_exact_full:a.add_vs_full.exact_all_bytes,drop_changes_exact_full:!a.drop_vs_full.exact_all_bytes,add_changes_vertex_rgb:av>0,no_byte_effect_in_two_tested_contexts:a.add_vs_vertex.exact_all_bytes&&a.drop_vs_full.exact_all_bytes});
  }
  need(lo<=hi,"common-distance triangle contradiction");
  for(const k of ["literal_only","saved_colors_only","combined"]){
    const x=o.numeric_candidate_contrasts[k];need(x.finite_both_pixels===1536&&x.finite_changed_pixels===0&&x.new_finite_nonblack_pixels===0,"original-candidate contrast");
  }
  return {classification:"CONDITIONAL_FRAGMENT_PROVIDER_CONTRAST_ONLY",vertex2_only_nonblack:n("vertex2_only"),full_nonblack:n("full"),vertex2_full_rgb_distance_bounds:[lo,hi],groups:results,unmeasured_group_pairs:groups.flatMap((g,i)=>groups.slice(i+1).map(h=>[g,h])),cross_run_exact_image_verified:false,original_values_verified:false,game_repair_verified:false};
}
function fixture(old,rule){
  const o={...old,status:"OBSERVED_FRAGMENT_PROVIDER_PARTITION_ANDROID",singleton_count_reproduced:true,conditional_fragment_provider_contrasts_admitted:true};
  const masks=[0,1,31,3,5,9,17,29,27,23,15,0,31],imgs=Object.fromEntries(labels.map((l,i)=>[l,Array.from({length:384},(_,p)=>rule(masks[i],p))]));
  const contrast=(a,b)=>{const n=imgs[a].filter((x,i)=>x!==imgs[b][i]).length;return {finite_changed:n,exact_all_bytes:n===0};};
  const rows=Object.fromEntries(labels.map(l=>{const n=imgs[l].filter(x=>x!==0).length;return [l,{finite:384,finite_nonblack:n,dual_clear_independent:384,repeat_exact:true,finite_changed_from_baseline:n,new_finite_nonblack:n}];}));
  o.perturbation={rows,pixels_per_arm:384,baseline_rollback_exact:true,full_repeat_exact:true,fragment_provider_comparisons:groups.map(g=>({group:g,add_vs_vertex:contrast("add_"+g,"vertex2_only"),drop_vs_full:contrast("drop_"+g,"full"),add_vs_full:contrast("add_"+g,"full")}))};return o;
}
function selfTest(old,p){
  let pass=0;
  const ck=(x,m)=>{need(x,m);pass++};
  const f=fixture(old,(m,i)=>m&1?(m&2?Number(i<192):Number(i<4)):0),a=auditFragment(f,old,p);
  ck(a.groups[0].add_recovers_exact_full&&a.groups[0].drop_changes_exact_full,"field sufficient conditional");
  ck(a.groups.slice(1).every(x=>x.no_byte_effect_in_two_tested_contexts),"other groups inactive in tested contexts");
  ck(same(a.vertex2_full_rgb_distance_bounds,[188,188]),"tight distance");
  const shift=fixture(old,(m,i)=>m===3?Number(i>=192):m&1?(m&2?Number(i<192):Number(i<4)):0);
  const b=auditFragment(shift,old,p);ck(b.groups[0].add_recovers_full_count&&!b.groups[0].add_recovers_exact_full,"counts not identity");
  const threshold=t=>fixture(old,(m,i)=>m&1?Number(i<((m>>1).toString(2).replaceAll("0","").length>=t?192:4)):0);
  ck(same(threshold(2).perturbation,threshold(3).perturbation),"six pairs untested");
  const rgba=JSON.parse(JSON.stringify(f));rgba.perturbation.fragment_provider_comparisons[0].add_vs_full.exact_all_bytes=false;ck(!auditFragment(rgba,old,p).groups[0].add_recovers_exact_full,"RGB equality not byte equality");
  for(const mutate of [
    o=>o.original_game_repair_verified=true,o=>o.conditional_fragment_provider_contrasts_admitted=false,
    o=>o.perturbation.rows.add_fields.finite=383,o=>o.perturbation.rows.full.finite_nonblack=191,
    o=>o.perturbation.rows.add_fields.new_finite_nonblack=1,o=>delete o.perturbation.rows.drop_other,
    o=>o.perturbation.fragment_provider_comparisons[0].group="methods",
    o=>o.perturbation.fragment_provider_comparisons[0].add_vs_vertex.finite_changed=385,
    o=>o.perturbation.fragment_provider_comparisons[0].add_vs_vertex.exact_all_bytes=true,
    o=>o.perturbation.fragment_provider_comparisons[0].add_vs_vertex.finite_changed=0,
    o=>{o.perturbation.fragment_provider_comparisons[0].add_vs_vertex.finite_changed=196;o.perturbation.fragment_provider_comparisons[1].add_vs_full.finite_changed=188;},
    o=>o.numeric_candidate_contrasts.combined.finite_changed_pixels=1
  ]){const v=JSON.parse(JSON.stringify(f));mutate(v);let rejected=false;try{auditFragment(v,old,p)}catch{rejected=true}ck(rejected,"negative control");}
  return pass;
}
export {auditFragment,selfTest,providerGroups};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const load=p=>{const o=JSON.parse(readFileSync(p,"utf8"));return o.observation??o;};
 const [a,b,c]=process.argv.slice(2);need(a&&b&&c,"expected actual (or --self-test), singleton, provenance");
 console.log(JSON.stringify(a==="--self-test"?{source_free_controls:selfTest(load(b),load(c))}:auditFragment(load(a),load(b),load(c)),null,2));
}
