import fs from 'node:fs';
// Independent effective builtin float/extra texenv and residual descriptor audit. Prior aggregate verifier snapshot; no raw source values, shader bytecode or runtime proof.
function builtinAudit(prior,s,o){
 const c={},n=(x,m=1e9)=>Number.isSafeInteger(x)&&x>=0&&x<=m,sum=a=>a.reduce((a,b)=>a+b,0),yes=(o,k)=>k.every(f=>o?.[f]===true),no=(o,k)=>k.every(f=>o?.[f]===false);
 const eq=(a,b)=>a===b||!!a&&!!b&&typeof a==='object'&&typeof b==='object'&&Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&eq(a[k],b[k]));
 c.prior=prior?.all_five_exact_builtin_resource_identities===true&&prior.all_five_builtin_metadata_exact===false;
 c.scope=s?.status==='STAGED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION'&&s.phase==='complete'&&s.source_unchanged===true&&s.actual_unity===false&&s.material_count===2&&s.shader_count===3&&s.material_renderer_slots===4&&s.shader_native_material_links===148&&s.shader_renderer_slot_weight===8177&&s.source_material_shader_known===1&&s.source_material_slots===10&&s.source_shader_passes===29&&s.source_shader_properties===52&&o?.status==='OBSERVED_ORIGINAL_BUILTIN_RESOURCE_ADMISSION'&&o.phase==='complete'&&yes(o,['actual_observed','all_five_exact_builtin_resource_identities','reference_asset_reopened','serialized_pointers_exact','settings_restored','source_unchanged'])&&no(o,['all_five_builtin_metadata_exact','builtin_shader_program_equivalence_verified','original_runtime_rendering_verified','production','device','XAPK','original_identifiers_exported','original_payload_exported'])&&no(s,['production','device','XAPK','original_identifiers_exported','original_payload_exported']);
 const mats=o?.rows?.materials,sh=o?.rows?.shaders,src=s?.source_program_census;
 c.population=Array.isArray(mats)&&mats.length===2&&Array.isArray(sh)&&sh.length===3&&Array.isArray(src)&&src.length===3;
 if(!c.population)return {checks:c,measurement_admitted:false};
 c.replay=eq(prior.counts,o.counts)&&['materials','shaders'].every(k=>o.rows[k].every((r,i)=>Object.entries(prior.rows[k][i]).every(([f,v])=>eq(r[f],v))));
 const flds=[['colorDiff','savedColorsExact'],['floatDiff','savedFloatsExact'],['intDiff','savedIntsExact'],['textureDiff','savedTexenvExact']],totals={};
 c.material=mats.every((r,i)=>r.ordinal===i&&r.identity&&r.resolved&&!r.exception&&r.metadata_exact===false&&flds.every(([k,flag])=>{const d=r.field_differences?.[k];if(!d||d.readable!==true||!['source','actual','exact','missing','extra','drift','unreadable','nonnull','uvDrift'].every(f=>n(d[f],4096)))return false;
 const ok=d.source===d.missing+d.exact+d.drift+d.unreadable&&d.actual===d.extra+d.exact+d.drift+d.unreadable&&d.nonnull<=d.drift&&d.uvDrift<=d.drift&&r[flag]===(d.exact===d.source&&d.exact===d.actual);
 totals[k]??={source:0,actual:0,exact:0,missing:0,extra:0,drift:0,unreadable:0};for(const f of Object.keys(totals[k]))totals[k][f]+=d[f];return ok;}));
 c.materialPopulation=c.material&&totals.textureDiff.source===s.source_material_slots&&sum(mats.map(r=>r.renderer_slot_weight))===4&&mats.filter(r=>r.shaderKnown).length===1;
 const topology=[],program=[];
 c.shaders=sh.every((r,i)=>{const p=src[i],q=p.program;const a=r.actual_serialized_pass_counts,b=p.source_pass_counts;
 if(r.ordinal!==i||p.ordinal!==i||!eq(r.source_program_census,q)||!eq(r.source_pass_counts,b)||!eq(r.source_normal_pass_counts,p.source_normal_pass_counts)||!Array.isArray(a)||!Array.isArray(b)||a.length!==2||b.length!==2||!a.every(x=>n(x,4096))||!b.every(x=>n(x,4096))||!eq(p.source_normal_pass_counts,b)||p.source_pass_type_counts?.['0']!==sum(b)||Object.keys(p.source_pass_type_counts).length!==1)return false;
 topology.push({ordinal:i,source:b,editor:a,deltas:a.map((x,j)=>x-b[j]),active_pass_count:r.active_pass_count});
 program.push({ordinal:i,weight:r.renderer_slot_weight,stage_rows:q.strict_stage_rows,exact_pairs:q.strict_exact_pairs,unpaired_rows:q.strict_unpaired_rows,distinct_programs:q.strict_distinct_programs});
 return yes(r,['identity','resolved','supported','noErrors','propertyNamesTypesExact','propertyFlagsExact','propertyDefaultsExact','topology_read'])&&no(r,['exception','topology_exception','topologyExact','metadata_exact'])&&r.topology_state==='serialized_pass_count_difference'&&!eq(a,b)&&n(r.active_pass_count,4096)&&a.includes(r.active_pass_count)&&r.renderer_slot_weight===p.renderer_slot_weight&&yes(q,['census_observed','strict_inventory_observed'])&&q.table_state==='d3d11_table_observed'&&['strict_stage_rows','strict_exact_pairs','strict_unpaired_rows','strict_distinct_programs','distinct_linked_programs'].every(f=>n(q[f]))&&q.strict_stage_rows===2*q.strict_exact_pairs+q.strict_unpaired_rows&&q.strict_stage_rows===q.stage_counts.progVertex+q.stage_counts.progFragment&&q.strict_stage_rows===q.link_states.linked_exact_stage_dxbc&&q.strict_exact_pairs===q.route_states.unique_linked_vertex_fragment&&q.strict_unpaired_rows===q.route_states.unpaired_permutation&&q.strict_distinct_programs===q.distinct_linked_programs&&q.strict_distinct_programs<=q.strict_stage_rows;});
 c.programPopulation=c.shaders&&sum(src.map(r=>r.renderer_slot_weight))===8177&&sum(src.map(r=>sum(r.source_pass_counts)))===29;
 const admitted=Object.values(c).every(v=>v===true);
 return {checks:c,measurement_admitted:admitted,builtin_metadata_exact:false,field_totals:totals,topology,program,total_stage_rows:sum(program.map(x=>x.stage_rows)),total_exact_pairs:sum(program.map(x=>x.exact_pairs)),total_unpaired_rows:sum(program.map(x=>x.unpaired_rows)),original_game_proved:false};
}
function auditWM(s,o,priorCompile){
 const c={},yes=(x,k)=>k.every(f=>x?.[f]===true),no=(x,k)=>k.every(f=>x?.[f]===false),eq=(a,b)=>a===b||!!a&&!!b&&typeof a==='object'&&typeof b==='object'&&Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&eq(a[k],b[k]));
 c.stage=s?.status==='PREPARED_TRACED_EXPORTED_RENDERER_SUBSET'&&s.phase==='complete'&&yes(s,['subset_staged','source_candidate_same_run_exact','source_owners_rehashed','final_export_input_rehashed','mesh_geometry_exact','texture_export_closure_verified'])&&s.final_export_input_files===20&&s.ordered_material_edges_exact===3&&s.subset_exact_asset_files===30&&s.subset_meshes===1&&s.subset_materials===3&&s.subset_textures===10&&s.subset_counts?.scene_documents===12&&s.subset_counts?.renderer_filter_yaml_exact===true&&s.subset_counts?.pruned_components===5&&s.subset_counts?.pruned_child_edges===32&&s.subset_renderer_trace?.required_keys===3&&s.subset_renderer_trace?.uniquely_traced_keys===3&&s.subset_renderer_trace?.ambiguous_selected_keys===0&&s.subset_renderer_trace?.missing_selected_keys===0;
 c.boundary=no(s,['full_original_scene_import_verified','full_physical_identity_gate','full_scene_dependency_closure_verified','full_texture_payload_verified','exported_world_transform_verified','subset_original_full_scene','game_runtime','physical_phone','white_mesh_repair_verified','original_payload_exported','XAPK'])&&no(o,['full_original_scene_import_verified','source_world_runtime_verified','game_runtime','physical_phone','white_mesh_repair_verified','original_payload_exported','XAPK']);
 c.compiler=priorCompile.compiler_admitted===true;c.replay=priorCompile.prior_fields_compared===50&&priorCompile.prior_field_drift.length===0;
 c.hierarchy=s.exported_hierarchy_observation?.local_trs_vectors_exact===12&&s.exported_hierarchy_observation?.local_trs_vectors_expected===15&&s.exported_hierarchy_observation?.world_matrix_within_tolerance===true;
 const a=o?.arms;c.armScope=Array.isArray(a)&&a.length===3&&a.every((r,i)=>r.name===['A','B','A_rollback'][i]);
 c.arms=c.armScope&&a.every(r=>yes(r,['scene_loaded','renderer_anchor_exact','filter_anchor_exact','scene_guid_exact','mesh_identity_exact','geometry_counts_exact','active_layer_exact','world_matrix_within_tolerance','tracked_asset_bytes_exact','candidate_shader_supported'])&&r.candidate_shader_error===false&&r.hierarchy_depth===5&&Number.isSafeInteger(r.local_trs_vectors_exact)&&r.local_trs_vectors_exact>=0&&r.local_trs_vectors_exact<=15&&r.ordered_materials_exact===3&&r.shader_references_exact===3&&eq(r.shader_slot_exact,[true,true,true])&&r.saved_keyword_rows_exact===3&&r.texture_slot_rows_expected===27&&r.texture_slot_rows_exact===27&&r.physical_texture_targets_exact===10);
 c.rollback=c.armScope&&eq(a[0],{...a[2],name:'A'})&&o.rollback_bytes_exact===true&&o.private_payload_unchanged===true;
 c.receipt=o?.status==='OBSERVED_TRACED_RENDERER_SUBSET_EDITOR_IMPORT_ABA'&&o.phase==='complete'&&o.editor_phase==='complete'&&o.editor_failure_category===null&&o.actual_editor_child_exit===0&&yes(o,['unity_scene_subset_import_verified','actual_material_shader_aba_verified']);
 return {checks:c,subset_import_admitted:Object.values(c).every(v=>v===true),original_scene_import_proved:false,android_draw_proved:false};
}
function auditBuiltin(p,o,base){
 const c={},n=(x,max)=>Number.isSafeInteger(x)&&x>=0&&x<=max,eq=(a,b)=>a===b||!!a&&!!b&&typeof a==='object'&&typeof b==='object'&&Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&eq(a[k],b[k]));
 c.base=base.measurement_admitted===true;c.replay=Object.entries(p).every(([k,v])=>k==='rows'||eq(o[k],v))&&['materials','shaders'].every(k=>p.rows[k].length===o.rows[k].length&&p.rows[k].every((r,i)=>Object.entries(r).every(([f,v])=>eq(o.rows[k][i][f],v))));
 const allowed=['absent','forwardbase','forwardadd','shadowcaster','deferred','meta','motionvectors','depthonly','depthnormals','always','vertex','vertexlm','vertexlmrgbm','prepassbase','prepassfinal','other'];let states={},details=[],ok=true;
 for(const [i,r] of o.rows.shaders.entries()){
  if(r.pass_descriptor_read!==true||r.pass_descriptor_exception!==false||!Array.isArray(r.pass_descriptor_alignment)||r.pass_descriptor_alignment.length!==2){ok=false;continue;}
  for(const [j,a] of r.pass_descriptor_alignment.entries()){
   const sc=r.source_pass_counts[j],ac=r.actual_serialized_pass_counts[j];
   if(a.source_count!==sc||a.actual_count!==ac||ac!==sc+1||!n(a.exact_candidates,ac)||!n(a.casefold_candidates,ac)||a.exact_candidates>a.casefold_candidates){ok=false;continue;}
   const state=a.exact_candidates===1?'unique_exact_single_insertion':a.exact_candidates>1?'ambiguous_exact_single_insertion':a.casefold_candidates===1?'unique_casefold_only_single_insertion':a.casefold_candidates>1?'ambiguous_casefold_single_insertion':'no_single_insertion_alignment';
   if(a.state!==state)ok=false;
   if(state.startsWith('unique_')){if(!n(a.extra_ordinal,ac-1)||!allowed.includes(a.extra_light_mode_class)||typeof a.extra_name_empty!=='boolean')ok=false;}
   else if(['extra_ordinal','extra_light_mode_class','extra_name_empty'].some(k=>Object.hasOwn(a,k)))ok=false;
   states[state]=(states[state]||0)+1;details.push({shader:i,subshader:j,...a});
  }
 }
 c.descriptors=ok&&details.length===6;
 const weights=o.rows.shaders.filter(r=>r.pass_descriptor_alignment?.length===2&&r.pass_descriptor_alignment.every(a=>a.state==='unique_exact_single_insertion'&&a.extra_light_mode_class==='meta'&&a.extra_ordinal===a.actual_count-1)).reduce((a,r)=>a+r.renderer_slot_weight,0);
 return {checks:c,measurement_admitted:Object.values(c).every(v=>v===true),states,details,weight_both_exact_trailing_meta:weights,original_program_equivalence_proved:false};
}
function auditEffective(prior,stage,o,baseAudit,alignmentAudit){
 const c={},n=(x,m)=>Number.isSafeInteger(x)&&x>=0&&x<=m,sum=(q,ks)=>ks.reduce((a,k)=>a+q[k],0);
 const trim={...o,rows:{materials:o.rows.materials.map(({missing_float_effective,extra_texenv_observations,...r})=>r),shaders:o.rows.shaders.map(r=>({...r,pass_descriptor_alignment:r.pass_descriptor_alignment.map(({residual_diagnostic,...a})=>a)}))}};
 const base=alignmentAudit(prior,trim,baseAudit(prior,stage,trim));
 c.prior=base.measurement_admitted===true;
 const fk=['identityUnproved','propertyAbsent','typeMismatch','exact','drift','unreadable'],dk=['defaultExact','defaultDrift','defaultUnreadable'],tk=['nullPointer','nonnullPointer','unreadable'],uk=['neutralUv','nonneutralUv','uvUnreadable'];
 const totals={missing:0,effective_exact:0,default_exact:0,extra:0,extra_null:0,extra_neutral:0};
 c.material=o.rows.materials.every(r=>{
  const f=r.missing_float_effective,t=r.extra_texenv_observations;
  if(!f||!t||f.observed!==true||t.observed!==true||!n(f.expected,4096)||!n(t.expected,4096)||f.expected!==r.field_differences.floatDiff.missing||t.expected!==r.field_differences.textureDiff.extra||!fk.concat(dk).every(k=>n(f[k],f.expected))||!tk.concat(uk).every(k=>n(t[k],t.expected)))return false;
  if(sum(f,fk)!==f.expected||sum(f,dk)!==f.exact+f.drift||sum(t,tk)!==t.expected||sum(t,uk)!==t.expected||(!r.shaderIdentity&&f.identityUnproved!==f.expected))return false;
  totals.missing+=f.expected;totals.effective_exact+=f.exact;totals.default_exact+=f.defaultExact;totals.extra+=t.expected;totals.extra_null+=t.nullPointer;totals.extra_neutral+=t.neutralUv;return true;
 });
 const residual=[];let valid=true;
 const modes=['absent','forwardbase','forwardadd','shadowcaster','deferred','meta','motionvectors','depthonly','depthnormals','always','vertex','vertexlm','vertexlmrgbm','prepassbase','prepassfinal','other'];
 for(const [i,r] of o.rows.shaders.entries())for(const [j,a] of r.pass_descriptor_alignment.entries()){
  if(a.state!=='no_single_insertion_alignment'){if(Object.hasOwn(a,'residual_diagnostic'))valid=false;continue;}
  const q=a.residual_diagnostic;if(!q||!n(q.minimum_descriptor_mismatches,a.source_count)||q.minimum_descriptor_mismatches===0||!n(q.minimum_candidates,a.actual_count)||q.minimum_candidates===0){valid=false;continue}
  const keys=['candidate_extra_ordinal','candidate_extra_light_mode_class','name_only_mismatches','mode_only_mismatches','both_mismatches'];
  if(q.minimum_candidates===1){if(q.state!=='unique_minimum'||!n(q.candidate_extra_ordinal,a.actual_count-1)||!modes.includes(q.candidate_extra_light_mode_class)||!keys.slice(2).every(k=>n(q[k],q.minimum_descriptor_mismatches))||sum(q,keys.slice(2))!==q.minimum_descriptor_mismatches)valid=false;}
  else if(q.state!=='ambiguous_minimum'||keys.some(k=>Object.hasOwn(q,k)))valid=false;
  residual.push({shader:i,subshader:j,...q});
 }
 c.residual=valid&&residual.length===2;
 c.population=totals.missing===5&&totals.extra===3;
 const admitted=Object.values(c).every(v=>v===true);
 return {checks:c,measurement_admitted:admitted,totals,residual,all_missing_floats_effectively_exact:admitted&&totals.effective_exact===totals.missing,all_extra_texenv_null_neutral:admitted&&totals.extra_null===totals.extra&&totals.extra_neutral===totals.extra,builtin_full_metadata_proved:false,original_runtime_proved:false};
}
const a=process.argv.slice(2);try{if(a.length!==3)throw Error('usage');const r=auditEffective(...a.map(p=>JSON.parse(fs.readFileSync(p,'utf8'))),builtinAudit,auditBuiltin);console.log(JSON.stringify(r,null,2));process.exitCode=r.measurement_admitted?0:2;}catch{console.log(JSON.stringify({measurement_admitted:false}));process.exitCode=2;}
