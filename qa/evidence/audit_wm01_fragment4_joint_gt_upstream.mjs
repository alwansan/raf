// Official aggregate-only audit; authenticate run/attempt, build, source pins and artifact metadata separately.
import {readFileSync} from "node:fs";
function audit(m,j,p,s,g,prior,counts) {
 const ck=(b,t)=>{if(!b)throw Error(t)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const flags=["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"];
 for(const a of [m,j]){
  for(const k of flags)ck(a[k]===false,k);
  for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","numeric_readback_exact_all_arms","perturb_restore_exact","global_restore_exact"])ck(a[k]===true,k);
  ck(a.perturb_source_names===40&&a.candidate_native_uploads_exact===5&&a.candidate_native_slices_exact===24,"guest population");
 }
 function rows(q,expected,repeats){
  ck(q.pixels_per_arm===384&&Object.keys(q.rows).length===Object.keys(expected).length&&repeats.every(k=>q[k]===true),"repeat gate");
  for(const [k,n] of Object.entries(expected)){const x=q.rows[k];ck(x.finite===384&&x.dual_clear_independent===384&&x.repeat_exact===true&&x.finite_nonblack===n&&x.finite_changed_from_baseline===n&&x.new_finite_nonblack===n,"arm "+k)}
 }
 const ord=[0,1,4,5,13,18,31,33];
 ck(m.status==="OBSERVED_FRAGMENT_METHOD_SINGLETON_ANDROID"&&m.singleton_count_reproduced===true&&m.conditional_fragment_method_contrasts_admitted===true&&eq(m.conditional_coverage_sufficient_ordinals,[4]),"method admission");
 rows(m.perturbation,{baseline:0,vertex2_only:0,full:192,...Object.fromEntries(ord.map(i=>["method_"+i,i===4?192:0])),baseline_rollback:0,full_repeat:192},["baseline_rollback_exact","full_repeat_exact"]);
 ck(eq(m.perturbation.fragment_method_comparisons.map(x=>[x.ordinal,x.add_vs_vertex.finite_changed,x.add_vs_vertex.exact_all_bytes,x.add_vs_full.finite_changed,x.add_vs_full.exact_all_bytes]),ord.map(i=>[i,i===4?192:0,i!==4,192,false])),"method contrasts");
 ck(j.status==="OBSERVED_SOURCE_CANDIDATE_JOINT_ANDROID"&&j.source_candidate_joint_contrasts_admitted===true&&j.source_candidate_reference_reproduced===true&&j.source_only_explicit_candidate_nonblack===true&&j.exact_original_il_literal_candidates_replayed===4&&j.saved_rgba_candidates_replayed===2&&j.original_runtime_field_value_verified===false,"joint admission");
 rows(j.perturbation,{baseline:0,constructor_only:0,exact_literals_only:0,saved_rgba_only:0,exact_fragment_both:0,constructor_literals:0,constructor_saved_rgba:192,constructor_exact_both:192,fragment_only:4,constructor_synthetic_fragment:192,baseline_rollback:0,constructor_exact_repeat:192,constructor_synthetic_repeat:192},["baseline_rollback_exact","constructor_exact_repeat","constructor_synthetic_repeat"]);
 ck(eq(j.perturbation.source_candidate_comparisons.map(x=>[x.candidate,x.vs_baseline.finite_changed,x.vs_baseline.exact_all_bytes,x.vs_constructor_only.finite_changed,x.vs_constructor_only.exact_all_bytes,x.vs_synthetic_fragment.finite_changed,x.vs_synthetic_fragment.exact_all_bytes]),["exact_fragment_both","constructor_literals","constructor_saved_rgba","constructor_exact_both"].map((k,i)=>[k,i<2?0:192,i<2,i<2?0:192,i<2,192,false])),"joint contrasts");
 ck(s.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&s.actual_numeric_values_verified===false&&eq(s.provenance.anonymous_rows.filter(x=>x.saved).map(x=>[x.ordinal,x.dimension]),[[3,4],[4,4]]),"saved ordinals");
 ck(p.status==="OBSERVED_FRAGMENT_METHOD_PROVIDERS"&&p.actual_numeric_values_verified===false&&p.actual_runtime_dispatch_verified===false&&p.original_runtime_reachability_verified===false,"provider boundary");
 const z=p.method_provenance;
 ck(z.body_census_not_output_dependency_proof===true&&z.distinct_exact_provider_declarations===3&&z.exact_setter_sites===10&&z.method_result_names===8&&eq(z.rows.map(x=>x.ordinal),ord),"provider inventory");
 ck(eq(z.providers.map(x=>[x.provider_group,x.ordinals,x.body_field_read_sites,x.body_call_sites,x.return_roots.roots]),[[0,[0,1,13,18,31,33],3,1,{local:1}],[4,[4],4,1,{local:1}],[5,[5],0,1,{local:1}]]),"provider bodies");
 ck(z.providers.every(x=>x.unique_declared_body===true&&x.declared_static===true&&x.unresolved_call_sites===0&&x.return_roots.trace_counts.local_unexpanded===1),"unexpanded return boundary");
 const f=z.rows.find(x=>x.ordinal===4);ck(f.provider_group===4&&f.return_type==="color"&&f.setter_sites===1&&f.explicit_argument_sites===2&&f.argument_provenance.distinct_direct_field_roots===1,"color priority");
 ck(g.providers_read===151&&g.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION"&&counts.length===23&&counts.reduce((a,b)=>a+b,0)===409&&counts.at(-1)===95,"GT census");
 for(const k of ["actual_sh_values_verified","scene_association_verified","runtime_reachability_verified","device","production","XAPK"])ck(g[k]===false,k);
 const {palette_upstream_inputs_diagnostic:d,...rest}=g;ck(eq(rest,prior),"prior aggregate");
 ck(d.distinct_caller_defs===1&&d.distinct_owner_defs===1&&d.parameters===6&&d.calls.length===2,"caller identity");
 ck(eq(d.calls.map(x=>[x.form,x.owner_base,x.lifecycle]),[[2,1,5],[1,1,5]]),"site identity");
 ck(eq(d.calls.map(x=>x.inputs.map(a=>[a.direct,a.match,a.local_outcome])),[[[0,0,0],[0,0,0],[0,0,0],[5,2,0],[5,2,0],[8,2,1]],[[5,2,0],[5,2,0],[5,2,0],[2,2,0],[2,2,0],[9,0,0]]]),"direct-only evidence");
 ck(d.calls.every(c=>c.inputs.length===6&&c.inputs.every((a,i)=>a.slot===i&&a.type===(i<3?4:3)&&a.outcome===0&&a.states===0&&a.origins.length===0&&a.local_origins.length===0&&a.categories.every(n=>n===0))),"CFG remains unresolved");
 return {classification:["CONDITIONAL_FRAGMENT4_COLOR_COUNT_SUFFICIENT","SOURCE_CANDIDATE_INTERVENTION_NONBLACK_NOT_ORIGINAL_GAME","STATIC_THREE_METHOD_DECLARATIONS_LOCAL_RETURNS_UNEXPANDED","GT_UPSTREAM_CFG_ALL_TWELVE_UNRESOLVED"],methodOrdinal:4,savedOrdinals:[3,4],jointNonblack:192,GTControls:409,GTCompletedCFG:0};
}
const args=process.argv.slice(2);if(args.length!==7)throw Error("usage: node audit_wm01_fragment4_joint_gt_upstream.mjs method.json joint.json providers.json scalar-provenance.json gt.json gt-prior.json gt-controls.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
