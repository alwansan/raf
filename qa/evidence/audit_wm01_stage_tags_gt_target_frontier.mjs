// Independent checks of completed safe aggregates; not a scene load or GPU capture.
import fs from "node:fs";
const need=(v,k)=>{if(!v)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0),none=(x,ks)=>ks.every(k=>x[k]===false);
function audit(a){
 const [w,prevW,g,prevG,f,prevF,stages]=a;
 need(w.status==="OBSERVED_SKYBOX_STAGE_TAGGED_UNIFORMS"&&w.measurement_complete===true&&w.phase==="complete"&&w.same_run_candidate_calibration_exact===true,"wm_status");
 need(none(w,["XAPK","actual_uniform_delivery_verified","exact_source_buffer_layout_verified","game_runtime","general_encoding_proven","matrix_orientation_verified","original_numeric_values_verified","original_payload_exported","physical_phone","white_mesh_repair_verified"]),"wm_scope");
 need(prevW.run_id===47650538856&&prevW.conclusion==="success"&&prevW.observation.old_aggregate_reproduced===true&&prevW.observation.heldout_binding_calibration.combined.distinct_coordinates===2,"prior_tag");
 need(w.authored_distinct_stage_coordinates===2&&w.authored_new_stage_coordinates===0&&w.authored_control_tables.length===3&&w.authored_control_tables.every(x=>eq(x,{counts:{expected:7,matrix_candidate:1,metadata_multiplicity_exact:6,static_direct_load:7,unique_member:7},exact:true})),"control_population");
 const row=(n,m,k,u)=>({actual_direct_load:m,both_direct_load:m,matrix_representation_candidate:k,original_direct_load:n,original_named_rows:n,unique_stage_tagged_member_candidate:m,...(u?{unsupported_source_shape:u}:{})});
 const v={known_engine_symbol:row(4,4,3,0),unresolved_owner:row(11,11,6,0)},z={saved_material:row(2,2,0,0),unresolved_owner:row(28,27,0,1)};
 need(w.source_candidate_counts.vertex.length===3&&w.source_candidate_counts.vertex.every(x=>eq(x,v))&&w.source_candidate_counts.fragment.length===3&&w.source_candidate_counts.fragment.every(x=>eq(x,z)),"source_candidates");
 need(stages.length===2&&eq(stages[0],stages[1]),"prior_combined_stage_replay");
 need(prevG.run===47650628599&&prevG.conclusion==="success"&&sum(prevG.controls_passed)===343&&prevG.cleanup_pass===true,"gt_prior");
 const {target_fields_diagnostic:d,...rest}=g;
 need(eq(rest,prevG.observed)&&g.providers_read===151&&none(g,["XAPK","actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"]),"gt_replay_scope");
 need(d.distinct_root_fields===2&&d.distinct_target_fields===3&&d.distinct_target_owners===1&&eq(d.sites.map(x=>x.focus),[3,4,5]),"target_identity");
 const path={depth:2,fields:[0,1,1,0,0],nested_types:[0,1,0,0],outcome:2,owner_base:1,receiver:2,root_type:2,serialization:[0,0,1,0,1]};
 need(d.sites.every(s=>s.paths.length===2&&s.paths.every(x=>eq(x,path))),"target_paths");
 need(prevF.run===47645920905&&prevF.conclusion==="success"&&prevF.cleanup_pass===true&&prevF.observed.frontier===6520&&prevF.observed.prior_reciprocal===6519&&prevF.observed.unresolved===1&&eq(f.census,prevF.observed.census),"frontier_prior");
 need(f.status==="OBSERVED_ORIGINAL_FRONTIER_STREAM_OWNER"&&f.exact_prior_nonchild_aggregate_replayed===true&&f.original_export_unchanged===true&&f.whole_frontier_verified===true&&none(f,["XAPK","complete_scene_closure_verified","device","full_transform_stream_repeated","original_scene_loaded","production","projection_authorized","residual_component_audit_repeated"]),"frontier_scope");
 need(f.byte_limit===8388608&&f.max_depth===48&&f.max_events===4000000&&f.scene_count===3&&f.route===1&&f.selected_endpoints===1&&f.prior_reciprocal===6519&&f.frontier===6520&&f.reciprocal===6520&&f.unresolved===0,"frontier_population");
 need(eq(f.census,{body_bytes:13844894,line_count:694243,long_lines:0,max_line_bytes:80,reason:1})&&eq(f.proof,{owner_list_entries:3,reciprocal_owner:true,reciprocal_pair:true,stream:{bytes_consumed:13844894,events:2004215,max_depth:5,top_level_fields:15},unique_component_entry:true})&&f.proof.stream.bytes_consumed===f.census.body_bytes&&f.proof.stream.events<=f.max_events&&f.proof.stream.max_depth<=f.max_depth&&f.reciprocal===f.prior_reciprocal+Number(f.proof.reciprocal_pair),"stream_proof");
 return {wm:{classification:"STATIC_STAGE_TAG_MEMBER_CANDIDATES_44_OF_45",vertex:15,fragment:29,matrix_candidates:9,unsupported:1,new_authored_coordinates:0,original_runtime_verified:false},gt:{classification:"SIX_EXACT_STATIC_TARGET_FIELD_PATH_OBSERVATIONS",target_paths:6,distinct_root_fields:2,distinct_target_fields:3,live_values_verified:false},frontier:{classification:"SCOPED_RECIPROCAL_FRONTIER_6520_OF_6520",reciprocal:6520,unresolved:0,new_streamed_pairs:1,complete_scene_closure_verified:false}};
}
function controls(a){audit(a);let n=1;const bad=f=>{const b=JSON.parse(JSON.stringify(a));f(b);let rejected=false;try{audit(b)}catch{rejected=true}need(rejected,"negative");n++};
 bad(b=>b[0].general_encoding_proven=true);bad(b=>b[0].authored_new_stage_coordinates=1);bad(b=>b[0].authored_control_tables[0].counts.unique_member=6);bad(b=>b[0].source_candidate_counts.fragment[0].unresolved_owner.unique_stage_tagged_member_candidate=28);bad(b=>b[0].source_candidate_counts.vertex[1].known_engine_symbol.matrix_representation_candidate=4);bad(b=>b[0].actual_uniform_delivery_verified=true);
 bad(b=>b[2].target_fields_diagnostic.distinct_root_fields=3);bad(b=>b[2].target_fields_diagnostic.sites[0].paths.pop());bad(b=>b[2].target_fields_diagnostic.sites[1].paths[0].receiver=3);bad(b=>b[2].scene_association_verified=true);
 bad(b=>b[4].proof.stream.bytes_consumed--);bad(b=>b[4].proof.reciprocal_owner=false);bad(b=>b[4].reciprocal=6519);bad(b=>b[4].complete_scene_closure_verified=true);bad(b=>b[4].original_scene_loaded=true);bad(b=>b[4].full_transform_stream_repeated=true);bad(b=>b[6][1][0].saved_float_rows++);return n;}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==7)throw Error("usage: [--controls] wm-official.json wm-prior-oracle.json gt-official.json gt-prior.json frontier-official.json frontier-prior.json two-stage-layout-pairs.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
