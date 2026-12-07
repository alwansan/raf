// Independent aggregate verifier. No original identifiers or values. Verify job/head/artifact identity separately.
// CLI: node qa/evidence/audit_wm_saved_selectors_gt_activation.mjs WM_LOG GT_LOG GT_JOB_STEPS_JSON GT_KEYS_RECEIPT WM_TIME_RECEIPT WM_POINTER_RECEIPT
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function marker(log,n){const a=log.split("\n").filter(x=>x.includes(n+" {"));need(a.length===1,"marker "+n);return JSON.parse(a[0].slice(a[0].indexOf(n+" {")+n.length+1))}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function audit(w,g,steps,activation,prior,pt,pp){
 need(prior.run===47682509939&&prior.head==="29e436302d0034d38ffa6494ce390b214e6260a7"&&prior.conclusion==="success"&&prior.controls_total===484&&eq(g,prior.observed),"GT exact key replay");
 need(activation===true,"actual missing activation");
 const status=name=>{const a=steps.filter(x=>x.name===name);need(a.length===1,"step identity "+name);return a[0].conclusion};
 need(status("Require existing scoped Unity activation inputs before source or editor preparation")==="failure"&&status("Prepare exact editor image with private compile-log guard")==="skipped"&&status("Run genuine exporter on fully restored Raft scene/texture/mesh streams")==="skipped"&&status("Import actual isolated Gradient resource using authenticated original managed class")==="skipped"&&status("Verify actual editor result and rehash private source and export")==="skipped"&&status("Remove all private source and temporary managed tools")==="success","GT admission boundary");
 need(pt.run_id===47684590835&&pt.job_id===146193161312&&pt.head_sha==="f5f4c556d9adec8c262171d1c6c95e38c5063bf4"&&pt.conclusion==="success"&&pp.run_id===47681481087&&pp.job_id===146183314232&&pp.head_sha==="b4a177de4efcca8e0628e793e9ae9527d91de3d8"&&pp.conclusion==="success","WM pinned prior");
 need(pt.observation.time_provenance.selector_rows.length===2&&pt.observation.time_provenance.selector_rows.every(x=>x.case_count===3&&x.distinct_return_sites===4&&x.all_return_sites_covered===true&&x.exact_switch_tail_mapping===true&&eq(x.selector_expression,["arg",2])&&x.actual_branch_selection_verified===false),"WM switch scope");
 need(w.status==="OBSERVED_COLOR_SAVED_SELECTORS"&&w.phase==="complete"&&w.measurement_complete===true&&w.original_pointer_receipt_reproduced===true&&w.original_time_receipt_reproduced===true&&w.original_source_owners_rehashed===true&&w.original_managed_files_rehashed===true&&w.exact_saved_selectors===4&&w.source_saved_array_returns===4&&w.source_saved_fallback_returns===0&&w.same_saved_selectors_across_roots===true&&w.same_saved_selectors_between_providers===true,"WM saved selection");
 need(pp.observation.distinct_resolved_targets===1&&pp.observation.pointer_rows.length===4&&w.selector_rows.length===4,"WM population");
 for(let i=0;i<4;i++){const p=pp.observation.pointer_rows[i],r=w.selector_rows[i];need(p.body_bytes===[6552,6552,6604,6604][i]&&p.path===["B_curve_array","C_gradient_array","B_curve_array","C_gradient_array"][i]&&p.target_ordinal===0&&p.native_elements===3&&p.target_prefix.full_body_exact===true&&p.exact_target_script_identity===true,"WM source pointer");need(eq(r,{body_bytes:p.body_bytes,path:p.path,target_ordinal:p.target_ordinal,state:"exact_saved_int32",saved_selector_value_exact:true,saved_selector_in_switch_range:true,selected_return_kind:"array",saved_array_index_in_bounds:true}),"WM exact selection "+i)}
 need(["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified","actual_branch_selection_verified","actual_time_inputs_verified","original_managed_execution_verified","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected"].every(k=>w[k]===false),"WM no runtime promotion");
 return {classification:"FOUR_SAVED_SELECTOR_OBSERVATIONS_ONE_SHARED_TARGET_STATIC_ONLY_GT_EDITOR_ACTIVATION_BLOCKED",savedSelectors:4,sharedTargets:1,arrayReturns:4,actualRuntimeSelections:0,gtEditorImportExecuted:false};
}
const [w,g,s,p,t,r]=process.argv.slice(2).map(x=>readFileSync(x,'utf8'));
console.log(JSON.stringify(audit(marker(w,'WM01_COLOR_SAVED_SELECTORS'),marker(g,'GT_GRADIENT_KEYS_CENSUS'),JSON.parse(s),g.split('\n').filter(x=>/Z GT_ORIGINAL_SCRIPT_EDITOR_ACTIVATION_MISSING$/.test(x)).length===1,JSON.parse(p),JSON.parse(t),JSON.parse(r))));
