// Source-free aggregate validator for the pending WM01 vertex singleton run.
// No private samples, names, values, binaries or artifacts needed.
// Passing this validator cannot authenticate a receipt: separately compare
// committed observation to the official terminal job log and pin run/head.
// Usage: node audit_wm01_vertex_singleton.mjs observation.json stage.json provenance.json
// Self-test: node audit_wm01_vertex_singleton.mjs --self-test stage.json provenance.json
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
function auditVertexSingleton(o,stage,provenance){
  const N=384,ordinals=[2,6,7,37],labels=["baseline","fragment_only","full","add_v0","add_v1","add_v2","add_v3","drop_v0","drop_v1","drop_v2","drop_v3","baseline_rollback","full_repeat"];
  function need(x,why){if(!x)throw new Error(why)}
  function canon(x){if(Array.isArray(x))return x.map(canon);if(x&&typeof x==="object")return Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])]));return x}
  const eq=(a,b)=>JSON.stringify(canon(a))===JSON.stringify(canon(b));
  function exactFlags(x,yes,no){for(const k of yes)need(x[k]===true,"required true: "+k);for(const k of no)need(x[k]===false,"required false: "+k)}
  need(o.status==="OBSERVED_VERTEX_SINGLETON_ANDROID","wrong current status");
  exactFlags(o,["measurement_complete","actual_guest_renderer","authored_sky_controls_exact","authored_sky_rollback_exact","clean_exit","clear_control_exact","custom_cube_positive_control_exact","global_restore_exact","numeric_readback_exact_all_arms","numeric_restore_exact","perturb_restore_exact","source_uint_structural_candidate_admitted","stage_partition_counts_reproduced","conditional_vertex_contrasts_admitted","textures_only_rollback_exact"],["XAPK","game_runtime","physical_phone","original_payload_exported","original_game_repair_verified","original_numeric_values_verified","original_face_order_verified","full_script_layout_verified","source_program_arithmetic_equivalence_verified","source_program_uniform_delivery_verified","white_mesh_repair_verified","isolated_combined_nonblack_contrast_verified"]);
  need(o.candidate_native_uploads_exact===5&&o.candidate_native_slices_exact===24&&o.perturb_source_names===40&&eq(o.source_stage_member_candidates,{vertex:15,fragment:30}),"population or texture scope");
  need(stage.status==="OBSERVED_SCALAR_STAGE_PARTITION_ANDROID"&&stage.scalar_all_prior_count_reproduced===true&&stage.perturbation.baseline_rollback_exact===true&&stage.perturbation.scalar_all_repeat_exact===true,"prior stage gate");
  for(const [k,c] of [["baseline",0],["fragment_only",4],["exclusive_both",192]])need(stage.perturbation.rows[k].finite_nonblack===c&&stage.perturbation.rows[k].finite===N&&stage.perturbation.rows[k].dual_clear_independent===N&&stage.perturbation.rows[k].repeat_exact===true,"prior stage "+k);
  need(provenance.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&provenance.all_scalar_names_exact_owner_setter===true&&provenance.scalar_vector_source_names===33&&provenance.actual_numeric_values_verified===false,"prior provider gate");
  const pop=provenance.provenance.anonymous_rows;
  need(pop.length===33&&new Set(pop.map(x=>x.ordinal)).size===33&&pop.every((x,i)=>Number.isInteger(x.ordinal)&&x.ordinal>=0&&x.ordinal<40&&(i===0||x.ordinal>pop[i-1].ordinal)),"population ordinals");
  const vr=pop.filter(x=>x.group==="vertex_only");
  need(eq(vr.map(x=>x.ordinal),ordinals)&&vr.every(x=>x.dimension===1&&x.setter_sites===1&&x.setter_value_types.float===1),"vertex identity");
  need(pop.filter(x=>x.group==="fragment_only").length===28&&pop.filter(x=>x.group==="shared").length===1,"population groups");
  const q=o.perturbation,r=q.rows;
  need(q.pixels_per_arm===N&&q.baseline_rollback_exact===true&&q.full_repeat_exact===true,"rollback/full repeat");
  need(eq(Object.keys(r).sort(),[...labels].sort()),"arm coverage");
  for(const k of labels){const x=r[k],n=x.finite_nonblack;need(Number.isInteger(n)&&n>=0&&n<=N,"nonblack range "+k);need(x.finite===N&&x.dual_clear_independent===N&&x.repeat_exact===true,"invalid readback "+k);need(x.finite_changed_from_baseline===n&&x.new_finite_nonblack===n,"finite black baseline contrast "+k)}
  for(const [k,c] of [["baseline",0],["baseline_rollback",0],["fragment_only",4],["full",192],["full_repeat",192]])need(r[k].finite_nonblack===c,"count replay "+k);
  need(eq(r.baseline,r.baseline_rollback)&&eq(r.full,r.full_repeat),"repeat aggregate");
  for(const k of ["combined","literal_only","saved_colors_only"])need(eq(o.numeric_candidate_contrasts[k],{finite_both_pixels:1536,finite_changed_pixels:0,new_finite_nonblack_pixels:0}),"original candidate negative "+k);
  const comparisons=q.vertex_comparisons;need(Array.isArray(comparisons)&&eq(comparisons.map(x=>x.ordinal),ordinals),"comparison ordinals");
  function countBounds(a,b){const x=r[a].finite_nonblack,y=r[b].finite_nonblack;return [Math.abs(x-y),Math.min(N,x+y)]}
  function distance(c,a,b){need(c&&typeof c.exact_all_bytes==="boolean","exact flag "+a+"/"+b);const d=c.finite_changed,[lo,hi]=countBounds(a,b);need(Number.isInteger(d)&&d>=lo&&d<=hi,"RGB distance bounds "+a+"/"+b);if(c.exact_all_bytes)need(d===0&&eq(r[a],r[b]),"false exact equality "+a+"/"+b);return d}
  let [lower,upper]=countBounds("fragment_only","full");const results=[];
  for(let i=0;i<4;i++){const c=comparisons[i],add="add_v"+i,drop="drop_v"+i;const a=distance(c.add_vs_fragment,"fragment_only",add),b=distance(c.add_vs_full,"full",add),d=distance(c.drop_vs_full,"full",drop);
    lower=Math.max(lower,Math.abs(a-b));upper=Math.min(upper,a+b);
    need(lower<=upper,"no common F/full RGB distance consistent with all additions");
    results.push({ordinal:c.ordinal,provider_kind:Object.keys(vr[i].operand_kinds),add_rgb_changed:a,drop_rgb_changed:d,add_vs_full_rgb_changed:b,sufficient_for_exact_full_at_fixed_fragment:c.add_vs_full.exact_all_bytes,drop_changes_exact_full_at_fixed_fragment:!c.drop_vs_full.exact_all_bytes,add_changes_fragment_rgb:a>0,no_byte_effect_in_two_tested_contexts:c.add_vs_fragment.exact_all_bytes&&c.drop_vs_full.exact_all_bytes});
  }
  return {classification:"CONDITIONAL_VERTEX_CONTRAST_ONLY",fragment_full_rgb_distance_bounds:[lower,upper],ordinals:results,untested_vertex_pairs:[[2,6],[2,7],[2,37],[6,7],[6,37],[7,37]],original_values_verified:false,game_repair_verified:false};
}
function syntheticVertexObservation(stage,rule){
  const o={...stage,status:"OBSERVED_VERTEX_SINGLETON_ANDROID",stage_partition_counts_reproduced:true,conditional_vertex_contrasts_admitted:true};
  const labels=["baseline","fragment_only","full","add_v0","add_v1","add_v2","add_v3","drop_v0","drop_v1","drop_v2","drop_v3","baseline_rollback","full_repeat"],masks=[0,16,31,17,18,20,24,30,29,27,23,0,31];
  const images=Object.fromEntries(labels.map((k,i)=>[k,Array.from({length:384},(_,p)=>rule(masks[i],p))]));
  const contrast=(a,b)=>{const n=images[a].filter((x,i)=>x!==images[b][i]).length;return {finite_changed:n,exact_all_bytes:n===0}};
  const rows=Object.fromEntries(labels.map(k=>{const n=images[k].filter(x=>x!==0).length;return [k,{finite:384,finite_nonblack:n,dual_clear_independent:384,repeat_exact:true,finite_changed_from_baseline:n,new_finite_nonblack:n}]}));
  o.perturbation={rows,baseline_rollback_exact:true,full_repeat_exact:true,pixels_per_arm:384,vertex_comparisons:[2,6,7,37].map((ordinal,i)=>({ordinal,add_vs_fragment:contrast("fragment_only","add_v"+i),drop_vs_full:contrast("full","drop_v"+i),add_vs_full:contrast("full","add_v"+i)}))};return o;
}
function selfTest(stage,provenance){
  let pass=0;
  function check(x,m){if(!x)throw Error("selftest: "+m);pass++}
  const clone=x=>JSON.parse(JSON.stringify(x));
  const fixture=syntheticVertexObservation(stage,(m,p)=>!(m&16)?0:(m&1)?Number(p<192):Number(p<4));
  const result=auditVertexSingleton(fixture,stage,provenance);
  check(result.ordinals[0].sufficient_for_exact_full_at_fixed_fragment&&result.ordinals[0].drop_changes_exact_full_at_fixed_fragment,"single sufficient");
  check(result.ordinals.slice(1).every(x=>x.no_byte_effect_in_two_tested_contexts),"three inactive in tested settings");
  check(result.fragment_full_rgb_distance_bounds.join(",")==="188,188","distance tightened");
  const threshold=t=>syntheticVertexObservation(stage,(m,p)=>!(m&16)?0:Number(p<(((m&15).toString(2).replaceAll("0","").length>=t)?192:4)));
  const a=threshold(2),b=threshold(3);
  check(JSON.stringify(a.perturbation)===JSON.stringify(b.perturbation),"untested pair ambiguity");
  check(auditVertexSingleton(a,stage,provenance).ordinals.every(x=>!x.sufficient_for_exact_full_at_fixed_fragment),"no singleton sufficient");
  const shifted=syntheticVertexObservation(stage,(m,p)=>!(m&16)?0:m===17?Number(p>=192):m===31?Number(p<192):Number(p<4));
  check(shifted.perturbation.rows.add_v0.finite_nonblack===192&&!auditVertexSingleton(shifted,stage,provenance).ordinals[0].sufficient_for_exact_full_at_fixed_fragment,"equal counts not equality");
  const alpha=clone(fixture);alpha.perturbation.vertex_comparisons[0].add_vs_full.exact_all_bytes=false;
  check(!auditVertexSingleton(alpha,stage,provenance).ordinals[0].sufficient_for_exact_full_at_fixed_fragment,"zero RGB difference not byte proof");
  for(const mutate of [
    x=>x.original_game_repair_verified=true,
    x=>x.conditional_vertex_contrasts_admitted=false,
    x=>x.perturbation.rows.add_v0.finite=383,
    x=>x.perturbation.rows.add_v0.new_finite_nonblack=0,
    x=>x.perturbation.rows.full_repeat.finite_nonblack=191,
    x=>delete x.perturbation.rows.drop_v3,
    x=>x.perturbation.vertex_comparisons[0].ordinal=6,
    x=>x.perturbation.vertex_comparisons[0].add_vs_full.finite_changed=385,
    x=>x.perturbation.vertex_comparisons[0].add_vs_fragment.exact_all_bytes=true,
    x=>x.perturbation.vertex_comparisons[0].add_vs_fragment.finite_changed=0,
    x=>{x.perturbation.vertex_comparisons[0].add_vs_fragment.finite_changed=196;x.perturbation.vertex_comparisons[1].add_vs_full.finite_changed=188},
    x=>x.numeric_candidate_contrasts.combined.finite_changed_pixels=1
  ]){const v=clone(fixture);mutate(v);let refused=false;try{auditVertexSingleton(v,stage,provenance)}catch{refused=true}check(refused,"negative control")}
  return pass;
}
export { auditVertexSingleton, selfTest };
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const load = p => {const x=JSON.parse(readFileSync(p,"utf8"));return x.observation??x;};
  const [a,b,c]=process.argv.slice(2);
  if(!a||!b||!c)throw Error("Expected observation (or --self-test), stage, provenance");
  console.log(JSON.stringify(a==="--self-test"?{source_free_controls:selfTest(load(b),load(c))}:auditVertexSingleton(load(a),load(b),load(c)),null,2));
}
