// Independent aggregate-only lab verifier. Authenticate job/head/artifact metadata separately.
// Usage: node qa/evidence/audit_wm01_pointer_gt_header_join.mjs WM_LOG WM_PRIOR_JSON GT_LOG GT_PRIOR_JSON
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,g,gp){
 need(wp.run_id===47679506168&&wp.job_id===146177019180&&wp.head_sha==="73f0a9aca5b45be178eb9827c836fe757dfa3667"&&wp.conclusion==="success"&&wp.observation.status==="OBSERVED_COLOR_SERIALIZED_PATHS"&&eq(wp.observation.path_state_counts,{empty_exact_list:2,exact_prefix_pointer_boundary:4}),"WM prior");
 need(w.status==="INCONCLUSIVE"&&w.phase==="verify_exact_referenced_color_asset_prefix"&&w.failure_type==="ValueError"&&w.failure_reason==="private_failure"&&!Object.hasOwn(w,"pointer_rows")&&["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"].every(k=>w[k]===false),"WM failure not admitted");
 need(gp.run===47679599366&&gp.job===146177305197&&gp.head==="da4f601db8d253904a0ac79c688b8b75aa160dc5"&&gp.conclusion==="success"&&gp.controls_total===456,"GT prior");
 const {prior_full_reader_rows,rows,...base}=g;
 const {rows:oldRows,...oldBase}=gp.observed;
 need(eq(base,oldBase)&&eq(prior_full_reader_rows,oldRows),"GT exact full reader replay");
 need(rows.length===3&&g.owners_examined===3&&g.source_bytes===228270040&&g.source_unchanged===true&&g.unique_script_admitted===true&&g.mono_script_exact_matches===1&&["XAPK","device","full_original_coverage","gradient_values_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 const sum=(o,ks)=>ks.reduce((n,k)=>n+o[k],0);
 const parts=["identity_unadmitted","header_unreadable","unknown","null","other","target"],shapes=["target_tree_unreadable","shape_0","shape_1","shape_2","shape_3"];
 for(let i=0;i<3;i++){
  const r=rows[i],p=oldRows[i],c=r.header_comparison;
  need(r.behaviours===p.behaviours&&["mono_scripts","exact_scripts","unreadable_scripts","other_scripts"].every(k=>r[k]===p[k]),"GT same population");
  need(Object.entries(r).filter(([k])=>k!=="header_comparison").every(([k,v])=>Number.isSafeInteger(v)&&v>=0)&&r.behaviours===sum(r,parts)&&r.target===sum(r,shapes)&&r.mono_scripts===sum(r,["exact_scripts","unreadable_scripts","other_scripts"]),"GT row partitions");
  need(eq(c,{base_only:p.header_unreadable,both_readable_equal:p.other,both_unreadable:0,full_only:0,identity_unadmitted:0})&&sum(c,Object.keys(c))===r.behaviours,"GT header comparison");
  need(r.header_unreadable===0&&r.unknown===0&&r.null===0&&r.identity_unadmitted===0&&r.target===[0,0,1][i]&&r.target_tree_unreadable===r.target&&r.other===r.behaviours-r.target,"GT target still opaque");
 }
 return {classifications:["WM_POINTER_TARGET_REPLAY_INCONCLUSIVE_NO_VALUE_ADMISSION","GT_ALL_SCOPED_HEADERS_READ_ONE_TARGET_BODY_OPAQUE"],behaviours:rows.reduce((n,r)=>n+r.behaviours,0),recovered_headers:rows.reduce((n,r)=>n+r.header_comparison.base_only,0),target:rows.reduce((n,r)=>n+r.target,0)};
}
const [wl,wp,gl,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_POINTER_TARGETS'),JSON.parse(wp),marker(gl,'GT_GRADIENT_HEADER_JOIN_CENSUS'),JSON.parse(gp))));
