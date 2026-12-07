// Independent observed aggregate checks; official run/job/head/artifact identity authenticated separately. No live scene or dataflow proof.
function eq(a,b){const n=x=>Array.isArray(x)?x.map(n):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,n(x[k])])):x;return JSON.stringify(n(a))===JSON.stringify(n(b))}
function need(x,m){if(!x)throw Error(m)}
const categories=["extinst_glsl450_value_operand","extinst_other_or_shape","function_call_argument","phi_incoming_value","composite_insert_value","vector_extract_or_insert_dynamic","store_other_shape","arithmetic_or_conversion_other","image_or_sampling","access_chain_or_pointer","control_other_shape","composite_or_vector_other","other"];
const countKeys=["candidate_members","compared_member_pairs","equal_boundary_signature_multisets","differing_boundary_signature_multisets","cpu_traced_loads","unity_traced_loads","cpu_unsupported_loads","unity_unsupported_loads"];
const vectorKeys=["cpu_direct_presence","cpu_deeper_presence","unity_direct_presence","unity_deeper_presence"];
const flagKeys=["semantic_identity_verified","runtime_binding_verified","output_causality_verified"];
function auditRow(b,u,stage){
  need(eq(Object.keys(b).sort(),[...countKeys,...vectorKeys,...flagKeys,"categories"].sort())&&eq(b.categories,categories),"boundary schema");
  for(const k of countKeys)need(Number.isInteger(b[k])&&b[k]>=0,k);
  for(const k of flagKeys)need(b[k]===false,k);
  need(b.candidate_members===u.candidate_members&&b.compared_member_pairs===u.equal_use_signature_multisets+u.differing_use_signature_multisets&&b.equal_boundary_signature_multisets===b.compared_member_pairs&&b.differing_boundary_signature_multisets===0,"member partition");
  const n=stage.mask===3?(stage.stage==="vertex"?15:12):0,ext=stage.mask===3&&stage.stage==="vertex"?3:0,deep=categories.map((_,i)=>i===0?ext:i===4?n-ext:0),zero=categories.map(()=>0);
  for(const side of ["cpu","unity"]){
    need(b[side+"_traced_loads"]===n&&b[side+"_traced_loads"]===u[side+"_traced_loads"]&&b[side+"_unsupported_loads"]===n&&u[side+"_terminal_presence"][6]===n,"load replay");
    need(eq(b[side+"_direct_presence"],zero)&&eq(b[side+"_deeper_presence"],deep),"observed boundary margins");
  }return b;
}
export function auditBoundary(q,p){
  need(p.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_USE_DIAGNOSTIC"&&p.paired_member_use_stage_pairs===8&&p.paired_member_use_totals.cpu_traced_loads===54&&p.paired_member_use_totals.unity_traced_loads===54,"prior");
  need(q.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_BOUNDARY_DIAGNOSTIC"&&q.prior_member_use_exact_replay===true&&q.paired_member_boundary_stage_pairs===8&&q.stage_reports.length===8,"scope");
  const key=r=>JSON.stringify([r.arm,r.mask,r.stage]),map=new Map(p.stage_reports.map(x=>[key(x),x])),seen=new Set(),rows=[];
  for(const r of q.stage_reports){const k=key(r),old=map.get(k);need(old&&!seen.has(k),"stage identity");seen.add(k);const {paired_member_boundary_diagnostic:b,...base}=r;need(eq(base,old),"row replay");rows.push(auditRow(b,old.paired_member_use_diagnostic,r))}
  let {prior_member_use_exact_replay,paired_member_boundary_stage_pairs,paired_member_boundary_totals,...rest}=q;rest.status=p.status;rest.stage_reports=p.stage_reports;need(eq(rest,p),"whole prior replay");
  const t=Object.fromEntries(countKeys.map(k=>[k,rows.reduce((s,b)=>s+b[k],0)]));for(const k of vectorKeys)t[k]=categories.map((_,i)=>rows.reduce((s,b)=>s+b[k][i],0));for(const k of flagKeys)t[k]=false;t.categories=categories;need(eq(t,paired_member_boundary_totals),"aggregate");
  need(t.compared_member_pairs===14&&t.cpu_traced_loads===54&&t.cpu_deeper_presence[0]===6&&t.cpu_deeper_presence[4]===48&&q.admitted_layout_stages===0,"observed total");
  return {compared_member_pairs:14,loads_per_side:54,deeper_glsl_value_operand_presence:6,deeper_composite_insert_presence:48,direct_presence:0,all_still_unsupported:true,output_causality_verified:false};
}
export function auditOwners(q,p){
  for(const k of ["XAPK","actual_collection_empty_verified","actual_script_execution_verified","game_runtime","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","original_scene_selected","physical_phone","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_SAVED_ROOT_OWNER_ROUTES"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_registry_receipt_reproduced===true,"scope");
  need(p.status==="OBSERVED_SAVED_ROOT_REGISTRY_ROUTES"&&p.registry_route_provenance.complete_registry_scan===true&&p.registry_route_provenance.both_script_roots_share_serialized_owner===false&&eq(p.registry_route_provenance.registry_class_census,{}),"prior");
  const r=q.owner_route_provenance;
  need(r.authenticated_owner_count===82&&eq(r.owner_category_counts,{global_managers_file:1,level_serialized_file:40,resources_file:1,shared_assets_file:40})&&r.selected_owner_category==="level_serialized_file"&&eq(r.external_header_resolution_counts,{outside_authenticated_owners:124,within_authenticated_owners:688})&&r.distinct_declared_owner_edges===688,"graph bounds");
  need(r.loaded_scene_verified===false&&r.declared_owner_routes_are_not_object_pointer_proof===true&&eq(r.root_owners_have_declared_routes_to_each_other,[null,null]),"graph scope");
  need(r.root_rows.length===2,"root count");for(let i=0;i<2;i++){let x=r.root_rows[i];need(x.body_bytes===[6552,6604][i]&&x.owner_category==="level_serialized_file"&&x.direct_declared_external_from_selected_scene===false&&x.direct_declared_external_to_selected_scene===false&&x.distinct_authenticated_inbound_owners===0&&x.distinct_authenticated_outbound_owners===[2,4][i]&&x.root_to_selected_owner_hops===null&&x.selected_to_root_owner_hops===null,"root route");need(x.header_class_counts.GameObject===[7031,3164][i]&&x.header_class_counts.MonoBehaviour===[7508,5928][i]&&x.header_class_counts.RenderSettings===1,"root header");}
  need(r.selected_owner_header_class_counts.GameObject===61215&&r.selected_owner_header_class_counts.MonoBehaviour===5189&&r.selected_owner_header_class_counts.RenderSettings===1,"selected header");
  return {authenticated_owners:82,internal_declared_edges:688,external_headers_outside_scope:124,root_owners_are_distinct_level_files:true,root_inbound_owners:[0,0],bounded_routes_to_selected_owner:false,actual_scene_loaded_verified:false};
}
