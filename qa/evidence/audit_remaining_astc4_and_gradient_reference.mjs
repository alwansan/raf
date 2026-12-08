// Independently classify bounded aggregate receipts. No original assets or pixel payloads.
import fs from 'node:fs';
function equal(a,b){if(a===b)return true;if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;const ka=Object.keys(a).sort(),kb=Object.keys(b).sort();return ka.length===kb.length&&ka.every((k,i)=>k===kb[i]&&equal(a[k],b[k]));}
function need(v,msg){if(!v)throw Error(msg)}
function compareRaster(row,old){
 const pairs=[["ETC","PACKED"],["ETC","ASTC4"],["PACKED","ASTC4"]],N=16384;
 const uint=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max;
 need(row.view===old.view&&equal(row.baseline,old.baseline)&&equal(row.comparisons[0],old.comparisons[0]),"historical exact counters");
 need(row.comparisons.length===3,"pair population");
 const metrics=[row.baseline,row.comparisons[0].second_metrics,row.comparisons[1].second_metrics];
 need(equal(metrics[2],row.comparisons[2].second_metrics),"same ASTC4 raster metrics");
 for(let i=0;i<3;i++){
  const p=row.comparisons[i],z=p.coverage,a=metrics[i===2?1:0],b=metrics[i===0?1:2];
  const n=p.changed_rgb_positions,s=p.max_rgb_error_sum,g=p.max_rgb_error_gt32_positions;
  need(equal([p.first,p.second],pairs[i]),"pair identity");
  need(uint(n,N)&&uint(g,n)&&uint(s,255*N)&&s>=n+32*g&&s<=32*n+223*g,"bounded error counts");
  need(z.dual_background_union_mask_equal===true&&z.baseline_only_union===0&&z.candidate_only_union===0&&z.baseline_union===z.candidate_union&&z.baseline_union===z.union_intersection&&uint(z.baseline_union,N)&&n<=z.baseline_union,"coverage arithmetic");
  need(z.baseline_black_on_black_recovered+a.contribution===z.baseline_union&&z.candidate_black_on_black_recovered+b.contribution===z.candidate_union,"two-clear RGB contribution");
  need(["chromatic_same_pixel","black_same_pixel","unobserved","other"].reduce((sum,k)=>sum+z["baseline_white_to_candidate_"+k],0)===a.exact_white,"white partition");
  need(b.magenta_like===0,"magenta");
 }
 need(row.comparisons[0].coverage.candidate_union===row.comparisons[1].coverage.candidate_union&&row.comparisons[0].coverage.candidate_union===row.comparisons[2].coverage.candidate_union,"same three union size");
 for(const key of ["changed_rgb_positions","max_rgb_error_sum"]){
  const x=row.comparisons.map(v=>v[key]);
  need(x.every((v,i)=>v<=x[(i+1)%3]+x[(i+2)%3]),"triangle "+key);
 }
 return true;
}
function auditWM(q,old){
 const shapes={0:[1024,11,5592404,1398128,7,4],1:[256,9,349524,87408,9,3],2:[1024,11,5592404,1398128,10,3],3:[512,10,1398100,349552,10,3]};
 const i=q.case_index;need(i===old.case_index&&Object.hasOwn(shapes,i),"case");
 const [dim,mips,native,astc,depth,slots]=shapes[i];
 let n=0,c=0;for(let j=0;j<mips;j++){const w=Math.max(1,dim>>j);n+=w*w*4;c+=Math.ceil(w/4)**2*16;}
 need(n===native&&c===astc&&q.native_bytes===n&&q.astc4_compressed_bytes===c,"mip byte arithmetic");
 need(q.status===(i===2?"OBSERVED_TARGETED_ASTC4_NORMAL_BINDING_CONTRAST":"OBSERVED_REMAINING_ASTC4_NORMAL_BINDING_CONTRAST")&&q.phase==="complete"&&q.private_frames===64&&["clean_exit","repeat_rollback_exact","only_normal_binding_changed","historical_native_contrast_exact","baseline_historical_counters_exact","transport_clean_exit","transport_four_input_byte_comparisons","transport_raster_pulled"].every(k=>q[k]===true),"terminal flags");
 need(["XAPK","game_runtime","physical_phone","white_mesh_repair_verified","original_lighting_verified","original_shader_sampling_semantics_verified","actual_engine_selected_module_pairs_verified","original_payload_exported"].every(k=>q[k]===false),"claim boundaries");
 const g=q.guest_progress;need(g.guest_status==="OBSERVED"&&g.guest_phase==="complete"&&g.frames_written===64&&g.partial_arms.length===4&&["astc4_texture_supported","astc4_sample_supported","normal_slot_observed","normal_dimensions_exact","normal_unique_slot_exact","normal_source_sampler_exact","normal_packed_exact","normal_astc4_exact","normal_rollback_exact","only_normal_binding_changed","all_bundles_unloaded","sampler_filter_exact","sampler_aniso_exact","sampler_bias_exact","sampler_wrap_u_exact","sampler_wrap_v_exact","sampler_wrap_w_exact"].every(k=>g[k]===true),"guest progress");
 need(g.partial_arms.every((a,k)=>a.name===["ETC","PACKED","ASTC4","ETC_rollback"][k]&&a.captured_frames===16&&a.hierarchy_depth===depth&&a.nonnull_exact===slots&&a.null_exact===9-slots&&a.texture_partition===slots&&a.texture_shapes_exact===slots&&a.uv_exact===9&&a.exposed_slot_rows===9&&["scene_valid_before","scene_loaded_before","scene_active_exact","scene_unloaded","geometry_counts_exact","bindings_stable","bundle_sha_exact","shader_partition_exact"].every(k=>a[k]===true)&&((a.scene_already_active===true&&a.scene_activation_attempted===false&&a.scene_activation_returned_true===false)||(a.scene_already_active===false&&a.scene_activation_attempted===true&&a.scene_activation_returned_true===true))),"guest arms");
 need(q.views.length===2&&old.views.length===2,"views");
 q.views.forEach((v,j)=>{need(v.view===j,"view order");compareRaster(v,old.views[j])});
 return true;
}
function classifyGT(meta,editor){
 const bounded=Array.isArray(meta.inputsystem_response_reference_counts)&&meta.inputsystem_response_reference_counts.length===2&&meta.inputsystem_response_reference_counts.every(n=>Number.isInteger(n)&&n>=0&&n<=30000);
 need(bounded,"reference count schema");
 const [seen,candidate]=meta.inputsystem_response_reference_counts;
 need(meta.candidate_reference_absence_observed===(seen>0&&candidate===0),"reference observation consistency");
 need(meta.scope==="isolated_original_asset_import_proven_auto_reference_meta_projection"&&meta.original_dlls_exact===21&&meta.noncandidate_metas_exact===20&&["prior_causal_compile_effect_replayed","candidate_meta_exact_one_bit_projection","all_21_metadata_inputs_pinned","strict_package_byte_gate_unchanged"].every(k=>meta[k]===true),"metadata admission");
 need(["production","device","XAPK"].every(k=>meta[k]===false&&editor[k]===false)&&editor.full_scene_import_verified===false&&editor.runtime_reachability_verified===false,"GT boundary");
 need(editor.original_export_unchanged===true&&editor.original_private_unchanged===true,"source rehash");
 const imported=editor.active_gradient_import_verified===true;
 const f=editor.flags,c=editor.counts;
 if(imported)need(editor.editor_outcome==="success"&&editor.editor_guard===true&&editor.editor_result_present===true&&editor.input_drift===0&&editor.destination_kind===1&&editor.managed_dlls_rehashed===21&&editor.external_dependencies===33&&c.arrays===3&&["gradients","colorCountExact","alphaCountExact","modeExact","colorValuesExact","alphaValuesExact","colorTimesQuantizedExact","alphaTimesQuantizedExact"].every(k=>c[k]===9),"actual import arithmetic");
 need(editor.unchanged_export_script_binding_verified===(imported&&f.originalPointerUnchanged===true)&&editor.diagnostic_remap_only===(imported&&f.projectionPointerChanged===true)&&!(editor.unchanged_export_script_binding_verified&&editor.diagnostic_remap_only),"pointer classification");
 const versions=meta.requested_package_versions_exact;
 need(Array.isArray(versions)&&versions.length===3&&versions.every(x=>typeof x==="boolean"),"package version schema");
 const referenceIsolation=seen>0&&candidate===0;
 const packageVersions=versions.every(Boolean);
 return {imported,referenceIsolation,packageVersions,isolatedOriginalAssetWithReferenceIsolation:imported&&referenceIsolation&&packageVersions&&editor.unchanged_export_script_binding_verified===true,fullGame:false};
}
export { auditWM, classifyGT };
const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
if(input.wm){const old=new Map(input.historical.map(x=>[x.case_index,x]));for(const q of input.wm){auditWM(q,old.get(q.case_index));console.log('PASS WM case '+q.case_index);}}
if(input.gt)console.log(JSON.stringify(classifyGT(input.gt.meta,input.gt.editor)));
