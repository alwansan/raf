// Independent, count-only receipt validator. No source assets or network access.
// Run: node qa/audit_expanded_scene_and_remaining_routers.mjs --self-test
// Run: node qa/audit_expanded_scene_and_remaining_routers.mjs gt|wm <aggregate-json>
// Authenticate GitHub run/head/job/artifact separately. This is not a runtime test.
import fs from 'node:fs';
function auditExpanded(r){
  const checks={}, ck=(k,v)=>checks[k]=Boolean(v), cnt=v=>Number.isSafeInteger(v)&&v>=0, rec=v=>v!==null&&typeof v==="object"&&!Array.isArray(v), sum=v=>rec(v)&&Object.values(v).every(cnt)?Object.values(v).reduce((a,b)=>a+b,0):null;
  ck("completed",r?.status==="OBSERVED_EXPANDED_GENUINE_SCENE_LINKS"&&r.phase==="complete");
  ck("input",r?.expanded_input_bytes===3716750868&&r.source_unchanged===true);
  ck("population",r?.source_edges===34358&&r.source_targets===839&&cnt(r.unique_requested_trace_keys)&&r.unique_requested_trace_keys>839&&r.unique_requested_trace_keys<=35197&&cnt(r.unique_mapped_trace_keys)&&r.unique_mapped_trace_keys<=r.unique_requested_trace_keys&&cnt(r.trace_aliases)&&cnt(r.trace_bad));
  const s=r?.link_states,bc=r?.link_states_by_origin_class;
  const parts=rec(bc)&&Object.keys(bc).sort().join(",")==="23,33"&&sum(bc["23"])===17268&&sum(bc["33"])===17090;
  ck("partition",sum(s)===34358&&parts&&Object.keys({...bc?.["23"],...bc?.["33"],...s}).every(k=>(s?.[k]??0)===(bc["23"][k]??0)+(bc["33"][k]??0)));
  ck("target_coverage",cnt(r?.targets_with_exact_links)&&r.targets_with_exact_links<=839&&r.targets_with_exact_links<=(s?.exact_native_link??0));
  const full=checks.partition&&s?.exact_native_link===34358&&r?.targets_with_exact_links===839&&r?.trace_aliases===0&&r?.trace_bad===0&&r?.unique_mapped_trace_keys===r?.unique_requested_trace_keys;
  ck("declared_gate_consistent",typeof r?.all_expanded_links_exact==="boolean"&&r.all_expanded_links_exact===full);
  ck("all_links_and_prior_graph",full&&r?.prior_selected_630_graph_exact===true);
  ck("scope",r?.source_shader_owner_absent_manifest===1&&["new_mesh_geometry_verified","new_material_saved_values_verified","original_full_scene_dependency_closure_verified","original_scene_import_verified","production","device","XAPK","original_payload_exported","original_identifiers_exported"].every(k=>r[k]===false));
  return {checks,pass:Object.values(checks).every(Boolean),scope:"Static native pointer identity only; no Unity import, render or complete dependency claim."};
}
function auditRemaining(r){
  const checks={},ck=(k,v)=>checks[k]=Boolean(v), ns=[156,80,120], ps=[1,3,5], covers=[640,128,320], modes=["ForwardAdd","Deferred","ForwardAdd"];
  const rows=Array.isArray(r?.rows)?r.rows:[], sum=(a,k)=>a.reduce((n,x)=>n+(Number.isSafeInteger(x?.[k])?x[k]:-1000000),0);
  ck("completed",r?.status==="OBSERVED_REMAINING_RESTRICTED_ROUTERS"&&r.phase==="complete"&&r.measurement_complete===true);
  ck("population",rows.length===6&&rows.every((x,i)=>x.ordinal===i&&x.source_pass===ps[i%3]&&x.authored===(i>=3)&&x.requested===ns[i%3]));
  ck("bundles_no_svc",r?.svc_used===false&&r.source_bundles_built===3&&r.authored_bundles_built===3&&rows.length===6&&rows.every(x=>x.bundle_built===true&&x.compiler_errors===0&&x.decode_failures===0&&x.diagnostics_complete===true&&x.registered===0&&x.rejected===0&&x.decoded_pairs===x.requested));
  ck("source_pairs",rows.length===6&&r?.source_decoded_pairs===356&&r.source_exact_io_pairs===356&&r.source_named_graph_exact_pairs===356&&sum(rows.slice(0,3),"decoded_pairs")===356&&rows.slice(0,3).every(x=>x.exact_io_pairs===x.requested&&x.named_graph_exact_pairs===x.requested));
  ck("interstage_compatibility",rows.length===6&&rows.slice(0,3).every(x=>x.compatible_pairs===x.requested));
  ck("serialized_keys",rows.length===6&&rows.every(x=>["vertex_keys","fragment_keys"].every(k=>x[k]?.expected===x.requested&&x[k]?.observed===x.requested&&x[k]?.exact_matches===x.requested&&["missing","unexpected","flag_mismatches","missing_declared_flags","active_non_source_names"].every(j=>x[k]?.[j]===0))));
  ck("strip",rows.length===6&&rows.every((x,i)=>{const v=x.compiler_callbacks?.find(y=>y.stage==="Vertex");return v?.incoming_distinct===covers[i%3]&&v?.kept_distinct===ns[i%3]&&v?.removed_cover_extras===covers[i%3]-ns[i%3]&&["missing_original","unexpected_kept","removed_original","incoming_outside_cover","non_vulkan_rows"].every(k=>v?.[k]===0)}));
  ck("metadata",rows.length===6&&rows.every((x,i)=>x.properties_exact===true&&x.lod_pass_type_exact===true&&x.lightmode?.value_count===1&&x.lightmode?.casefold_exact===true&&x.lightmode?.observed_mode===modes[i%3]&&typeof x.lightmode?.raw_exact==="boolean"));
  ck("calibration",r?.same_run_dxc_controls?.["6"]?.measurement_complete===true&&r.same_run_dxc_controls["6"].actual_sampled_edges_complete===true&&r.same_run_dxc_controls?.["7"]?.measurement_complete===true&&r.same_run_dxc_controls["7"].shared_sentinel_calibrated===true&&r.same_run_dxc_controls["7"].shared_sentinel===-1);
  ck("scope",["engine_routes_verified","full_original_shader_recovered","game_runtime","physical_phone","XAPK","original_payload_exported"].every(k=>r?.[k]===false));
  return {checks,pass:Object.values(checks).every(Boolean),scope:"Translated Vulkan bundle/module checks only; no engine-selected draw or in-game proof."};
}
function selfTest(){
 const g={status:"OBSERVED_EXPANDED_GENUINE_SCENE_LINKS",phase:"complete",expanded_input_bytes:3716750868,source_unchanged:true,source_edges:34358,source_targets:839,unique_requested_trace_keys:35197,unique_mapped_trace_keys:35197,trace_aliases:0,trace_bad:0,link_states:{exact_native_link:34358},link_states_by_origin_class:{"23":{exact_native_link:17268},"33":{exact_native_link:17090}},targets_with_exact_links:839,all_expanded_links_exact:true,prior_selected_630_graph_exact:true,source_shader_owner_absent_manifest:1,new_mesh_geometry_verified:false,new_material_saved_values_verified:false,original_full_scene_dependency_closure_verified:false,original_scene_import_verified:false,production:false,device:false,XAPK:false,original_payload_exported:false,original_identifiers_exported:false};
 const w={status:"OBSERVED_REMAINING_RESTRICTED_ROUTERS",phase:"complete",measurement_complete:true,svc_used:false,source_bundles_built:3,authored_bundles_built:3,source_decoded_pairs:356,source_exact_io_pairs:356,source_named_graph_exact_pairs:356,engine_routes_verified:false,full_original_shader_recovered:false,game_runtime:false,physical_phone:false,XAPK:false,original_payload_exported:false,same_run_dxc_controls:{"6":{measurement_complete:true,actual_sampled_edges_complete:true},"7":{measurement_complete:true,shared_sentinel_calibrated:true,shared_sentinel:-1}},rows:Array.from({length:6},(_,i)=>{const j=i%3,n=[156,80,120][j],c=[640,128,320][j],keys={expected:n,observed:n,exact_matches:n,missing:0,unexpected:0,flag_mismatches:0,missing_declared_flags:0,active_non_source_names:0};return {ordinal:i,source_pass:[1,3,5][j],authored:i>=3,requested:n,bundle_built:true,compiler_errors:0,decode_failures:0,diagnostics_complete:true,registered:0,rejected:0,decoded_pairs:n,exact_io_pairs:i<3?n:0,named_graph_exact_pairs:i<3?n:0,compatible_pairs:i<3?n:0,vertex_keys:{...keys},fragment_keys:{...keys},compiler_callbacks:[{stage:"Vertex",incoming_distinct:c,kept_distinct:n,removed_cover_extras:c-n,missing_original:0,unexpected_kept:0,removed_original:0,incoming_outside_cover:0,non_vulkan_rows:0}],properties_exact:true,lod_pass_type_exact:true,lightmode:{value_count:1,casefold_exact:true,raw_exact:false,observed_mode:["ForwardAdd","Deferred","ForwardAdd"][j]}}})};
 const cases=[],copy=x=>JSON.parse(JSON.stringify(x));
 function test(name,fn,input,expect,mutation){const x=copy(input);if(mutation)mutation(x);let actual;try{actual=fn(x).pass}catch{actual="exception"};cases.push({name,pass:actual===expect});}
 test("gt_complete",auditExpanded,g,true);
 test("gt_partial_links",auditExpanded,g,false,x=>{x.link_states.exact_native_link--;x.link_states.missing_target_trace=1;x.link_states_by_origin_class["23"].exact_native_link--;x.link_states_by_origin_class["23"].missing_target_trace=1;x.all_expanded_links_exact=false});
 test("gt_class_partition",auditExpanded,g,false,x=>{x.link_states_by_origin_class["23"].exact_native_link--;x.link_states_by_origin_class["33"].exact_native_link++});
 test("gt_aliased_trace",auditExpanded,g,false,x=>x.trace_aliases=1);
 test("gt_missing_coverage",auditExpanded,g,false,x=>x.targets_with_exact_links=838);
 test("gt_old_graph_regression",auditExpanded,g,false,x=>x.prior_selected_630_graph_exact=false);
 test("gt_budget_drift",auditExpanded,g,false,x=>x.expanded_input_bytes++);
 test("gt_missing_scope_field",auditExpanded,g,false,x=>delete x.original_scene_import_verified);
 test("gt_false_promotion",auditExpanded,g,false,x=>x.original_scene_import_verified=true);
 test("gt_preparation_only",auditExpanded,g,false,x=>x.status="AUTHENTICATED_EXPANDED_EXPORT_INPUT");
 test("gt_missing_partition",auditExpanded,g,false,x=>delete x.link_states_by_origin_class);
 test("wm_complete",auditRemaining,w,true);
 test("wm_missing_bundle",auditRemaining,w,false,x=>x.rows[0].bundle_built=false);
 test("wm_wrong_pass",auditRemaining,w,false,x=>x.rows[1].source_pass=1);
 test("wm_incompatible_stage",auditRemaining,w,false,x=>x.rows[0].compatible_pairs--);
 test("wm_wrong_named_graph",auditRemaining,w,false,x=>x.rows[0].named_graph_exact_pairs--);
 test("wm_wrong_flag",auditRemaining,w,false,x=>x.rows[0].fragment_keys.flag_mismatches=1);
 test("wm_lost_original",auditRemaining,w,false,x=>x.rows[0].compiler_callbacks[0].removed_original=1);
 test("wm_multiple_tag",auditRemaining,w,false,x=>x.rows[0].lightmode.value_count=2);
 test("wm_svc_regression",auditRemaining,w,false,x=>x.svc_used=true);
 test("wm_missing_calibration",auditRemaining,w,false,x=>delete x.same_run_dxc_controls["7"]);
 test("wm_false_promotion",auditRemaining,w,false,x=>x.engine_routes_verified=true);
 test("wm_preflight_only",auditRemaining,w,false,x=>{x.status="PREPARED_REMAINING_RESTRICTED_ROUTERS";delete x.rows});
 return {synthetic_only:true,cases,passed:cases.filter(x=>x.pass).length,total:cases.length};
}
const args=process.argv.slice(2);
if(args.length===1&&args[0]==='--self-test'){const r=selfTest();console.log(JSON.stringify(r,null,2));process.exitCode=r.passed===r.total?0:2;}else if(args.length===2&&['gt','wm'].includes(args[0])){try{const raw=fs.readFileSync(args[1],'utf8');if(raw.length>4000000)throw Error('receipt size');const r=(args[0]==='gt'?auditExpanded:auditRemaining)(JSON.parse(raw));console.log(JSON.stringify(r,null,2));process.exitCode=r.pass?0:2;}catch{console.log(JSON.stringify({pass:false,error:'invalid receipt'}));process.exitCode=2;}}else{console.error('usage: --self-test or gt|wm <aggregate-json>');process.exitCode=2;}
