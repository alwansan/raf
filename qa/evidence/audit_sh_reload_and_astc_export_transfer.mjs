// Aggregate-only, exact historical receipts required. No original asset or ZIP access.
import fs from 'node:fs';
function need(v,m){if(!v)throw Error(m)}
function equal(a,b){if(a===b)return true;if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;const ka=Object.keys(a).sort(),kb=Object.keys(b).sort();return ka.length===kb.length&&ka.every((k,i)=>k===kb[i]&&equal(a[k],b[k]));}
function auditSH(q,p){
 const f="paired_member_private_reload_diagnostic",old="paired_member_private_store_diagnostic";
 need(q.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_PRIVATE_RELOAD_DIAGNOSTIC"&&q.phase==="complete"&&q.prior_member_private_store_exact_replay===true&&q.paired_member_private_reload_stage_pairs===8&&q.stage_reports.length===8,"terminal");
 const replay={...q,status:p.status,stage_reports:q.stage_reports.map(x=>Object.fromEntries(Object.entries(x).filter(([k])=>k!==f)))};
 for(const k of ["prior_member_private_store_exact_replay","paired_member_private_reload_stage_pairs","paired_member_private_reload_totals"])delete replay[k];
 need(equal(replay,p),"prior replay");
 const counts=["candidate_members","compared_member_pairs","cpu_traced_loads","unity_traced_loads","equal_extended_signature_multisets","differing_extended_signature_multisets"],pres=["prior_terminal","prior_memory","extended_terminal","residual"],occ=["admitted_store","rejected_store","historical_reload","followed_reload","changed_load","admitted_load","rejected_load"],flags=["component_survival_verified","control_feasibility_verified","output_causality_verified","runtime_binding_verified","semantic_identity_verified"];
 const t=q.paired_member_private_reload_totals,recomputed={};for(const k of counts)recomputed[k]=0;
 for(const side of ["cpu","unity"]){for(const k of pres)recomputed[side+"_"+k+"_presence"]=Array(8).fill(0);for(const k of occ)recomputed[side+"_"+k+"_occurrences"]=0;}
 for(const r of q.stage_reports){
  const z=r[f],o=r[old];
  need(flags.every(k=>z[k]===false)&&equal(z.residual_categories,["access_chain","pointer_copy","pointer_call","pointer_phi_select","load_store_other_shape","entry_or_annotation","memory_copy_atomic","other"])&&equal(z.terminal_categories,["dead_end","direct_output_store","direct_local_store","other_store","control_use","return_use","unsupported_use","budget_or_cycle"]),"schema");
  need(counts.every(k=>Number.isInteger(z[k])&&z[k]>=0&&z[k]<=500000)&&z.candidate_members===o.candidate_members&&z.compared_member_pairs===o.compared_member_pairs&&z.equal_extended_signature_multisets+z.differing_extended_signature_multisets===z.compared_member_pairs,"partition");
  for(const side of ["cpu","unity"]){
   const n=z[side+"_traced_loads"],e=o[side+"_edge_presence"],v=Object.fromEntries(occ.map(k=>[k,z[side+"_"+k+"_occurrences"]])),res=z[side+"_residual_presence"];
   need(n===o[side+"_traced_loads"]&&equal(z[side+"_prior_terminal_presence"],o[side+"_terminal_presence"])&&equal(z[side+"_prior_memory_presence"],o[side+"_memory_presence"]),"prior trace");
   need(pres.every(k=>z[side+"_"+k+"_presence"].length===8&&z[side+"_"+k+"_presence"].every(a=>Number.isInteger(a)&&a>=0&&a<=n))&&Object.values(v).every(a=>Number.isInteger(a)&&a>=0&&a<=10000000),"bounds");
   need(v.admitted_load===e[0]&&v.rejected_load===e[2]&&v.admitted_store>=e[0]&&v.rejected_store>=e[2]&&v.historical_reload===o[side+"_candidate_reload_occurrences"]&&v.followed_reload<=v.historical_reload&&v.changed_load<=v.admitted_load&&res.every(a=>a<=e[2])&&res.reduce((a,b)=>a+b,0)>=e[2],"boundary");
   const a=side==="cpu"&&r.mask===3&&r.stage==="vertex"?15:0,b=side==="cpu"&&r.mask===3&&r.stage==="fragment"?12:0;
   need(v.admitted_store===a&&v.admitted_load===a&&v.historical_reload===a&&v.followed_reload===a&&v.changed_load===a&&v.rejected_store===b&&v.rejected_load===b&&equal(res,[b,0,0,0,0,0,0,0]),"observed split");
   const terminal=z[side+"_prior_terminal_presence"].slice();terminal[1]+=a;need(equal(terminal,z[side+"_extended_terminal_presence"]),"exact terminal addition");
   for(const k of pres)z[side+"_"+k+"_presence"].forEach((a,i)=>recomputed[side+"_"+k+"_presence"][i]+=a);for(const k of occ)recomputed[side+"_"+k+"_occurrences"]+=v[k];
  }
  for(const k of counts)recomputed[k]+=z[k];
 }
 need(Object.entries(recomputed).every(([k,v])=>equal(t[k],v))&&flags.every(k=>t[k]===false)&&equal(t.residual_categories,q.stage_reports[0][f].residual_categories)&&equal(t.terminal_categories,q.stage_reports[0][f].terminal_categories),"totals");
 need(t.cpu_followed_reload_occurrences===30&&t.cpu_changed_load_occurrences===30&&t.cpu_rejected_load_occurrences===24&&equal(t.cpu_residual_presence,[24,0,0,0,0,0,0,0])&&t.cpu_traced_loads===54&&t.unity_traced_loads===54&&t.compared_member_pairs===14&&t.differing_extended_signature_multisets===14,"actual aggregate");
 need(q.diagnostic_only===true&&q.admitted_layout_stages===0&&q.unsupported_layout_stages===8&&["production","device","XAPK","runtime_binding_verified","semantic_identity_verified","output_causality_verified","component_survival_verified","actual_runtime_descriptor_values_verified","actual_runtime_module_identity_verified"].every(k=>q[k]===false),"scope");return true;
}
function auditWM(s,stage,b,t,p){
 need(s.status==="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN"&&s.phase==="complete"&&s.private_bounded_export_created===true&&s.source_owners_rehashed===true&&s.new_sample_input_rehashed===true&&s.new_sample_input_verified===true&&s.historical_first_cohort_selection_reproduced===true,"source");
 need(["selected_material_identity_exact","selected_normal_identity_exact","material_saved_values_exact","source_export_texture_semantics_exact","selected_new_graphs","selected_new_materials","selected_new_meshes","normal_source_textures","source_sample_hierarchy_admitted"].every(k=>s[k]===4)&&s.selected_new_textures===13&&s.source_mips===41&&s.native_control_mips===82&&s.native_controls===8&&s.source_descriptor_pairs_admitted===s.source_descriptor_pairs_examined&&equal(s.source_descriptor_rejections,{}),"source population");
 need(equal(s.cases.map(x=>x.case_index),[0,1,2,3])&&equal(s.cases.map(x=>x.source_depth),[7,9,10,10])&&s.cases.every(x=>x.all_source_texture_roles_proven===false),"source limits");
 need(stage.status==="PREPARED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE"&&stage.source_stage_replayed===true&&stage.historical_cpu_metrics_exact===true&&stage.measurement_complete===false&&b.status==="OBSERVED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE"&&b.android_bundle_serialization_verified===true&&b.editor_status==="OBSERVED"&&b.editor_phase==="complete"&&b.measurement_complete===true&&b.historical_cpu_metrics_exact===true,"bundle");
 need(stage.rows.length===8&&b.rows.length===8&&stage.textures===8&&b.textures===8&&b.editor_rows===8&&b.payload_exact_textures===8&&b.sampler_exact_textures===8,"bundle population");
 let mips=0,bytes=0,astc4=0;for(let i=0;i<8;i++){const r=b.rows[i],a=stage.rows[i],c=Math.floor(i/2),block=i%2===0?4:6,dim=[1024,256,1024,512][c],m=[11,9,11,10][c];let n=0;for(let j=0;j<m;j++){const w=Math.max(1,dim>>j);n+=Math.ceil(w/block)**2*16;}need(r.case_index===c&&r.block===block&&r.mips===m&&r.levels_exact===m&&r.bytes===n&&r.payload_exact===true&&r.sampler_exact===true&&r.geometry_format_space_exact===true&&a.case_index===c&&a.block===block&&a.mips===m&&a.bytes===n&&a.historical_cpu_metrics_exact===true,"mip row");mips+=m;bytes+=n;if(block===4)astc4+=n;}
 need(mips===82&&stage.mips===mips&&b.levels_exact===mips&&stage.compressed_bytes===bytes&&b.compressed_bytes===bytes&&astc4===3233216,"mip totals");
 need(t.status==="OBSERVED_BOUNDED_ORIGINAL_NORMAL_NATIVE_TRANSFER_ABA"&&t.phase==="complete"&&["exact_rollback","other_files_unchanged","material_consumer_multiset_exact","b46_missing_multiset_unchanged"].every(k=>t[k]===true)&&["installed_native_types_exact","installed_payloads_exact","native_assets_added","material_pointer_changes"].every(k=>t[k]===4)&&t.selected_missing_slots===0&&t.original_normal_consumer_slots===5&&t.bounded_material_slots_scanned===7454&&t.protected_existing_asset_files===s.protected_existing_asset_files&&t.protected_existing_asset_files===27078,"transaction");
 need([s,stage,b,t].every(x=>x.XAPK===false&&x.game_runtime===false&&x.original_payload_exported===false)&&[s,t].every(x=>x.production_modified===false&&x.full_game_export_closed===false)&&["actual_game_import","full_game_fanout_verified","physical_phone"].every(k=>t[k]===false)&&["android_gpu_support_verified","filtered_sample_equivalence_verified","production_format_admitted","white_mesh_repair_verified"].every(k=>b[k]===false),"scope");
 need(equal(p.map(x=>x.case_index),[0,1,3])&&p.every(x=>x.private_frames===64&&x.repeat_rollback_exact===true&&x.historical_native_contrast_exact===true&&x.views.every(v=>v.comparisons[2].max_rgb_error_gt32_positions===0)),"prior raster");
 return {astc4Bytes:astc4,unchangedOriginalConsumerSlots:t.original_normal_consumer_slots-t.material_pointer_changes};
}
const x=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));if(x.sh){auditSH(x.sh.actual,x.sh.prior);console.log('PASS SH');}if(x.wm)console.log(JSON.stringify(auditWM(x.wm.source,x.wm.stage,x.wm.bundle,x.wm.transfer,x.wm.prior)));
