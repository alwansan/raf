// Independent aggregate-only lab verifier. Authenticate job/head/artifact metadata separately.
// Usage: node qa/evidence/audit_wm01_serialized_gt_script_join.mjs WM_LOG WM_PRIOR_JSON WM_SCHEMA_JSON GT_LOG GT_PRIOR_JSON
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,sp,g,managed,gp){
 const p=wp.observation.indexed_return_provenance;
 need(wp.run_id===47678499135&&wp.job_id===146173776280&&wp.head_sha==="b9633d386283b61a4508d0db6dbddcc2050ce751"&&wp.conclusion==="success"&&p.total_return_sites===8&&p.exact_return_expressions===8&&p.newly_recovered_returns===6&&p.distinct_new_fields===6&&p.prior_exact_returns_preserved===true,"WM prior");
 need(w.status==="OBSERVED_COLOR_SERIALIZED_PATHS"&&w.phase==="complete"&&w.measurement_complete===true&&w.original_il_returns_reproduced===8&&w.original_managed_files_rehashed===true&&w.original_source_owners_rehashed===true&&["XAPK","game_runtime","physical_phone","full_script_layout_verified","original_curve_keys_semantically_verified","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected","white_mesh_repair_verified"].every(k=>w[k]===false),"WM scope");
 need(sp.run_id===47643180759&&sp.observation.status==="OBSERVED_SKYBOX_SCRIPT_SCHEMA_CONTRACT"&&w.instances.length===2&&sp.observation.schema_comparison.length===2,"WM prefix history");
 const count={};for(let i=0;i<2;i++){
  const x=w.instances[i],b=sp.observation.schema_comparison[i].baseline;
  need(x.body_bytes===[6552,6604][i]&&x.body_bytes===b.body_bytes&&x.verified_prefix_bytes===b.verified_prefix_bytes&&x.verified_prefix_children===b.verified_children&&x.verified_prefix_bytes<x.body_bytes&&b.verified_texture_fields===5,"WM exact prefix partition");
  need(eq(x.rows,[{path:"C_gradient_array",path_depth:1,state:"exact_prefix_pointer_boundary",non_null_pointers:1},{path:"B_curve_array",path_depth:1,state:"exact_prefix_pointer_boundary",non_null_pointers:1},{path:"A_list_curve",path_depth:1,state:"empty_exact_list"}]),"WM boundary states not native values");
  for(const r of x.rows)count[r.state]=(count[r.state]||0)+1;
 }
 need(eq(count,w.path_state_counts)&&eq(count,{exact_prefix_pointer_boundary:4,empty_exact_list:2}),"WM aggregate count");
 need(gp.run===47677596639&&gp.job===146170885992&&gp.head==="c1b64b82e62aafd404cc0e5a9d68b13afa855604"&&gp.conclusion==="success"&&gp.controls_total===443&&eq(managed,gp.observed),"GT exact managed replay");
 need(g.owners_examined===3&&g.source_bytes===228270040&&g.source_unchanged===true&&g.rows.length===3&&g.unique_script_admitted===true&&g.mono_script_exact_matches===1&&["XAPK","device","full_original_coverage","gradient_values_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 const fields=["identity_unadmitted","header_unreadable","unknown","null","other","target"],shapes=["target_tree_unreadable","shape_0","shape_1","shape_2","shape_3"],sum=(a,k)=>k.reduce((n,x)=>n+a[x],0);
 for(let i=0;i<3;i++){
  const r=g.rows[i];need(Object.values(r).every(x=>Number.isSafeInteger(x)&&x>=0)&&r.mono_scripts===sum(r,["exact_scripts","unreadable_scripts","other_scripts"])&&r.behaviours===sum(r,fields)&&r.target===sum(r,shapes),"GT partition");
  need(r.mono_scripts===[3827,1,0][i]&&r.exact_scripts===[1,0,0][i]&&r.behaviours===[1,1379,7863][i]&&r.header_unreadable===[1,1302,7568][i]&&r.other===[0,77,295][i]&&r.target===0&&r.unreadable_scripts===0,"GT exact row counters");
 }
 const totals=Object.fromEntries(["mono_scripts","exact_scripts","behaviours","header_unreadable","other","target"].map(k=>[k,g.rows.reduce((n,x)=>n+x[k],0)]));
 need(eq(totals,{mono_scripts:3828,exact_scripts:1,behaviours:9243,header_unreadable:8871,other:372,target:0}),"GT overall coverage");
 return {classifications:["STATIC_SERIALIZED_PREFIX_BOUNDARIES_NOT_CURVE_VALUES","UNIQUE_MONOSCRIPT_ZERO_TARGET_IN_INCOMPLETE_HEADER_SCAN"],totals};
}
const [wl,wp,sp,gl,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_SERIALIZED_PATHS'),JSON.parse(wp),JSON.parse(sp),marker(gl,'GT_GRADIENT_ORIGINAL_JOIN_CENSUS'),marker(gl,'GT_MANAGED_LIGHT_PALETTE_GRADIENT_OWNERS_CENSUS'),JSON.parse(gp))));
