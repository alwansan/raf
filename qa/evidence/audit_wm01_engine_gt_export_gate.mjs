// Lab aggregate admission gates. No private values. GT mode is a future-result gate, not a result.
// node qa/evidence/audit_wm01_engine_gt_export_gate.mjs wm WM_LOG WM_KEYS_RECEIPT WM_POINTER_RECEIPT
// node qa/evidence/audit_wm01_engine_gt_export_gate.mjs gt GT_LOG GT_KEYS_RECEIPT
import {readFileSync} from 'node:fs';
function markers(log,name){return log.split("\n").filter(x=>x.includes(name+" {")).map(x=>JSON.parse(x.slice(x.indexOf(name+" {")+name.length+1)))}

function need(ok,label){if(!ok)throw Error(label)}

function auditWm(rows,prior,ptr){
 need(prior.run_id===47682438520&&prior.job_id===146186383568&&prior.head_sha==="50b9b61c674836c274377f39f446be6c02d3130e"&&prior.conclusion==="success"&&prior.observation.semantic_key_schema_verified===true&&prior.observation.literal_return_indices_all_in_bounds===true,"WM prior");
 need(ptr.run_id===47681481087&&ptr.job_id===146183314232&&ptr.head_sha==="b4a177de4efcca8e0628e793e9ae9527d91de3d8"&&ptr.conclusion==="success"&&ptr.observation.distinct_resolved_targets===1,"WM pointer prior");
 need(rows.length===2,"WM marker count");const [stage,r]=rows;
 const scope=["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"];
 need(rows.every(x=>scope.every(k=>x[k]===false))&&stage.status==="PREPARED_COLOR_NATIVE_REPLAY"&&stage.phase==="prepared"&&stage.source_semantics_verified===true&&stage.original_source_owners_rehashed===true&&stage.original_managed_files_rehashed===true&&stage.original_engine_evaluation_verified===false,"WM authenticated stage");
 if(r.status==="INCONCLUSIVE"){
  need(typeof r.failure_type==="string"&&r.failure_reason==="private_failure"&&!Object.hasOwn(r,"source_native_roundtrip")&&r.original_engine_evaluation_verified!==true,"WM no evaluation admission");
  return "PREPARED_SOURCE_ENGINE_REPLAY_INCONCLUSIVE";
 }
 need(r.status==="OBSERVED_COLOR_NATIVE_REPLAY"&&r.phase==="complete"&&r.measurement_complete===true&&r.engine_authored_control_passed===true&&r.engine_version==="2021.3.45f2"&&r.android_target_editor===true&&r.original_source_owners_rehashed===true&&r.original_managed_files_rehashed===true&&["actual_branch_selection_verified","original_scene_selected","original_runtime_numeric_value_verified","original_managed_execution_verified","original_scene_repair_verified"].every(k=>r[k]===false),"WM engine scope");
 need(["finite_gradient_samples","finite_curve_samples","identical_gradient_samples","identical_curve_samples"].every(k=>r[k]===51)&&["changed_gradient_intervals","changed_curve_intervals"].every(k=>Number.isInteger(r[k])&&r[k]>=0&&r[k]<=48),"WM sample partition");
 const native=r.source_native_roundtrip;need(Object.keys(native).sort().join(",")==="curves,gradients","WM native groups");
 let exact=true;
 for(const [name,kind] of [["gradients","gradient"],["curves","animation_curve"]]){
  const x=native[name],p=ptr.observation.pointer_rows.find(a=>a.terminal_category===kind).numeric_census;
  const bad=["missing_members","structural_mismatches","array_extent_mismatches","float_mismatches","integer_mismatches","other_mismatches"];
  need(Object.entries(x).every(([k,v])=>k==="all_source_members_exact"?typeof v==="boolean":Number.isSafeInteger(v)&&v>=0),"WM member count type");
  const ok=bad.every(k=>(x[k]||0)===0);need(x.all_source_members_exact===ok,"WM mismatch flag");
  if(ok)need(x.float_members===p.float_values&&x.integer_members===p.integer_or_bool_values&&(x.other_members||0)===(p.other_values||0),"WM complete source member coverage");
  exact=exact&&ok;
 }
 need(r.engine_native_roundtrip_exact===exact&&r.original_engine_evaluation_verified===exact,"WM admission equivalence");
 return exact?"EDITOR_NATIVE_MEMBER_ROUNDTRIP_AND_REPEATABLE_FIXED_GRID_ONLY":"EDITOR_EVALUATION_WITH_SOURCE_MEMBER_MISMATCH";
}

function auditGt(r,prior){
 need(prior.run===47682509939&&prior.job===146186599722&&prior.head==="29e436302d0034d38ffa6494ce390b214e6260a7"&&prior.conclusion==="success"&&prior.controls_total===484&&prior.observed.gradient_key_census.length===3&&prior.observed.gradient_key_census.every(x=>x.length===3&&x.every(y=>y.category===2)),"GT prior");
 const counts=["asset_trace_matches","script_trace_matches","matching_meta"],flags=["asset_trace_exportable","script_trace_exportable","asset_tuple_valid","script_tuple_valid","exact_document","exact_script_tuple","source_values_published","unity_import_verified","scene_association_verified","runtime_reachability_verified","production","device","XAPK"];
 need(Object.keys(r).sort().join(",")===[...counts,...flags,"key_categories"].sort().join(",")&&counts.every(k=>Number.isSafeInteger(r[k])&&r[k]>=0&&r[k]<=500000)&&flags.every(k=>typeof r[k]==="boolean")&&["source_values_published","unity_import_verified","scene_association_verified","runtime_reachability_verified","production","device","XAPK"].every(k=>r[k]===false),"GT export scope");
 need(!r.asset_tuple_valid||r.asset_trace_matches===1,"GT asset tuple uniqueness");
 need(!r.script_tuple_valid||r.script_trace_matches===1,"GT script tuple uniqueness");
 need(!r.asset_trace_exportable||r.asset_trace_matches===1,"GT asset exportable uniqueness");
 need(!r.script_trace_exportable||r.script_trace_matches===1,"GT script exportable uniqueness");
 need(!r.matching_meta||(r.asset_tuple_valid&&r.script_tuple_valid&&r.asset_trace_exportable),"GT meta gate");
 need(!r.exact_document||r.matching_meta===1,"GT document gate");
 need(!r.exact_script_tuple||r.exact_document,"GT script gate");
 const a=r.key_categories;need(Array.isArray(a)&&[0,3].includes(a.length)&&a.every(row=>Array.isArray(row)&&row.length===3&&row.every(x=>Number.isInteger(x)&&x>=0&&x<=2))&&(!a.length||r.exact_script_tuple),"GT key partition");
 const flat=a.flat();return {classification:flat.length===9&&flat.every(x=>x===2)?"SAME_EXPORT_NINE_EXACT_KEY_PAYLOADS_NOT_UNITY_IMPORT":flat.length?"EXPORT_KEY_SHAPE_OR_VALUE_MISMATCH":"EXPORT_IDENTITY_OR_DOCUMENT_UNRESOLVED",exact:flat.filter(x=>x===2).length,valueMismatch:flat.filter(x=>x===1).length,shapeUnproved:flat.filter(x=>x===0).length};
}
const [mode,...paths]=process.argv.slice(2);const a=paths.map(p=>readFileSync(p,'utf8'));if(mode==='wm')console.log(JSON.stringify(auditWm(markers(a[0],'WM01_COLOR_NATIVE_REPLAY'),JSON.parse(a[1]),JSON.parse(a[2]))));else if(mode==='gt'){const r=markers(a[0],'GT_GRADIENT_EXPORT_JOIN_CENSUS');need(r.length===1,'GT marker count');console.log(JSON.stringify(auditGt(r[0],JSON.parse(a[1]))))}else throw Error('mode');
