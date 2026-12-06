// Independent aggregate-only audit of the exact historical black-sky input census.
// Missing debug names are not absent buffers; empty fragment table list does
// not exclude combined-program metadata. No actual values or ownership proof.
import fs from "node:fs";
function audit(r){
 const need=(x,l)=>{if(!x)throw Error(l)},n=x=>Number.isSafeInteger(x)&&x>=0,eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const keys=(a,b)=>a&&typeof a==="object"&&Object.keys(a).sort().join(",")===[...b].sort().join(",");
 need(r.run_id===47625556911&&r.job_id===146006131734&&r.head_sha==="3f8d1840dadc0f10dba3adf31541cc65e179c0d2"&&r.conclusion==="success"&&r.authored_controls===14&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,layout=r.layout;
 need(o.status==="OBSERVED_SKYBOX_BLACK_INPUT_CONTRACT"&&o.phase==="complete"&&o.measurement_complete===true&&layout.all_named_image_graphs_exact===true&&layout.material.colors_exact===6&&layout.material.floats_exact===20&&layout.material.textures===0,"prior_layout");
 need(["actual_runtime_input_values_verified","black_sky_root_cause_verified","game_runtime","original_payload_exported","original_texture_ownership_verified","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false),"scope");
 const stages=["vertex","fragment"];
 need(keys(o.reflection_comparison,stages)&&keys(o.metadata_comparison,stages),"stage_partition");
 const totals={};
 for(const stage of stages){
   const p=o.reflection_comparison[stage],c=p.counts,g=p.ownership_groups;
   const expected=stage==="vertex"?{generated_padding:135,known_engine_symbol:4,unresolved_owner:11}:{generated_padding:9,saved_material:2,unresolved_owner:28};
   need(keys(g,Object.keys(expected))&&keys(c,["actual_nested_rows_unproved","actual_only_name_rows","actual_rows","missing_reflected_name","original_nested_rows_unproved","original_rows"]),"reflection_schema");
   need(Object.values(c).every(n)&&c.actual_nested_rows_unproved===0&&c.original_nested_rows_unproved===0,"reflection_bounds");
   let total=0;
   for(const [k,v] of Object.entries(expected)){
     need(keys(g[k],["original_rows","missing_reflected_name"])&&g[k].original_rows===v&&g[k].missing_reflected_name===v,"reflection_group");total+=v;
   }
   need(c.original_rows===total&&c.actual_rows===total&&c.missing_reflected_name===total&&c.actual_only_name_rows===total,"reflection_partition");
   totals[stage]=total;
 }
 const v=o.metadata_comparison.vertex;
 need(Array.isArray(v)&&v.length===3&&Array.isArray(o.metadata_comparison.fragment)&&o.metadata_comparison.fragment.length===0,"metadata_storage");
 for(const row of v){
   const c=row.counts,g=row.ownership_groups;
   need(keys(c,["ambiguous","block_name_exact","metadata_nested_rows_unproved","metadata_numeric_rows","name_present","offset_exact","original_named_rows"])&&Object.values(c).every(n),"metadata_counts");
   need(keys(g,["generated_padding","known_engine_symbol","unresolved_owner"])&&Object.keys(g.generated_padding).length===0,"metadata_groups");
   need(c.original_named_rows===15&&c.metadata_numeric_rows===45&&c.metadata_nested_rows_unproved===0,"metadata_population");
   const e=g.known_engine_symbol,u=g.unresolved_owner;
   need(keys(e,["block_name_exact","name_present","offset_exact","original_named_rows"])&&keys(u,["ambiguous","block_name_exact","name_present","offset_exact","original_named_rows"]),"ownership_group_schema");
   need(e.original_named_rows===4&&e.name_present===4&&e.offset_exact===4&&e.block_name_exact===4&&u.original_named_rows===11&&u.name_present===10&&u.ambiguous===1&&u.offset_exact===7&&u.block_name_exact===0,"ownership_group_counts");
   need(c.name_present===e.name_present+u.name_present&&c.ambiguous===u.ambiguous&&c.name_present+c.ambiguous===c.original_named_rows&&c.offset_exact===e.offset_exact+u.offset_exact&&c.block_name_exact===e.block_name_exact+u.block_name_exact,"metadata_partition");
 }
 need(o.material_saved_texture_count===0&&keys(o.original_image_input_roles,["unresolved_owner"])&&keys(o.original_image_input_roles.unresolved_owner,["texture2D","textureCube"])&&o.original_image_input_roles.unresolved_owner.texture2D===3&&o.original_image_input_roles.unresolved_owner.textureCube===2,"image_roles");
 return {classification:"STATIC_INPUT_CENSUS_ONLY",reflected_vertex_rows:totals.vertex,reflected_fragment_rows:totals.fragment,vertex_metadata_tables:3,metadata_rows_per_table:45,unique_vertex_name_matches_per_table:14,vertex_offsets_exact_per_table:11,known_engine_names_offsets_blocks_exact_per_table:4,saved_color_reflected_rows:2,fragment_metadata_tables_observed:0,fragment_metadata_absence_proven:false,unresolved_image_inputs:5,numeric_shape_equivalence_verified:false,actual_runtime_values_verified:false,root_cause_verified:false};
}
function controls(r){
 let k=0;const a=audit(r);if(a.unresolved_image_inputs!==5||a.fragment_metadata_absence_proven||a.root_cause_verified)throw Error("positive");k++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(r));fn(x);let rejected=false;try{audit(x)}catch{rejected=true}if(!rejected)throw Error("negative");k++};
 bad(x=>x.observation.black_sky_root_cause_verified=true);
 bad(x=>x.observation.actual_runtime_input_values_verified=true);
 bad(x=>x.observation.original_texture_ownership_verified=true);
 bad(x=>x.observation.reflection_comparison.vertex.counts.original_rows--);
 bad(x=>x.observation.reflection_comparison.fragment.ownership_groups.saved_material.original_rows=3);
 bad(x=>x.observation.metadata_comparison.vertex[0].counts.name_present=15);
 bad(x=>x.observation.metadata_comparison.vertex[1].ownership_groups.unresolved_owner.ambiguous=0);
 bad(x=>x.observation.metadata_comparison.vertex[2].counts.offset_exact=15);
 bad(x=>x.observation.metadata_comparison.vertex.pop());
 bad(x=>x.observation.metadata_comparison.fragment.push({}));
 bad(x=>x.observation.original_image_input_roles.unresolved_owner.textureCube=3);
 bad(x=>x.observation.material_saved_texture_count=1);
 bad(x=>x.layout.all_named_image_graphs_exact=false);
 bad(x=>x.cleanup.job_step="failure");
 return k;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==1)throw Error("usage: [--controls] receipt.json");const r=JSON.parse(fs.readFileSync(p[0],"utf8"));console.log(JSON.stringify(t?{controls:controls(r)}:audit(r)));
