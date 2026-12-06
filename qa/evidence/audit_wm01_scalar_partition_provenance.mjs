// Aggregate-only verifier. Authenticate run/job/head and artifact upload/API digest separately.
// Inputs: official final stage partition, prior perturbation, output slice, scalar provenance JSON.
import {readFileSync} from "node:fs";
function audit(s,p,o,v){
 const ck=(b,m)=>{if(!b)throw Error(m)}, eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b), sum=a=>a.reduce((x,y)=>x+y,0);
 for(const x of [s,p,o,v]){ck(x.phase==="complete"&&x.measurement_complete===true,"measurement");for(const k of ["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"])ck(x[k]===false,k)}
 for(const x of [s,p]){
  for(const k of ["actual_guest_renderer","clean_exit","perturb_restore_exact","numeric_restore_exact","global_restore_exact","numeric_readback_exact_all_arms","authored_sky_controls_exact","authored_sky_rollback_exact","textures_only_rollback_exact"])ck(x[k]===true,k);
  for(const k of ["original_game_repair_verified","original_numeric_values_verified","source_program_arithmetic_equivalence_verified","source_program_uniform_delivery_verified","isolated_combined_nonblack_contrast_verified"])ck(x[k]===false,k);
  ck(x.perturb_source_names===40&&x.source_stage_member_candidates.vertex===15&&x.source_stage_member_candidates.fragment===30&&x.source_uint_structural_candidate_admitted===true,"structure");
  ck(x.candidate_native_uploads_exact===5&&x.candidate_native_slices_exact===24,"texture counts");
  ck(x.perturbation.baseline_rollback_exact&&x.perturbation.pixels_per_arm===384,"baseline");
  for(const [k,r] of Object.entries(x.perturbation.rows)){ck(r.dual_clear_independent===384&&r.finite===384&&r.repeat_exact===true,"arm "+k);ck(Number.isInteger(r.finite_nonblack)&&r.finite_nonblack>=0&&r.finite_nonblack<=384&&r.finite_nonblack===r.new_finite_nonblack&&r.finite_changed_from_baseline===r.finite_nonblack,"arm arithmetic "+k)}
  for(const k of ["baseline","baseline_rollback"])ck(x.perturbation.rows[k].finite_nonblack===0,"rollback");
  for(const k of ["combined","literal_only","saved_colors_only"]){const r=x.numeric_candidate_contrasts[k];ck(r.finite_both_pixels===1536&&r.finite_changed_pixels===0&&r.new_finite_nonblack_pixels===0,"candidate contrast")}
 }
 const a=s.perturbation.rows,b=p.perturbation.rows;
 ck(s.status==="OBSERVED_SCALAR_STAGE_PARTITION_ANDROID"&&p.status==="OBSERVED_SOURCE_PERTURBATION_ANDROID","statuses");
 ck(s.scalar_all_prior_count_reproduced&&s.perturbation.scalar_all_repeat_exact&&eq(a.scalar_all,a.scalar_all_repeat)&&a.scalar_all.finite_nonblack===b.scalar_vector.finite_nonblack,"cross-run scalar count");
 for(const [k,n] of Object.entries({combined:195,scalar_vector:192,matrix:0,uint:0}))ck(b[k].finite_nonblack===n,"prior arm "+k);
 ck(eq(b.combined,b.combined_repeat),"prior repeat");
 for(const [k,n] of Object.entries({scalar_all:192,exclusive_both:192,fragment_only:4,vertex_only:0,shared_only:0}))ck(a[k].finite_nonblack===n,"partition "+k);
 for(const k of ["exclusive_both","fragment_only","vertex_only","shared_only"])ck(s.isolated_group_positive[k]===(a[k].finite_nonblack>0),"positive flag "+k);
 ck(o.source_member_candidates===45&&o.source_uint_structural_candidate_admitted&&o.status==="OBSERVED_SKYBOX_OUTPUT_SLICE","slice");
 for(const k of ["actual_uniform_delivery_verified","arithmetic_equivalence_verified","complete_control_dependency_verified","original_numeric_values_verified"])ck(o[k]===false,k);
 for(const [k,n] of Object.entries({vertex:15,fragment:30})){const r=o.stages[k];ck(r.length===3&&r.every(t=>eq(t,r[0])&&t.mapped_members===n),"repeated table "+k);ck(Object.keys(r[0].original.output.unknown).length>0&&Object.keys(r[0].actual.output.unknown).length>0,"unknown memory "+k)}
 ck(o.stages.vertex[0].comparison.output.actual_only===4&&o.stages.fragment[0].comparison.branch.common===1&&o.stages.fragment[0].comparison.branch.original_only===1,"slice comparison");
 ck(v.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&v.managed_files_authenticated===152&&v.managed_methods_scanned===185632&&v.all_scalar_names_exact_owner_setter&&v.scalar_vector_source_names===33,"provenance");
 ck(v.actual_numeric_values_verified===false&&v.original_managed_execution_verified===false,"provenance scope");
 const q=v.provenance,r=q.anonymous_rows;
 ck(r.length===33&&new Set(r.map(t=>t.ordinal)).size===33,"unique ordinal");
 ck(r.every(t=>Number.isInteger(t.ordinal)&&t.ordinal>=0&&t.ordinal<40&&sum(Object.values(t.operand_kinds))===t.setter_sites&&sum(Object.values(t.setter_value_types))===t.setter_sites),"row arithmetic");
 const counts={};
 for(const [k,n] of Object.entries({fragment_only:28,vertex_only:4,shared:1})){
  const rr=r.filter(t=>t.group===k),g=q.groups[k];
  ck(rr.length===n&&g.source_names===n,"group names "+k);ck(sum(rr.map(t=>t.setter_sites))===g.setter_sites,"group sites "+k);
  for(const [kind,field] of Object.entries({direct_this_field:"sites_direct_this_field",method_result:"sites_method_result",literal_f32:"sites_literal_f32",other_field_receiver:"sites_other_field_receiver",other:"sites_other"}))ck(sum(rr.map(t=>t.operand_kinds[kind]??0))===(g[field]??0),"group operand "+k+" "+kind);
  ck(rr.filter(t=>t.direct_field_with_observed_writes).length===g.direct_field_with_observed_writes_names,"field writes "+k);ck(rr.filter(t=>t.unique_finite_f32_literal).length===g.unique_finite_f32_literal_names,"literal "+k);ck(rr.filter(t=>t.saved).length===g.saved_material_names,"saved "+k);
  counts[k]={names:n,sites:g.setter_sites};
 }
 ck(sum(Object.values(counts).map(t=>t.sites))===35&&q.distinct_direct_fields===18&&q.distinct_method_results===3&&q.direct_field_write_count_disagreements===0&&q.direct_fields_shared_across_partitions===0&&q.method_results_shared_across_partitions===0,"aggregate identities");
 return {classification:"SYNTHETIC_SCALAR_PARTITION_WITH_STATIC_PROVIDER_PROVENANCE_ONLY",counts,fieldNames:r.filter(t=>t.direct_field_with_observed_writes).length,literalNames:r.filter(t=>t.unique_finite_f32_literal).length,methodResultNames:r.filter(t=>t.distinct_method_results>0).length};
}
const files=process.argv.slice(2);
if(files.length!==4)throw Error("usage: node audit_wm01_scalar_partition_provenance.mjs stage.json prior.json slice.json provenance.json");
console.log(JSON.stringify(audit(...files.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
