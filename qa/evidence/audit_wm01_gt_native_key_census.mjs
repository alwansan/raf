// Independent aggregate-only lab verifier. Authenticate job/head/artifact metadata separately.
// Usage: node qa/evidence/audit_wm01_gt_native_key_census.mjs WM_LOG WM_PRIOR GT_LOG GT_PRIOR
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,g,gp){
 const p=wp.observation;
 need(wp.run_id===47681481087&&wp.job_id===146183314232&&wp.head_sha==="b4a177de4efcca8e0628e793e9ae9527d91de3d8"&&wp.conclusion==="success"&&p.status==="OBSERVED_COLOR_POINTER_TARGETS"&&p.distinct_resolved_targets===1&&p.exact_native_array_candidates===4&&p.pointer_rows.length===4&&p.pointer_rows.every(r=>r.native_elements===3&&r.target_ordinal===0&&r.target_prefix.full_body_exact===true),"WM prior");
 need(w.status==="OBSERVED_COLOR_NATIVE_KEYS"&&w.phase==="complete"&&w.measurement_complete===true&&w.original_pointer_receipt_reproduced===true&&w.original_source_owners_rehashed===true&&w.original_managed_files_rehashed===true&&w.semantic_key_schema_verified===true&&w.literal_return_indices_all_in_bounds===true&&["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified","actual_branch_selection_verified","original_engine_evaluation_verified","original_managed_execution_verified","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected"].every(k=>w[k]===false),"WM scope");
 need(w.native_arrays.length===2,"WM array population");
 for(let i=0;i<2;i++){const a=w.native_arrays[i];const kind=["gradient","animation_curve"][i];const prior=p.pointer_rows.filter(r=>r.terminal_category===kind);need(a.native_category===kind&&a.matching_references===prior.length&&a.matching_references===2&&prior.every(r=>r.native_elements===a.array_length)&&a.array_length===3&&a.literal_index_sites===3&&a.distinct_literal_indices===3&&a.all_literal_indices_in_bounds===true&&a.literal_indices_cover_array===true&&a.exact_public_version_schema===true&&a.semantic_state==="exact_schema_key_fields"&&a.element_census.length===3,"WM native array and index coverage "+i);
 for(let j=0;j<3;j++){const x=a.element_census[j];need(eq(x,i?{active_time_nondecreasing:true,curve_keys:[6,2,2][j],finite_active_components:true,rotation_order_field_present:true,weighted_key_fields:[6,2,2][j]}:{active_alpha_time_nondecreasing:true,active_color_time_nondecreasing:true,alpha_keys:2,color_keys:[6,3,2][j],color_space_field_present:false,finite_active_components:true}),"WM semantic element "+i+"/"+j)}}
 need(gp.run===47681488228&&gp.job===146183337087&&gp.head==="98f0e902dcfde4069621cac997b3179d18391d10"&&gp.conclusion==="success"&&gp.controls_total===472,"GT pinned prior");
 const {gradient_key_census:ks,...base}=g;
 need(eq(base,gp.observed),"GT exact generated layout replay");
 need(g.owners_examined===3&&g.mono_script_exact_matches===1&&g.source_unchanged===true&&eq(g.generated_layout.exact_array_lengths,[[3,3,3]])&&["XAPK","device","full_original_coverage","gradient_values_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 need(ks.length===3&&ks.every(a=>a.length===3),"GT key population");
 const expected=[[7,3,2],[7,3,2],[6,3,2]];
 for(let i=0;i<3;i++)for(let j=0;j<3;j++){const e=ks[i][j];need(eq(e,{category:2,summary:{alpha_duplicate_times:0,alpha_keys:2,alpha_times_nondecreasing:true,color_duplicate_times:0,color_encoding:1,color_keys:expected[i][j],color_space_present:false,color_times_nondecreasing:true,mode_known:true}}),"GT exact key summary "+i+"/"+j)}
 need(eq(w.native_arrays[0].element_census.map(x=>x.color_keys),ks[2].map(x=>x.summary.color_keys)),"cross-worker count overlap only");
 return {classifications:["WM_EXACT_NATIVE_KEY_SCHEMA_ALL_STATIC_LITERAL_INDICES_IN_BOUNDS_NOT_EVALUATION","GT_NINE_NATIVE_GRADIENT_KEY_SUMMARIES_NOT_RUNTIME_VALUES","CROSS_WORKER_COUNT_OVERLAP_NOT_IDENTITY"],wmGradientColorKeys:11,wmGradientAlphaKeys:6,wmCurveKeys:10,gtGradientColorKeys:35,gtGradientAlphaKeys:18};
}
const [wl,wp,gl,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_NATIVE_KEYS'),JSON.parse(wp),marker(gl,'GT_GRADIENT_KEYS_CENSUS'),JSON.parse(gp))));
