// Aggregate-only verification. No source pixel replay, original schema admission,
// actual game scene, or real-device restoration claim.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function runtime(old,prior,n,st,r,build){
 need(old.run_id===47641458739&&old.run_attempt===1&&old.conclusion==="failure"&&old.job_id===146056577763&&old.cleanup.job_step==="success","failed_attempt_identity");
 need(eq(n,old.observations.WM01_SKYBOX_NUMERIC_CANDIDATE_RUNTIME)&&n.exact_literal_sites===3&&n.saved_rgba_candidate_inputs===2&&n.original_numeric_values_verified===false&&n.original_managed_execution_verified===false,"numeric_packet_replay");
 need(prior.run_id===47636027166&&prior.conclusion==="success"&&eq(st,prior.private_staging_observation),"texture_staging_replay");
 need(build.run_id==="47641458739-2"&&build.build.run_id===build.run_id&&build.apk_present===true&&build.child_exit===0&&build.build.android_vulkan_only===true&&build.build.x86_64_enum===true&&build.build.apk_bytes>0&&build.build.probe_mode==="boot"&&build.build.status==="OBSERVED_AUTHORED_PLAYER_BUILD"&&build.categories.length===0&&build.compiler_errors.length===0,"retry_build");
 need(r.status==="OBSERVED_SKYBOX_NUMERIC_CANDIDATE_ANDROID"&&r.phase==="complete"&&r.candidate_native_uploads_exact===5&&r.candidate_native_slices_exact===24,"guest");
 need(["actual_guest_renderer","authored_sky_controls_exact","authored_sky_rollback_exact","clean_exit","clear_control_exact","combined_repeat_exact","custom_cube_positive_control_exact","global_restore_exact","measurement_complete","numeric_readback_exact_all_arms","numeric_restore_exact","textures_only_rollback_exact"].every(k=>r[k]===true),"controls_and_restore");
 need(["XAPK","full_script_layout_verified","game_runtime","isolated_combined_nonblack_contrast_verified","original_face_order_verified","original_numeric_values_verified","original_payload_exported","original_skybox_render_equivalence_verified","physical_phone","white_mesh_repair_verified"].every(k=>r[k]===false),"scope");
 const black=["textures_only","literal_only","textures_only_rollback","saved_colors_only","combined","textures_only_final","combined_repeat"],positive=["clear","custom","authored_a","authored_b","authored_a_rollback"],labels=[...black,...positive];
 need(eq(Object.keys(r.sky_rows).sort(),labels.sort())&&eq(Object.keys(r.finite_nonblack_pixels).sort(),labels)&&eq(Object.keys(r.dual_clear_finite_pixels).sort(),labels),"arm_population");
 for(const k of labels){const rows=r.sky_rows[k];need(rows.length===6&&rows.every(x=>x.finite_rgb===256&&x.repeat_exact===true&&x.exact_black+x.finite_nonblack===256&&x.exact_white===0),"per_view_partition");need(sum(rows.map(x=>x.finite_nonblack))===r.finite_nonblack_pixels[k]&&sum(rows.map(x=>x.dual_clear_equal))===r.dual_clear_finite_pixels[k],"totals");}
 for(const k of black)need(r.sky_rows[k].every(x=>x.exact_black===256&&x.dual_clear_equal===256&&x.finite_nonblack===0),"black_arm");
 for(const k of positive)need(r.sky_rows[k].every(x=>x.finite_nonblack===256&&x.exact_black===0&&x.dual_clear_equal===(["clear","custom"].includes(k)?0:256)),"positive_arm");
 need(eq(prior.observation.sky_rows.source_on,r.sky_rows.textures_only),"prior_source_summary_replay");
 need(eq(Object.keys(r.numeric_candidate_contrasts).sort(),["combined","literal_only","saved_colors_only"])&&Object.values(r.numeric_candidate_contrasts).every(x=>eq(x,{finite_both_pixels:1536,finite_changed_pixels:0,new_finite_nonblack_pixels:0})),"contrast");
 return {classification:"ACTUAL_ISOLATED_NUMERIC_CANDIDATES_NO_RGB_CONTRAST",source_arms:7,finite_black_pixels_per_arm:1536,source_arm_pixel_observations:7*1536,changed_pixels:[0,0,0],new_nonblack_pixels:[0,0,0],in_game:false};
}
function curves(p,r){
 const {curve_alignment_instances:a,cross_instance_variants:b,status,...rest}=r;
 const {schema_comparison:old,native_schema_catalog:cat,both_candidate_bodies_exact:full,status:ps,...prev}=p.observation;
 need(p.run_id===47643180759&&p.conclusion==="success"&&status==="OBSERVED_SKYBOX_SCRIPT_CURVE_ALIGNMENT"&&ps==="OBSERVED_SKYBOX_SCRIPT_SCHEMA_CONTRACT"&&full===false&&eq(rest,prev),"schema_replay");
 need(["actual_numeric_values_verified","full_script_layout_verified","original_native_type_equivalence_verified","game_runtime","white_mesh_repair_verified","original_payload_exported","physical_phone","XAPK"].every(k=>r[k]===false),"curve_scope");
 need(eq(a.map(x=>x.body_bytes),[6552,6604])&&cat.template_shapes.AnimationCurve===3,"curve_population");
 const variants=["generated","public_curve_0","public_curve_1","public_curve_2"];
 for(const x of a)need(eq(x.variants.map(z=>z.variant),variants),"curve_labels");
 const expectedRaw=[[4744,4744,4744,4744],[4972,5092,5052,4972]],expectedPad=[[4744,4744,4744,4744],[5556,5676,5640,5556]],expectedChildren=[[35,35,35,35],[103,103,104,103]],expectedConsumed=[[4852,4852,4852,4852],[5560,5680,5644,5560]],expectedDiff=[2,8,1,2];
 for(let i=0;i<2;i++)for(let j=0;j<4;j++){const v=a[i].variants[j].observation;
 need(v.body_bytes===a[i].body_bytes&&v.schema_children===105&&v.texture_fields_verified===5&&v.bytes_consumed+v.remaining_bytes===v.body_bytes&&v.raw_exact_prefix_children===(i===0?35:36)&&v.raw_exact_prefix_bytes===expectedRaw[i][j]&&v.padding_equivalent_prefix_bytes===expectedPad[i][j]&&v.padding_equivalent_prefix_children===expectedChildren[i][j]&&v.bytes_consumed===expectedConsumed[i][j]&&v.failed_child_ordinal===v.padding_equivalent_prefix_children+1&&v.failure_category==="array"&&v.failure_reason==="count_budget"&&v.state==="bounded_reader_stopped","curve_bounds");
 need(v.padding_only_prefixes===v.padding_equivalent_prefix_children-v.raw_exact_prefix_children,"padding_prefix_count");
 if(i===0)need(v.first_padding_only_roundtrip===undefined,"first_body_no_admission");
 else{const d=v.first_padding_only_roundtrip;need(d.child_ordinal===37&&d.different_bytes===expectedDiff[j]&&d.different_padding_bytes===d.different_bytes&&d.different_nonpadding_bytes===0&&d.extent_exact===true&&d.writers_agree===true&&d.independent_writer_extent===d.native_writer_extent&&d.independent_writer_extent>v.raw_exact_prefix_bytes,"padding_class");}
 }
 need(a.every((x,i)=>x.variants[0].observation.raw_exact_prefix_bytes===old[i].baseline.verified_prefix_bytes&&x.variants[0].observation.raw_exact_prefix_children===old[i].baseline.verified_children),"raw_baseline");
 need(eq(b,variants.map((variant,j)=>({variant,both_cross_original_failure:false,both_padding_equivalent_full:false,both_raw_exact_full:false,both_raw_exact_through_37:false,padding_equivalent_prefix_children:[35,expectedChildren[1][j]],raw_exact_prefix_children:[35,36]}))),"cross_instance");
 return {classification:"PADDING_ONLY_FIRST_MISMATCH_SECOND_BODY_NO_SHARED_LAYOUT",variants:4,raw_exact_children:[35,36],best_padding_equivalent_children:[35,104],full_bodies:0,first_body_failed_ordinal:36,second_body_generated_padding_differences:2};
}
function canary(p,r){
 need(p.run===47643336439&&p.conclusion==="success"&&p.prefix_binding_verified===true&&p.renderer_integration_verified===false&&p.cleanup_pass===true&&sum(p.controls_passed)===314,"gt_prefix_receipt");
 need(r.run_id==="47644232538-1-f5ff031bd5f395081c852d28a7a3f34bc3fa5220"&&r.status==="ACTUAL_AUTHORED_RENDERER_INTERPOLATION_VULKAN_PASS"&&r.arms===5&&r.frames===r.arms*3*2&&r.cpu_oracle_frames===r.frames&&r.cpu_gpu_equal_pairs===r.arms*3&&r.changed_frames===r.restored_frames&&r.changed_frames===r.arms*2&&r.repeat_frames===r.frames&&eq(r.pixels_per_receiver,[400,400])&&r.rgba_verified===true,"gt_frame_arithmetic");
 need(["XAPK","actual_sh_values_verified","device","original_scene_binding_verified","production"].every(k=>r[k]===false),"gt_scope");
 return {classification:"AUTHORED_DESKTOP_UNITY_VULKAN_CANARY_ONLY",frames:30,cpu_gpu_pairs:15,receivers:2,receiver_pixel_observations:30*800,actual_android:false,original_scene_binding:false};
}
function verify(a){return {runtime:runtime(...a.slice(0,6)),curves:curves(...a.slice(6,8)),canary:canary(...a.slice(8,10))};}
function controls(a){verify(a);let n=1;
 const bad=fn=>{const b=JSON.parse(JSON.stringify(a));fn(b);let f=false;try{verify(b)}catch{f=true}need(f,"negative");n++};
 bad(b=>b[0].run_attempt=2);
 bad(b=>b[2].exact_literal_sites=4);
 bad(b=>b[3].private_candidate_slices=23);
 bad(b=>b[5].apk_present=false);
 bad(b=>b[4].game_runtime=true);
 bad(b=>b[4].numeric_restore_exact=false);
 bad(b=>b[4].sky_rows.combined[0].exact_black--);
 bad(b=>b[4].finite_nonblack_pixels.combined=1);
 bad(b=>b[4].numeric_candidate_contrasts.literal_only.finite_changed_pixels=1);
 bad(b=>b[4].sky_rows.clear[0].dual_clear_equal=256);
 bad(b=>b[4].sky_rows.textures_only[0].repeat_exact=false);
 bad(b=>b[7].curve_alignment_instances[1].variants[0].observation.first_padding_only_roundtrip.different_nonpadding_bytes=1);
 bad(b=>b[7].curve_alignment_instances[0].variants[1].observation.raw_exact_prefix_children++);
 bad(b=>b[7].cross_instance_variants[2].both_raw_exact_full=true);
 bad(b=>b[7].curve_alignment_instances[1].variants[2].observation.padding_only_prefixes--);
 bad(b=>b[7].full_script_layout_verified=true);
 bad(b=>b[9].cpu_gpu_equal_pairs--);
 bad(b=>b[9].frames++);
 bad(b=>b[9].original_scene_binding_verified=true);
 bad(b=>b[9].device=true);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==10)throw Error("usage: [--controls] first-attempt.json prior-texture-receipt.json numeric-stage.json texture-stage.json runtime.json build.json schema-prior.json curve.json gt-prefix.json gt-canary.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(a)}:verify(a)));
