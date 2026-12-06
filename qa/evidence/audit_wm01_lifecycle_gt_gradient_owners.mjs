// Independent aggregate-only lab audit. Authenticate job/head/artifact metadata separately.
// Usage: node qa/evidence/audit_wm01_lifecycle_gt_gradient_owners.mjs WM_LOG WM_PRIOR_JSON GT_LOG GT_PRIOR_JSON
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,g,gp){
 const old=wp.observation, p=old.upstream_provenance, u=w.lifecycle_return_provenance;
 need(wp.run_id===47676369073&&wp.job_id===146167043224&&wp.head_sha==="bacaeb2416466e5681caea2323f569aecc88faa8"&&wp.conclusion==="success"&&old.status==="OBSERVED_COLOR_UPSTREAM_WRITERS"&&old.original_runtime_numeric_value_verified===false&&p.exact_upstream_writer_expressions===11&&p.total_upstream_writer_sites===14&&p.distinct_new_fields===5&&p.curve_receiver_exact_animation_curve===true&&p.normalized_time_exact_writer_expressions===2&&p.curve_receiver_observed_direct_stores===0,"WM pinned prior");
 need(w.status==="OBSERVED_COLOR_LIFECYCLE_RETURNS"&&w.phase==="complete"&&w.measurement_complete===true&&w.ordinal===4&&["XAPK","game_runtime","physical_phone","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified"].every(k=>w[k]===false),"WM scope");
 need(u.original_runtime_values_admitted===false&&u.distinct_new_return_fields===0&&eq(u.return_dependency_fields,[])&&u.provider_rows.length===2&&u.total_return_sites===8&&u.exact_return_expressions===2,"WM total");
 for(let i=0;i<2;i++){
  const r=u.provider_rows[i],b=r.body_census,t=b.return_roots;
  need(r.primary_field===[0,2][i]&&r.provider_group===[0,6][i]&&r.control_flow_and_runtime_value_verified===false&&r.total_return_sites===4&&r.exact_return_expressions===1&&r.return_sites.length===4&&b.unique_declared_body===true&&b.conditional_branches===1&&b.body_field_read_sites===3&&b.distinct_body_read_fields===3&&b.body_field_address_sites===0&&b.unresolved_call_sites===0&&b.body_call_sites===[4,3][i]&&b.body_call_exact_definitions===b.body_call_sites&&b.distinct_declared_call_targets===[2,1][i]&&b.body_call_declared_managed_bodies===[4,0][i]&&b.body_call_internal_declarations===[0,3][i]&&eq(b.body_call_kind_counts,i?{virtual:3}:{direct:1,virtual:3})&&eq(b.body_call_api_counts,i?{curve:3}:{color:4}),"WM provider census "+i);
  need(t.expressions===4&&t.trace_counts.roots===4&&t.trace_counts.bounded_stack_graph_complete===1&&t.trace_counts.unsupported===3&&t.trace_counts.virtual_dispatch_unproved===3&&eq(t.roots,i?{call:3,numeric_literal:1}:{call:4})&&t.finite_f32_literal_roots===i,"WM roots "+i);
  need(r.return_sites.slice(0,3).every(s=>s.bounded_expression_exact===false&&s.expression===null&&eq(s.operations,{}))&&r.return_sites[3].bounded_expression_exact===true&&eq(r.return_sites[3].expression,i?["f32","literal"]:["call",2,"color","UnityEngine.Color::get_white","direct",true,true,false]),"WM bounded returns "+i);
 }
 need(gp.run===47676524318&&gp.job===146167497781&&gp.head==="7ecd70718297ff2a642f5f30e947bac79f797eeb"&&gp.conclusion==="success"&&gp.controls_total===438,"GT pinned prior");
 const {palette_gradient_owners_diagnostic:a,...base}=g;
 need(eq(base,gp.observed),"GT exact prior replay");
 need(g.providers_read===151&&g.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION"&&["XAPK","actual_sh_values_verified","device","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 const prev=g.palette_gradient_arrays_diagnostic;
 need(prev.inputs.length===3&&prev.inputs.every((x,i)=>x.field===i+1&&x.vector_match===2)&&a.inputs.length===3&&a.inputs.every((x,i)=>x.field===prev.inputs[i].field&&x.owner===1&&x.same_selector_owner===1&&x.selector_shape===2),"GT field and owner join");
 for(const x of a.inputs){const r=x.receiver;need(r.direct.kind===8&&r.direct.path===null&&r.local_entry===0&&r.local_match===2&&r.local_outcome===4&&r.local_stores===1&&r.stores.length===1,"GT local chain");const s=r.stores[0];need(s.outcome===2&&s.states===1&&eq(s.categories,[0,0,0,0,0,1,0,0,0,0])&&s.origins.length===1,"GT unique local producer");const o=s.origins[0];need(o.kind===5&&o.array_element===0&&o.source_field===0&&o.source_match===0&&o.source_shape===0&&o.source_owner===0&&eq(o.path,{depth:3,fields:[0,1,2,0,0],nested_types:[0,0,2,0],outcome:2,owner_base:1,receiver:2,root_type:2,serialization:[0,0,3,0,0]}),"GT typed receiver path")}
 need(eq(a.source_fields,[])&&a.owners.length===1&&a.owners[0].id===1&&eq(a.owners[0].schema,{cycles:0,depth_limited:0,excluded:0,owner_base:4,paths:[{depth:1,owner_base:2,root_field:1,root_type:1,serialization:[2],shapes:[1]}],root_fields:1,root_types:1,serializable:true}),"GT candidate schema not asset instance");
 return ["STATIC_TWO_PROVIDER_BODIES_SIX_DYNAMIC_RETURNS_UNRESOLVED","STATIC_TYPED_RECEIVER_PATH_AND_SCRIPTABLEOBJECT_SCHEMA_NOT_ASSET_BINDING"];
}
const [wl,wp,gl,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_LIFECYCLE_RETURNS'),JSON.parse(wp),marker(gl,'GT_MANAGED_LIGHT_PALETTE_GRADIENT_OWNERS_CENSUS'),JSON.parse(gp))));
