// Independent aggregate-only lab verifier. No private source, raster or runtime execution claims.
// Usage: node qa/evidence/audit_wm01_upstream_gt_gradient_arrays.mjs WM_LOG WM_PRIOR_JSON GT_LOG GT_PRIOR_JSON
// Authenticate job, head, upload and artifact metadata separately.
import {readFileSync} from 'node:fs';
function marker(log,name){const rows=log.split("\n").filter(x=>x.includes(name+" {"));if(rows.length!==1)throw Error("marker multiplicity "+name+" "+rows.length);return JSON.parse(rows[0].slice(rows[0].indexOf(name+" {")+name.length+1));}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function need(ok,label){if(!ok)throw Error(label)}

function audit(w,wp,g,gp){
 const p=wp.observation.writer_provenance, u=w.upstream_provenance;
 need(wp.run_id===47673485336&&wp.job_id===146157810730&&wp.head_sha==="da8ab55b502478c9944ea0c6802fd674d76e2e1a"&&wp.conclusion==="success"&&p.exact_writer_expressions===7&&p.total_direct_writer_sites===9,"WM prior");
 need(w.status==="OBSERVED_COLOR_UPSTREAM_WRITERS"&&w.phase==="complete"&&w.measurement_complete===true&&w.ordinal===4&&["XAPK","game_runtime","physical_phone","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified"].every(k=>w[k]===false),"WM scope");
 need(u.rows.length===11&&p.additional_dependency_fields.length===11&&u.rows.every((r,i)=>{const a=p.additional_dependency_fields[i];return r.anonymous_field===i+3&&a.anonymous_field===r.anonymous_field&&r.prior_store_sites===a.store_sites&&r.prior_address_sites===a.address_sites&&r.metadata_serialization_candidate===a.metadata_serialization_candidate&&r.writer_sites.length===a.store_sites&&r.writer_sites.filter(x=>x.bounded_expression_exact===true).length===r.exact_writer_expressions&&r.writer_sites.every(x=>x.bounded_expression_exact===(x.expression!==null))&&r.writer_sites.filter(x=>x.constructor).length===a.constructor_stores&&r.writer_sites.filter(x=>x.named_lifecycle).length===a.named_lifecycle_stores}),"WM prior per-row census");
 need(u.total_upstream_writer_sites===14&&u.rows.reduce((n,r)=>n+r.writer_sites.length,0)===14&&u.exact_upstream_writer_expressions===11&&u.rows.reduce((n,r)=>n+r.exact_writer_expressions,0)===11&&eq(u.rows.filter(r=>r.prior_store_sites>r.exact_writer_expressions).map(r=>r.anonymous_field),[3,9,11]),"WM expression partition");
 need(eq(u.curve_dependency_ordinals,[7,8,9,10])&&u.curve_receiver_exact_animation_curve===true&&u.rows[4].framework_type_category==="animation_curve"&&u.rows[4].prior_store_sites===0&&u.curve_receiver_observed_direct_stores===0&&u.collection_type_category==="generic_list"&&u.rows[5].framework_type_category==="generic_list"&&u.index_type_category==="int"&&u.rows[6].framework_type_category==="int"&&u.time_type_category==="float"&&u.rows[7].framework_type_category==="float","WM curve chain");
 const t=u.rows[7].writer_sites;
 need(u.normalized_time_exact_writer_expressions===2&&t.length===2&&t.every(x=>x.named_lifecycle&&x.bounded_expression_exact&&!x.constructor)&&eq(t[0].expression,["add",["field",10,"float",["this"]],["mul",["field",17,"float",["this"]],["call",9,"time","UnityEngine.Time::get_deltaTime","direct",true,false,true]]])&&eq(t[1].expression,["f32","literal"]),"WM time expression");
 need(u.distinct_new_fields===5&&u.distinct_new_call_declarations===4&&eq(u.additional_frontier_fields.map(x=>x.anonymous_field),[14,15,16,17,18])&&u.additional_frontier_fields.every(x=>x.definition_count===1)&&eq(u.additional_frontier_fields.map(x=>x.store_sites),[3,1,0,2,0])&&u.additional_frontier_fields[3].framework_type_category==="float"&&u.additional_frontier_fields[3].writer_expression_counts.bounded_stack_graph_complete===1,"WM frontier");
 need(["original_curve_keys_verified","original_collection_index_verified","original_runtime_values_admitted"].every(k=>u[k]===false),"WM no runtime promotion");
 need(gp.run===47675557992&&gp.job===146164409321&&gp.head==="e3319fe63c646e990f44f932ad2d6d24ed2ac8ba"&&gp.conclusion==="success"&&gp.controls_total===433,"GT prior");
 const {palette_gradient_arrays_diagnostic:a,...base}=g;
 need(eq(base,gp.observed),"GT exact prior replay");
 need(g.providers_read===151&&g.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION"&&["XAPK","actual_sh_values_verified","device","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"GT scope");
 need(a.inputs.length===3&&a.inputs.every((x,i)=>x.field===i+1&&x.shape===1&&x.expected_shape===1&&x.element_role===1&&x.expected_element_role===1&&x.vector_match===2&&x.owner_serializable===1&&x.receiver_field_shape===0),"GT gradient vector types");
 need(a.endpoints.length===1&&a.endpoints[0].id===1&&a.endpoints[0].evaluations.length===3&&a.endpoints[0].evaluations.every((x,i)=>x.time===i+1&&eq(x.access,{argument:2,array_shape:1,element_match:2,element_role:1,index_class:i+1,index_kind:1,opcode:1})),"GT exact ldelem and indices");
 need(a.time_fields.length===3&&a.time_fields.every((x,i)=>x.id===i+1&&x.stores.length===[2,1,1][i]&&x.stores.every(s=>s.lifecycle===4&&s.expression.complete===true&&s.expression.match===2)),"GT time store counts");
 for(const s of a.time_fields[0].stores){const x=s.expression;need(x.kind===5&&x.op===4&&x.inputs.length===2&&x.inputs[0].kind===3&&x.inputs[0].field.depth===2&&x.inputs[0].field.outcome===2&&x.inputs[1].kind===1&&x.inputs.every(i=>i.complete&&i.match===2),"GT division operands")}
 for(const r of a.time_fields.slice(1)){const x=r.stores[0].expression;need(x.kind===4&&x.api===9&&x.call_kind===1&&x.raw_kind===1&&x.instance===0&&x.parameters===3&&eq(x.inputs.map(i=>i.kind),[1,1,3])&&x.inputs.every(i=>i.complete&&i.match===2)&&x.inputs[2].field.depth===1&&x.inputs[2].field.outcome===2,"GT typed Mathf input shape")}
 return ["STATIC_CURVE_AND_DELTA_TIME_WRITER_SHAPES_NOT_RUNTIME_STATE","STATIC_GRADIENT_ARRAY_TYPES_AND_INDICES_NOT_SCENE_VALUES"];
}
const [wl,wp,gl,gp]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(marker(wl,'WM01_COLOR_UPSTREAM_WRITERS'),JSON.parse(wp),marker(gl,'GT_MANAGED_LIGHT_PALETTE_GRADIENT_ARRAYS_CENSUS'),JSON.parse(gp))));
