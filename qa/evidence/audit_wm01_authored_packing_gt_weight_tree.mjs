// Published aggregate audit; source-free packing is not a runtime uniform proof.
import fs from "node:fs";
const need=(v,k)=>{if(!v)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(a){
 const [wr,st,w,prior,gr,g,old]=a;
 need(wr.run_id===47649570387&&wr.job_id===146082298733&&wr.head_sha==="690967850508978d234757b4f7825c1dbb5db73d"&&wr.conclusion==="success"&&eq(wr.observation,w)&&wr.cleanup.job_step==="success","wm_receipt");
 need(st.status==="PREPARED_AUTHORED_CBUFFER_LAYOUT"&&st.phase==="complete"&&st.authored_lanes===4&&st.authored_rows===28&&st.original_source_accessed===false,"authored_population");
 need(prior.run_id===47648810971&&prior.conclusion==="success"&&prior.observation.authored_structural_calibration_exact===false&&prior.observation.authored_group_rows.every(x=>x.expected===7&&x.unique_stage_load_matches===4),"prior_layout");
 need(w.status==="OBSERVED_AUTHORED_CBUFFER_LAYOUT"&&w.phase==="complete"&&w.authored_measurement_complete===true&&w.measurement_complete===true&&["actual_uniform_delivery_verified","game_runtime","original_source_accessed","physical_phone","source_binding_calibrated","white_mesh_repair_verified","XAPK"].every(k=>w[k]===false),"wm_scope");
 need(w.training_observations===0&&w.held_out_observations===0&&eq(w.training_tag_candidates,[])&&eq(w.held_out_tag_candidates,[]),"no_encoding_oracle");
 const labels=["raw_default","binding_control","shared_control","samplerless_control"],shapes={float:[[0,1,1,false,0]],mat4:[[0,4,4,true,0]],vec2:[[0,1,2,false,0]],vec3:[[0,1,3,false,0]],vec4:[[0,1,4,false,0]]};
 need(w.lanes.length===4&&eq(w.lanes.map(x=>x.label),labels),"lanes");
 for(let i=0;i<4;i++){
  const l=w.lanes[i],n=i===0||i===3?3:0;
  need(l.built===true&&l.shader_errors===0&&l.measurement_complete===true&&eq(l.table_counts,{fragment:0,vertex:3})&&l.table_rows.length===3,"lane_identity");
  const counts={authored_reflection_candidate_unique:n,binding_unique:2,expected:7,full_authored_offset_group_unique:0,full_metadata_offset_group_unique:1,groups:2,metadata_offset_candidate_unique:6,metadata_offset_exact:n,metadata_unique:7};
  need(l.table_rows.every(x=>eq(x,{authored_binding_observations:[],counts,numeric_shape_rows:shapes})),"lane_rows");
 }
 need(old.run===47647897879&&old.conclusion==="success"&&old.cleanup_pass===true&&sum(old.controls_passed)===328&&eq(old.authenticated_providers_before_after,[151,151]),"prior_roles");
 need(gr.run===47649657704&&gr.job===146082536650&&gr.head==="15394e35de34b234f5a733a75c2b2d7c85895206"&&gr.conclusion==="success"&&gr.cleanup_pass===true&&sum(gr.controls_passed)===336&&eq(gr.authenticated_providers_before_after,[151,151])&&eq(gr.observed,g),"gt_receipt");
 const {weight_tree_diagnostic:d,...rest}=g;
 need(eq(rest,old.observed)&&g.providers_read===151&&["actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified","XAPK"].every(k=>g[k]===false),"gt_scope_replay");
 need(eq(d.sites.map(x=>[x.group,x.focus,x.getter_role]),[[0,8,0],[1,3,1],[1,4,1],[1,5,1]]),"getter_roles");
 const zero={depth:0,leaf_roles:Array(12).fill(0),leaves:Array(6).fill(0),nodes:0,operations:[0,0,0,0],outcome:0,root_kinds:[0,0],root_typed:[0,0]};
 const weight={depth:2,leaf_roles:[0,1,0,0,0,0,0,0,0,1,0,0],leaves:[0,0,0,1,1,0],nodes:3,operations:[0,0,1,0],outcome:2,root_kinds:[6,5],root_typed:[1,1]};
 need(eq(d.sites[0].weight,zero)&&d.sites.slice(1).every(x=>eq(x.weight,weight)),"weight_partition");
 return {wm:{classification:"SOURCE_FREE_PACKING_NO_COMPLETE_OFFSET_ORACLE",authored_shader_lanes:4,authored_rows:28,repeated_table_observations:84,unique_name_rows_per_lane:7,metadata_offset_candidates_per_lane:6,fully_matching_authored_groups:0,encoding_observations:0},gt:{classification:"STATIC_AMBIENT_WEIGHT_MULTIPLICATION_AND_SAME_PROPERTY_GETTER",typed_weight_roots:3,same_property_getters:3,float_leaf_observations:6,weight_operations:3,scalar_weight_not_admitted:1,live_values_verified:false}};
}
function controls(a){audit(a);let n=1;const bad=f=>{const b=JSON.parse(JSON.stringify(a));f(b);let rejected=false;try{audit(b)}catch{rejected=true}need(rejected,"negative");n++};const wm=(b,f)=>{f(b[2]);b[0].observation=b[2]},gt=(b,f)=>{f(b[5]);b[4].observed=b[5]};
 bad(b=>b[0].run_id++);bad(b=>b[1].authored_rows=84);bad(b=>wm(b,o=>o.source_binding_calibrated=true));bad(b=>wm(b,o=>o.training_observations=1));bad(b=>wm(b,o=>o.lanes[1].table_rows[0].counts.metadata_offset_exact=7));bad(b=>wm(b,o=>o.lanes[0].table_rows[0].counts.full_authored_offset_group_unique=1));
 bad(b=>b[4].controls_passed.pop());bad(b=>gt(b,o=>o.runtime_reachability_verified=true));bad(b=>gt(b,o=>o.weight_tree_diagnostic.sites[1].getter_role=2));bad(b=>gt(b,o=>o.weight_tree_diagnostic.sites[2].weight.operations=[1,0,0,0]));bad(b=>gt(b,o=>o.weight_tree_diagnostic.sites[3].weight.root_typed=[1,0]));bad(b=>gt(b,o=>o.weight_tree_diagnostic.sites[0].weight.outcome=2));return n;}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==7)throw Error("usage: [--controls] wm-receipt.json wm-stage.json wm-official.json prior-layout.json gt-receipt.json gt-official.json gt-prior.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
