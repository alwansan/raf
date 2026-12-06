// Audit published aggregates only; no private data, no game/phone execution.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(a){
 const [st,r,u,sink,roles,gap,prior,cal,stages]=a;
 const none=(o,ks)=>ks.every(k=>o[k]===false);
 need(st.status==="PREPARED_SKYBOX_UNIFORM_PROBE"&&st.source_unique_global_names===33&&eq(st.source_lanes,{fragment:29,vertex:5})&&eq(st.coverage,r.uniform_probe_coverage),"probe_population");
 need(eq(st.coverage,{fragment:{eligible_source_lanes:29,source_named_rows:30,unsupported_shape_excluded:1},vertex:{eligible_source_lanes:5,engine_excluded:4,source_named_rows:15,unsupported_shape_excluded:6}}),"coverage");
 need(r.status==="OBSERVED_SKYBOX_UNIFORM_DIAGNOSTIC_ANDROID"&&r.phase==="complete"&&["actual_guest_renderer","measurement_complete","all_diagnostic_scalar_vector_lanes_exact","uniform_probe_api_readback_exact","uniform_probe_control_exact","uniform_probe_restore_exact","authored_sky_controls_exact","authored_sky_rollback_exact","clean_exit","clear_control_exact","custom_cube_positive_control_exact","source_material_loaded_exact"].every(k=>r[k]===true),"probe_positive");
 need(none(r,["XAPK","game_runtime","physical_phone","original_numeric_values_verified","original_payload_exported","source_exact_buffer_layout_verified","source_program_uniform_delivery_verified","source_sky_raster_clearly_nonclear","white_mesh_repair_verified"]),"probe_scope");
 for(const [k,n] of [["vertex",5],["fragment",29]])need(eq(r.uniform_probe_stage_counts[k],{all_three_expected_exact:n,exact_a:n,exact_a_rollback:n,exact_b:n,gpu_changed:n,repeat_exact:n,rollback_exact:n,source_lanes:n}),"probe_aba");
 need(r.source_finite_pixels===1528&&r.source_dual_clear_independent_pixels===1528&&r.source_both_clear_baselines_changed_pixels===1536&&r.source_probe_original_cube_comparison===false,"source_baseline");
 need(u.status==="OBSERVED_SKYBOX_UNIFORM_MEMBER_LOADS"&&u.measurement_complete===true&&none(u,["descriptor_encoding_calibrated","actual_numeric_values_verified","actual_uniform_delivery_verified","output_dependency_or_runtime_reachability_verified","game_runtime","physical_phone","white_mesh_repair_verified","XAPK"])&&u.descriptor_encoding_candidates.length===0,"descriptor_scope");
 need(eq(Object.keys(u.authored_calibration_counts).sort(),["binding","binding16_set","binding24_set","binding8_set","set16_binding","set24_binding","set8_binding","tag08_set0_low8"])&&Object.values(u.authored_calibration_counts).every(x=>eq(x,{expected:21,missing:21,shared_distinct_occurrences:0})),"encoding_failure");
 for(const [side,n,b,c] of [["vertex",15,102,38],["fragment",30,120,89]]){
  const x=u.stage_loads[side];need(eq(x.original_before,x.original_after)&&eq(x.actual_before,x.actual_after)&&x.original_before.distinct_direct_uniform_members===n&&x.actual_before.distinct_direct_uniform_members===n&&x.original_before.direct_uniform_member_load_sites===b&&x.actual_before.direct_uniform_member_load_sites===c,"load_sites");
  const rows=u.source_comparisons[side];need(rows.length===3&&rows.every(q=>eq(q,rows[0])),"load_variant_replay");
  const gs=Object.values(rows[0]);need(sum(gs.map(g=>g.original_named_rows))===n&&sum(gs.map(g=>g.original_direct_load))===n&&sum(gs.map(g=>g.original_retained_direct_load))===n&&sum(gs.map(g=>g.encoding_unproved))===n-(side==="fragment"?1:0)&&sum(gs.map(g=>g.unsupported_shape||0))===(side==="fragment"?1:0),"source_member_scope");
 }
 need(cal.run_id===47645831463&&cal.conclusion==="success"&&cal.observation.stage_calibration.calibrated_shapes===5,"prior_shapes");
 need(stages.length===3&&stages.every(q=>eq(q,stages[0])),"prior_staging_layout_replay");
 const {input_roles_diagnostic:d,...prev}=roles;
 need(sink.run===47646818535&&sink.conclusion==="success"&&sink.static_sink_association_verified===true&&sum(sink.controls_passed)===322&&eq(prev,sink.observed)&&roles.providers_read===151,"sink_replay");
 need(none(roles,["actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified","XAPK"]),"roles_scope");
 need(eq(d.sites.map(s=>[s.group,s.focus]),[[0,8],[1,3],[1,4],[1,5]])&&d.sites.every(s=>s.slots.length===3),"site_population");
 const scalar=d.sites[0].slots,vec=d.sites.slice(1).map(s=>s.slots);
 need(vec.every(s=>eq(s,vec[0])),"vector_detail_replay");
 need(eq(scalar.map(s=>[s.kind,s.expected_type,s.type_match,s.reference_role,s.arithmetic_kind]),[[8,1,2,0,0],[5,1,2,1,0],[6,1,2,5,0]])&&eq(vec[0].map(s=>[s.kind,s.expected_type,s.type_match,s.reference_role,s.arithmetic_kind]),[[6,2,2,11,0],[8,2,2,0,0],[9,1,0,0,3]]),"role_types");
 const locals=[scalar[0],...vec.map(s=>s[1])];need(eq(locals.map(s=>s.local_stores),[3,1,1,1])&&locals.every(s=>s.local_entry===0&&s.local_outcome===7&&s.verified_stores===s.local_stores&&sum(s.store_kinds)===s.local_stores&&s.store_roles[0]===s.local_stores&&sum(s.store_roles)===s.local_stores&&s.store_kinds[0]===1),"local_store_bounds");
 need(eq(scalar[0].store_kinds,[1,0,0,0,0,0,0,0,0,2])&&vec.every(s=>eq(s[1].store_kinds,[1,0,0,0,0,0,0,0,0,0])),"local_untraced");
 need(prior.run===47637911306&&prior.conclusion==="success"&&prior.totals.combined_reciprocal===6519&&prior.totals.combined_frontier===6520&&prior.totals.unresolved_frontier===1,"frontier_prior");
 need(gap.status==="OBSERVED_ORIGINAL_FRONTIER_UNAVAILABLE_SIZE_CENSUS"&&gap.byte_limit===8388608&&gap.frontier===6520&&gap.prior_reciprocal===6519&&gap.unresolved===1&&gap.route===1&&gap.scene_count===3&&gap.selected_endpoints===1&&gap.exact_prior_nonchild_aggregate_replayed===true&&gap.original_export_unchanged===true&&none(gap,["full_transform_stream_repeated","residual_component_audit_repeated","original_scene_loaded","projection_authorized","whole_frontier_verified","device","production","XAPK"]),"frontier_scope");
 need(eq(gap.reason_columns,["empty","cumulative_overflow","long_line","available"])&&eq(gap.census,{body_bytes:13844894,line_count:694243,long_lines:0,max_line_bytes:80,reason:1})&&gap.census.body_bytes>gap.byte_limit,"overflow_census");
 return {uniform:{classification:"AUTHORED_SOURCE_NAME_CONSUMPTION_ONLY",stage_lanes:34,distinct_names:33,all_aba_exact:34,original_shader_delivery:false},loads:{classification:"STATIC_LOADS_DESCRIPTOR_MAPPING_UNCALIBRATED",original_distinct_stage_members:45,rebuilt_distinct_stage_members:45,encoding_candidates:0},roles:{classification:"STATIC_INPUT_TYPE_AND_STORE_CENSUS",exact_input_types:9,untyped_arithmetic_slots:3,verified_local_store_observations:6,local_slots_with_untraced_operand:4},frontier:{classification:"CUMULATIVE_DOCUMENT_OVERFLOW_ONLY",body_bytes:gap.census.body_bytes,limit:gap.byte_limit,excess_bytes:gap.census.body_bytes-gap.byte_limit,unresolved:1}};
}
function controls(a){audit(a);let n=1;const bad=fn=>{const b=JSON.parse(JSON.stringify(a));fn(b);let f=false;try{audit(b)}catch{f=true}need(f,"negative");n++};
 bad(b=>b[0].source_unique_global_names=34);bad(b=>b[1].uniform_probe_stage_counts.fragment.rollback_exact--);bad(b=>b[1].source_program_uniform_delivery_verified=true);bad(b=>b[1].source_finite_pixels=1536);
 bad(b=>b[2].descriptor_encoding_candidates.push("binding"));bad(b=>b[2].authored_calibration_counts.binding.missing--);bad(b=>b[2].stage_loads.vertex.actual_after.distinct_direct_uniform_members--);bad(b=>b[2].source_comparisons.fragment[0].unresolved_owner.encoding_unproved++);
 bad(b=>b[4].input_roles_diagnostic.sites[0].slots[0].verified_stores--);bad(b=>b[4].input_roles_diagnostic.sites[1].slots[2].type_match=2);bad(b=>b[4].input_roles_diagnostic.sites[2].slots[1].local_outcome=4);bad(b=>b[4].runtime_reachability_verified=true);
 bad(b=>b[5].census.reason=2);bad(b=>b[5].census.long_lines=1);bad(b=>b[5].whole_frontier_verified=true);bad(b=>b[5].census.body_bytes=b[5].byte_limit);bad(b=>b[6].totals.unresolved_frontier=0);bad(b=>b[8][1][1].all_named_image_graphs_exact=false);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==9)throw Error("usage: [--controls] uniform-stage.json uniform-runtime.json loads.json gt-sink-receipt.json gt-roles.json gt-gap.json gt-residual-receipt.json wm-prior-stage-receipt.json three-stage-layout-pairs.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
