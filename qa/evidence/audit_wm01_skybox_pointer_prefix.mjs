// Historical prefix evidence only. Two readers share a metadata schema and one writer.
// Matching typed candidates are not authenticated payloads or runtime ownership.
import fs from "node:fs";
function audit(r,p){
 const need=(x,l)=>{if(!x)throw Error(l)},sum=a=>a.reduce((x,y)=>x+y,0);
 const can=x=>Array.isArray(x)?`[${x.map(can).join(",")}]`:x&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>can(a)===can(b);
 need(r.run_id===47634315545&&r.job_id===146033801050&&r.head_sha==="ee9c65f6d35237c4367f1b870f93d6c7d2453288"&&r.conclusion==="success"&&r.authored_controls===5&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 need(p.run_id===47633380178&&p.conclusion==="success","prior");
 const o=r.observation,old=p.observation,d=o.script_layout;
 need(o.status==="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX"&&o.phase==="complete"&&o.script_layout_phase==="complete"&&o.prefix_only_diagnostic===true,"source");
 need(["exact_original_pair_reproduced","source_owners_rehashed","managed_files_rehashed"].every(k=>o[k]===true),"authentication");
 need(["XAPK","actual_global_setter_verified","actual_setter_execution_verified","actual_texture_contents_verified","black_sky_root_cause_verified","full_script_layout_verified","game_runtime","original_payload_exported","original_texture_argument_verified","original_texture_ownership_verified","original_texture_payload_verified","physical_phone","white_mesh_repair_verified"].every(k=>o[k]===false),"scope");
 need(eq(o.scan,old.scan)&&eq(o.operand_classes,old.operand_classes)&&eq(o.candidate_groups,old.candidate_groups)&&o.scan.selected_scene_caller_type_instances===0,"prior_population");
 const {instances,...layout}=d,{instances:priorInstances,...priorLayout}=old.script_layout;
 need(eq(layout,priorLayout)&&d.both_strict_full_body_roundtrip_exact===false&&d.original_asset_modified===false&&instances.length===2&&priorInstances.length===2,"layout");
 const order=[...instances].sort((a,b)=>a.bytes-b.bytes),prev=[...priorInstances].sort((a,b)=>a.bytes-b.bytes);
 for(let i=0;i<2;i++){
   const {prefix:x,...rest}=order[i];
   need(eq(rest,prev[i])&&rest.admission==="layout_unproved","exact_walk_replay");
   need(x.admission==="metadata_prefix_two_readers_roundtrip_exact"&&x.header_exact===true&&x.target_pointer_values_agree===true&&x.both_prefix_raw_roundtrips_exact===true&&x.nonzero_alignment_bytes===0,"prefix_gate");
   need(x.prefix_bytes===140&&x.prefix_children===13&&x.complete_body_bytes===rest.bytes&&x.prefix_bytes+x.remaining_bytes===rest.bytes&&x.prefix_bytes<rest.independent_walk.completed_prefix_bytes,"prefix_extent");
 }
 const fields=["inputs_with_both_typed_prefix_candidates","inputs_with_matching_dimension_serialized_candidate","inputs_with_two_agreeing_typed_prefix_candidates","inputs_with_unique_matching_dimension_candidate"];
 const zero=["inputs_with_multiple_matching_dimension_candidates","inputs_with_selected_scene_matching_candidate","inputs_with_two_disagreeing_typed_prefix_candidates"];
 need(eq(Object.keys(o.prefix_candidate_groups).sort(),["texture2D","textureCube"]),"groups");
 let inputs=0,observations=0;
 for(const [k,v] of Object.entries(o.prefix_candidate_groups)){
   const n=k==="texture2D"?3:2,typ=k==="texture2D"?"typed_Texture2D":"typed_Cubemap";
   need(eq(Object.keys(v.counts).sort(),["image_inputs",...fields,...zero].sort())&&v.counts.image_inputs===n&&fields.every(f=>v.counts[f]===n)&&zero.every(f=>v.counts[f]===0)&&eq(v.operand_classes,{this_field_chain:n})&&eq(v.serialized_edge_states,{[typ]:2*n}),"prefix_candidates");
   inputs+=n;observations+=v.serialized_edge_states[typ];
 }
 const m=o.prefix_asset_metadata;
 need(inputs===5&&observations===10&&m.distinct_prefix_candidate_assets===5&&eq(m.states,{strict_metadata_read:5})&&m.payload_authenticated===false,"metadata");
 need(eq(m.dimension_counts,{"1024x1024":1,"256x256":2,"512x512":2})&&eq(m.mip_count_counts,{"1":4,"10":1})&&eq(m.texture_format_enum_counts,{"10":2,"12":2,"25":1})&&eq(m.stream_descriptor_counts,{external:5}),"metadata_partition");
 need([m.dimension_counts,m.mip_count_counts,m.texture_format_enum_counts,m.stream_descriptor_counts].every(a=>sum(Object.values(a))===inputs),"metadata_total");
 return {classification:"TWO_READER_TYPED_PREFIX_CANDIDATES_ONLY",instances:2,prefix_bytes_per_instance:140,prefix_children_per_instance:13,typed_prefix_observations:10,agreeing_distinct_candidate_assets:5,texture2d:3,cubemap:2,external_stream_descriptors:5,full_layout_verified:false,independent_field_order_verified:false,original_texture_ownership_verified:false,payload_authenticated:false,actual_setter_execution_verified:false,game_repair_verified:false};
}
function controls(r,p){
 let n=0;if(audit(r,p).agreeing_distinct_candidate_assets!==5)throw Error("positive");n++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};
 bad(x=>x.observation.script_layout.instances[0].prefix.remaining_bytes--);
 bad(x=>x.observation.script_layout.instances[1].prefix.target_pointer_values_agree=false);
 bad(x=>x.observation.script_layout.instances[0].prefix.both_prefix_raw_roundtrips_exact=false);
 bad(x=>x.observation.script_layout.instances[0].prefix.header_exact=false);
 bad(x=>x.observation.script_layout.instances[1].prefix.nonzero_alignment_bytes=1);
 bad(x=>x.observation.prefix_candidate_groups.textureCube.counts.inputs_with_two_agreeing_typed_prefix_candidates=1);
 bad(x=>x.observation.prefix_candidate_groups.texture2D.serialized_edge_states.typed_Texture2D=5);
 bad(x=>x.observation.candidate_groups.texture2D.counts.inputs_with_unique_matching_dimension_candidate=3);
 bad(x=>x.observation.prefix_asset_metadata.distinct_prefix_candidate_assets=4);
 bad(x=>x.observation.prefix_asset_metadata.payload_authenticated=true);
 bad(x=>x.observation.prefix_asset_metadata.stream_descriptor_counts.external=4);
 bad(x=>x.observation.full_script_layout_verified=true);
 bad(x=>x.observation.original_texture_ownership_verified=true);
 bad(x=>x.observation.actual_setter_execution_verified=true);
 bad(x=>x.observation.script_layout.instances[0].independent_walk.completed_children++);
 bad((x,y)=>y.observation.scan.owner_count--);
 bad(x=>x.cleanup.job_step="failure");return n;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
