// Independent aggregate-only verifier: authenticate run attempts, official logs and artifact pins separately.
import {readFileSync} from "node:fs";
function audit(w,b,old,fields,g,prev,counts) {
 const ck=(p,m)=>{if(!p)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(b.status==="OBSERVED_AUTHORED_PLAYER_BUILD"&&b.apk_present===true&&b.child_exit===0&&b.run_id==="47659180167-2"&&b.build.android_vulkan_only===true&&b.build.x86_64_enum===true&&b.build.apk_bytes===13564816,"build");
 ck(w.status==="OBSERVED_VERTEX_SINGLETON_ANDROID"&&w.conditional_vertex_contrasts_admitted===true&&w.stage_partition_counts_reproduced===true&&w.perturb_source_names===40,"guest status");
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clear_control_exact","custom_cube_positive_control_exact","perturb_restore_exact","global_restore_exact","numeric_restore_exact","numeric_readback_exact_all_arms"])ck(w[k]===true,k);
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])ck(w[k]===false,k);
 ck(w.candidate_native_uploads_exact===5&&w.candidate_native_slices_exact===24,"native candidates");
 const q=w.perturbation,r=q.rows,labels=["baseline","fragment_only","full","add_v0","add_v1","add_v2","add_v3","drop_v0","drop_v1","drop_v2","drop_v3","baseline_rollback","full_repeat"],expected=[0,4,192,192,4,4,4,4,192,192,192,0,192];
 ck(q.pixels_per_arm===384&&q.baseline_rollback_exact===true&&q.full_repeat_exact===true&&Object.keys(r).length===13,"arm setup");
 ck(labels.every((l,i)=>r[l].finite===384&&r[l].dual_clear_independent===384&&r[l].repeat_exact===true&&r[l].finite_nonblack===expected[i]&&r[l].new_finite_nonblack===expected[i]&&r[l].finite_changed_from_baseline===expected[i]),"arm counts");
 ck(eq([r.baseline.finite_nonblack,r.fragment_only.finite_nonblack,r.full.finite_nonblack],["baseline","fragment_only","exclusive_both"].map(k=>old.perturbation.rows[k].finite_nonblack)),"prior count replay");
 ck(eq(q.vertex_comparisons.map(x=>x.ordinal),fields.vertex_provider_rows.map(x=>x.ordinal))&&eq(q.vertex_comparisons.map(x=>x.ordinal),[2,6,7,37]),"field join");
 const contrast=[[192,192,192],[4,192,192],[4,192,171],[4,192,4]];
 ck(q.vertex_comparisons.every((x,i)=>["add_vs_fragment","add_vs_full","drop_vs_full"].every((k,j)=>x[k].exact_all_bytes===false&&x[k].finite_changed===contrast[i][j])),"aligned contrasts");
 ck(w.numeric_candidate_contrasts&&["combined","literal_only","saved_colors_only"].every(k=>w.numeric_candidate_contrasts[k].finite_changed_pixels===0&&w.numeric_candidate_contrasts[k].new_finite_nonblack_pixels===0),"candidate-only unchanged");
 ck(fields.vertex_provider_rows[0].exact_field.store_sites===4&&fields.vertex_provider_rows[0].exact_field.distinct_finite_literal_values===2&&fields.actual_numeric_values_verified===false,"priority writer boundary");
 const {palette_expressions_diagnostic:d,...rest}=g;ck(eq(rest,prev),"GT prior replay");
 ck(counts.length===23&&counts.reduce((a,b)=>a+b,0)===391&&counts.at(-1)===77&&g.providers_read===151,"GT controls");
 for(const k of ["XAPK","device","production","actual_sh_values_verified","scene_association_verified","runtime_reachability_verified"])ck(g[k]===false,k);
 ck(d.max_depth===8&&d.max_nodes===64&&d.sites.length===5,"bounded GT");
 for(const [i,s] of d.sites.entries()){
  const c=i<3,t=c?4:3,e=s.expressions[0];
  ck(s.slot===i&&s.focus===(c?i+3:0)&&s.type===t&&s.expressions.length===1&&e.type===t&&e.complete===true&&e.match===2&&e.field===null&&e.inputs.length===2,"ordered root");
  ck(c?e.kind===4&&e.call_kind===1&&e.raw_kind===1&&e.api===5&&e.color_role===21&&e.parameters===2&&e.instance===0:e.kind===5&&e.op===3,"root class");
  ck(e.inputs.every((a,j)=>a.kind===3&&a.match===2&&a.complete===true&&a.type===(j===0?t:3)&&a.inputs.length===0&&a.field.depth===2-j&&a.field.outcome===2&&a.field.receiver===2&&a.field.serialization[2]===2-j),"ordered field paths");
 }
 return {classification:["CONDITIONAL_VERTEX_2_NONBLACK_COUNT_DRIVER_NOT_ORIGINAL_VALUE","STATIC_PALETTE_EXPRESSIONS_NOT_SCENE_VALUES"],pixelCount:384,fragmentOnly:4,addVertex2:192,dropVertex2:4,controls:391};
}
const args=process.argv.slice(2);if(args.length!==7)throw Error("usage: node audit_wm01_vertex2_gt_expressions.mjs vertex.json build.json prior-stage.json fields.json gt-expressions.json gt-prior.json gt-controls.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
