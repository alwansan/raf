import fs from 'node:fs';
// Source owner light/provider eligibility audit, not measured illumination. Exact prior scene aggregate replay plus separate partitions.
function auditScene(o){
 const c={},n=(x,m)=>Number.isSafeInteger(x)&&x>=0&&x<=m,sum=(r,ks)=>ks.reduce((a,k)=>a+(r[k]??0),0),only=(r,keys,max)=>r&&Object.entries(r).every(([k,v])=>keys.includes(k)&&n(v,max));
 const N=5883,M=o?.mapped_relative_hierarchy_nodes;
 c.scope=o?.status==='OBSERVED_PRIORITY_NATIVE_SCENE_CONTEXT'&&o.phase==='complete'&&o.source_unchanged===true&&o.priority_slots===N&&o.priority_materials===3&&o.source_native_graphs_exact===N&&o.exact_geometry_witnesses===3&&['original_identifiers_exported','original_payload_exported','production','device','XAPK','direct_ancestor_trace_verified','original_scene_lighting_verified','original_runtime_keyword_route_verified'].every(k=>o[k]===false);
 const states=['exact_relative_chain','node_field_drift','depth_drift','hierarchy_alias','native_hierarchy_unproved','source_hierarchy_unproved'],active=['source_serialized_hierarchy_active_slots','export_serialized_hierarchy_active_slots'];
 const t=o.slot_context_counts??{};
 c.slots=only(t,states.concat(active),N)&&sum(t,states)===N&&o.all_priority_relative_chains_exact===((t.exact_relative_chain??0)===N)&&(t.source_serialized_hierarchy_active_slots??0)<=N-(t.source_hierarchy_unproved??0)&&(t.export_serialized_hierarchy_active_slots??0)<=N-(t.source_hierarchy_unproved??0)-(t.native_hierarchy_unproved??0);
 c.nodes=n(o.source_unique_hierarchy_nodes,1000000)&&n(M,o.source_unique_hierarchy_nodes)&&n(o.source_owner_count,N)&&n(o.actual_scene_files,N)&&only(o.actual_file_kinds,['.unity','.prefab','.asset','other'],N)&&Object.values(o.actual_file_kinds??{}).reduce((a,b)=>a+b,0)===o.actual_scene_files;
 const fields=['active','layer','position','rotation','scale'],f=o.unique_node_field_counts??{},d=o.trs_drift_classification??{},cats=['signed_zero_only','exact_quaternion_sign_only','within_one_ulp','within_four_ulp','absolute_at_most_1e6','absolute_at_most_1e4','absolute_over_1e4'];
 c.fields=only(f,fields.flatMap(k=>[k+'_exact',k+'_drift']),M)&&fields.every(k=>(f[k+'_exact']??0)+(f[k+'_drift']??0)===M);
 c.trs=only(d,['position','rotation'].flatMap(k=>cats.map(x=>k+'_'+x)),M)&&['position','rotation'].every(k=>sum(d,cats.map(x=>k+'_'+x))===(f[k+'_drift']??0))&&(d.position_exact_quaternion_sign_only??0)===0;
 const l=o.source_lighting_counts??{},x=o.source_lighting_context??{},types=['spot','directional','point','area','disc','other','unproved'];
 c.lighting=n(l.light_headers,1000000)&&n(l.render_settings,1000000)&&only(l,['render_settings','ambient_mode_known','ambient_mode_unproved','sun_null','sun_local_typed','sun_unproved','render_settings_unproved','light_headers','light_active','light_inactive','light_unproved',...['active','inactive','unproved'].flatMap(k=>types.map(y=>'light_'+k+'_type_'+y))],1000000)&&sum(l,['light_active','light_inactive','light_unproved'])===l.light_headers&&['active','inactive','unproved'].every(k=>sum(l,types.map(y=>'light_'+k+'_type_'+y))<=(l['light_'+k]??0))&&sum(l,['ambient_mode_known','ambient_mode_unproved'])<=l.render_settings&&sum(l,['sun_null','sun_local_typed','sun_unproved'])<=l.render_settings;
 c.owners=only(x,['source_owners_with_active_directional','slots_in_owners_with_active_directional','source_owners_with_typed_sun'],N)&&n(x.source_owners_with_active_directional,o.source_owner_count)&&n(x.source_owners_with_typed_sun,o.source_owner_count)&&x.source_owners_with_active_directional<=(l.light_active_type_directional??0)&&x.source_owners_with_typed_sun<=(l.sun_local_typed??0)&&(x.source_owners_with_active_directional!==0||x.slots_in_owners_with_active_directional===0);
 const rf=o.source_renderer_fields??{};c.renderer=Object.values(rf).every(v=>n(v,N))&&sum(rf,['cast_shadows_0','cast_shadows_1'])<=N&&(rf.enabled_yes??0)<=N;
 const admitted=Object.values(c).every(v=>v===true);
 const signedOnly=admitted&&M===o.source_unique_hierarchy_nodes&&sum(t,['exact_relative_chain','node_field_drift'])===N&&['active','layer','scale'].every(k=>(f[k+'_drift']??0)===0)&&['position','rotation'].every(k=>(d[k+'_signed_zero_only']??0)===(f[k+'_drift']??0));
 return {checks:c,measurement_admitted:admitted,all_mapped_relative_node_fields_numerically_equal:signedOnly,source_ancestor_identity_proved:false,original_light_influence_proved:false,original_runtime_proved:false};
}
function auditProvider(prior,o,base){
 const c={},n=(x,m)=>Number.isSafeInteger(x)&&x>=0&&x<=m,eq=(a,b)=>a===b||!!a&&!!b&&typeof a==='object'&&typeof b==='object'&&Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&eq(a[k],b[k]));
 c.base=base(o).measurement_admitted===true;
 c.replay=base(prior).measurement_admitted===true&&Object.entries(prior).every(([k,v])=>eq(o[k],v));
 c.scope=['source_point_layer_influence_verified','source_ambient_runtime_binding_verified','source_point_world_position_runtime_verified'].every(k=>o[k]===false);
 const q=o.source_light_provider_counts??{},r=o.source_point_layer_relation_counts??{},l=o.source_lighting_counts??{},N=o.priority_slots;
 const num=['finite_nonnegative','absent','unproved'],col=['finite_rgba','absent','unproved'],mode=['0','1','3','unproved'],sum=ks=>ks.reduce((a,k)=>a+(q[k]??0),0),prefix=(k,vs)=>vs.map(v=>k+'_'+v),fields=[['ambient_mode',mode],['ambient_intensity',num],...['sky','equator','ground','legacy'].map(k=>['ambient_'+k,col])],pointFields=[['point_mask',['known','unproved']],['point_color',col],['point_intensity',num],['point_range',num],['point_position',['math_composed','unproved']]];
 const basekeys=['render_settings_headers','render_settings_body_unproved','inactive_lights','active_local_point_lights','light_activation_unproved','active_type_unproved','active_nonpoint_lights','light_owner_or_activation_unproved'];
 const keys=basekeys.concat(fields.flatMap(([k,v])=>prefix(k,v)),pointFields.flatMap(([k,v])=>prefix(k,v)));
 c.schema=Object.entries(q).every(([k,v])=>keys.includes(k)&&n(v,Math.max(l.light_headers??0,l.render_settings??0)))&&n(q.render_settings_headers,l.render_settings)&&n(q.active_local_point_lights,l.light_headers);
 c.lights=q.active_local_point_lights===(l.light_active_type_point??0)&&sum(basekeys.filter(k=>!k.startsWith('render_settings')))===l.light_headers&&pointFields.every(([k,v])=>sum(prefix(k,v))===q.active_local_point_lights);
 c.ambient=q.render_settings_headers===l.render_settings&&fields.every(([k,v])=>sum(prefix(k,v))===q.render_settings_headers-(q.render_settings_body_unproved??0));
 const rs=['source_layer_unproved','known_local_point_mask_includes','local_point_mask_unproved','known_local_point_mask_excludes','no_serialized_active_local_point'];
 c.layer=Object.entries(r).every(([k,v])=>rs.includes(k)&&n(v,N))&&rs.reduce((a,k)=>a+(r[k]??0),0)===N&&((q.point_mask_known??0)>0||((r.known_local_point_mask_includes??0)+(r.known_local_point_mask_excludes??0)===0));
 const admitted=Object.values(c).every(x=>x===true);
 return {checks:c,measurement_admitted:admitted,point_lights:q.active_local_point_lights,eligible_slots:r.known_local_point_mask_includes??0,no_local_point_slots:r.no_serialized_active_local_point??0,ambient_headers:q.render_settings_headers,source_layer_mask_eligibility_proved:admitted,actual_light_influence_proved:false,actual_ambient_binding_proved:false};
}
try{const a=process.argv.slice(2);if(a.length!==2)throw Error('usage');const r=auditProvider(...a.map(p=>JSON.parse(fs.readFileSync(p,'utf8'))),auditScene);console.log(JSON.stringify(r,null,2));process.exitCode=r.measurement_admitted?0:2;}catch{console.log(JSON.stringify({measurement_admitted:false}));process.exitCode=2;}
