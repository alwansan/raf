// Aggregate-only lab audit. Authenticate official job/head/artifact separately.
// Usage: node qa/evidence/audit_gt_typed_refs_wm_native_load.mjs GT_LOG WM_LOG GT_PRIOR WM_PRIOR
import {readFileSync} from 'node:fs';
function marks(log,name){return log.split("\n").filter(x=>x.includes(name+" {")).map(x=>JSON.parse(x.slice(x.indexOf(name+" {")+name.length+1)))}

function marker(log,name){const a=marks(log,name);need(a.length===1,"marker multiplicity "+name);return a[0]}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(g,w,gp,wp){
 need(gp.run===47684600039&&gp.job===146193187254&&gp.head==="253d321ff2a17a1505d17181d391f521e855dc3e"&&gp.conclusion==="success"&&gp.controls_total===509,"GT prior identity");
 const {generated_candidates:c,...base}=g;need(eq(base,gp.observed),"GT complete prior raw reference census");
 need(g.owners_examined===82&&g.scene_owners_examined===40&&g.original_bytes_verified===819595355&&g.source_unchanged===true&&g.raw_candidates_are_not_proof===true&&["XAPK","device","production","complete_reference_coverage","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 const cats=["base_header_unreadable","script_route_unresolved","script_object_or_metadata_unresolved","provider_unresolved","generated_layout_unavailable","read_failed","script_header_mismatch","roundtrip_failed","typed_node_unresolved","exact_roundtrip_no_typed_target","exact_named_typed_target"];
 need(eq(c.categories,cats)&&c.managed_providers_rehashed===151&&c.unique_script_sources===2&&c.version_groups===1&&c.rows.length===82,"GT generated census");
 let readFailures=0,exact=0,typed=0,direct=0,sceneFailures=0,sceneTyped=0;
 for(let i=0;i<82;i++){const r=c.rows[i],p=g.rows[i];need(r.scene_owner===p.scene_owner&&r.categories.length===11&&r.categories.every(n=>Number.isSafeInteger(n)&&n>=0)&&r.categories.reduce((a,b)=>a+b,0)===p.counts.candidate_opaque,"GT per-owner candidate replay");need(r.categories.every((x,j)=>j===5||j===10||x===0)&&r.categories[5]===(r.scene_owner?p.counts.candidate_opaque:0)&&r.categories[10]===(r.scene_owner?0:p.counts.candidate_opaque)&&r.typed_references===r.categories[10]&&r.direct_fields===r.typed_references,"GT typed/reference partition");readFailures+=r.categories[5];exact+=r.categories[10];typed+=r.typed_references;direct+=r.direct_fields;if(r.scene_owner){sceneFailures+=r.categories[5];sceneTyped+=r.typed_references}}
 need(readFailures===2&&exact===3&&typed===3&&direct===3&&sceneFailures===2&&sceneTyped===0,"GT exact typed totals");
 need(wp.run_id===47684708020&&wp.job_id===146193519301&&wp.head_sha==="5c0c55fd10e183fb7ff853b71a9d92c61f845410"&&wp.conclusion==="failure"&&wp.observation.phase==="private_editor_guard"&&wp.observation.editor_guard_run_matches===true&&wp.observation.editor_guard_exit_zero===false,"WM prior failure");
 need(w.length===2&&eq(w[0],wp.stage_observation),"WM prior authenticated stage");
 const r=w[1];need(r.status==="INCONCLUSIVE"&&r.phase==="actual_editor_exit_gate"&&r.editor_guard_run_matches===true&&r.editor_guard_exit_zero===false&&r.engine_receipt_present===true&&r.engine_phase==="native_first_load"&&r.engine_failure_category==="InvalidOperationException"&&r.failure_type==="ValueError"&&r.failure_reason==="private_failure","WM failure localization");
 need(eq(r.engine_control_flags,{private_guard:true,authored_roundtrip:true,authored_evaluation:true,original_objects_loaded:false,complete:false})&&eq(r.engine_sample_counts,{changed_curve_intervals:0,changed_gradient_intervals:0,curve_samples:0,curves:0,finite_curve_samples:0,finite_gradient_samples:0,gradient_samples:0,gradients:0,identical_curve_samples:0,identical_gradient_samples:0}),"WM no original samples");
 need(w.every(x=>["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"].every(k=>x[k]===false))&&r.original_engine_evaluation_verified!==true&&!Object.hasOwn(r,"source_native_roundtrip"),"WM scope");
 return {classifications:["GT_THREE_EXACT_DIRECT_NONSCENE_TYPED_REFERENCES_TWO_SCENE_READ_FAILURES","WM_AUTHORED_ENGINE_CONTROLS_PASS_ORIGINAL_NATIVE_FIRST_LOAD_REJECTED"],gtExactTypedReferences:typed,gtSceneReadFailures:sceneFailures,wmOriginalSamples:0};
}
const [gl,wl,gp,wp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(gl,'GT_GRADIENT_TYPED_REFERENCE_CENSUS'),marks(wl,'WM01_COLOR_NATIVE_REPLAY'),JSON.parse(gp),JSON.parse(wp))));
