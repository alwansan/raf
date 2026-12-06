// Independent aggregate-only lab verifier. Authenticate job/head/artifact metadata separately.
// Usage: node qa/evidence/audit_wm01_native_arrays_gt_generated.mjs WM_LOG WM_RECEIPT WM_PRIOR GT_LOG GT_PRIOR
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,old,g,gp){
 need(wp.run_id===47681481087&&wp.job_id===146183314232&&wp.head_sha==="b4a177de4efcca8e0628e793e9ae9527d91de3d8"&&wp.conclusion==="success"&&eq(w,wp.observation),"WM current receipt");
 need(old.run_id===47679506168&&old.job_id===146177019180&&old.head_sha==="73f0a9aca5b45be178eb9827c836fe757dfa3667"&&old.conclusion==="success"&&eq(old.observation.path_state_counts,{empty_exact_list:2,exact_prefix_pointer_boundary:4}),"WM prior");
 need(w.status==="OBSERVED_COLOR_POINTER_TARGETS"&&w.phase==="complete"&&w.measurement_complete===true&&w.original_source_owners_rehashed===true&&w.original_managed_files_rehashed===true&&["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified","original_curve_keys_semantically_verified","original_managed_execution_verified","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected"].every(k=>w[k]===false),"WM scope");
 need(w.distinct_resolved_targets===1&&w.exact_native_array_candidates===4&&w.exact_target_script_matches===4&&w.pointer_rows_attempted===4&&eq(w.unexpected_follow_error_counts,{})&&eq(w.path_state_counts,{exact_prefix_native_value_candidate:4})&&w.pointer_rows.length===4,"WM partition");
 for(let i=0;i<4;i++){const r=w.pointer_rows[i],j=Math.floor(i/2),curve=i%2===0;need(r.body_bytes===old.observation.instances[j].body_bytes&&r.root_instance===j&&r.target_ordinal===0&&r.same_serialized_owner===false&&r.state==="exact_prefix_native_value_candidate"&&r.exact_target_script_identity===true&&r.path===(curve?"B_curve_array":"C_gradient_array")&&r.terminal_category===(curve?"animation_curve":"gradient")&&r.container_count===1&&r.native_elements===3&&eq(r.numeric_census,curve?{finite_float_values:60,float_values:60,integer_or_bool_values:19}:{finite_float_values:96,float_values:96,integer_or_bool_values:57})&&eq(r.target_prefix,{body_bytes:18380,embedded_tree:false,full_body_exact:true,generated_children:10,prefix_canonical:true,verified_children:10}),"WM exact target row "+i)}
 need(gp.run===47680512886&&gp.job===146180222473&&gp.head==="87cde3ab8bc91598c0e03d59bb1cc9e5bd05ab94"&&gp.conclusion==="success"&&gp.controls_total===464,"GT pinned prior");
 const {generated_layout:l,...base}=g;
 need(eq(base,gp.observed),"GT complete prior header replay");
 need(g.owners_examined===3&&g.mono_script_exact_matches===1&&g.rows.reduce((n,r)=>n+r.target,0)===1&&g.source_unchanged===true&&["XAPK","device","full_original_coverage","gradient_values_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 need(eq(l,{categories:[0,0,0,0,0,0,1],exact_array_lengths:[[3,3,3]],managed_providers_rehashed:151}),"GT generated layout partition");
 return {classifications:["WM_ONE_EXACT_SHARED_TARGET_TWO_NATIVE_ARRAY_SHAPES_NOT_KEY_SEMANTICS","GT_ONE_EXACT_GENERATED_ASSET_THREE_GRADIENT_VECTORS_NOT_RUNTIME_VALUES"],wmPointerObservations:4,wmDistinctTargets:1,wmNativeElementsPerArray:3,gtArrayLengths:l.exact_array_lengths[0]};
}
const [wl,wp,old,gl,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_POINTER_TARGETS'),JSON.parse(wp),JSON.parse(old),marker(gl,'GT_GRADIENT_GENERATED_LAYOUT_CENSUS'),JSON.parse(gp))));
