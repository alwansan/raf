// Independent aggregate checks: physical matrix coverage is not arithmetic equivalence.
import fs from "node:fs";
const need=(v,k)=>{if(!v)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0),none=(x,ks)=>ks.every(k=>x[k]===false);
function audit(a){
 const [wr,w,wp,gr,g,gp,fr,f,stages]=a;
 need(wr.run_id===47652383473&&wr.job_id===146091150735&&wr.head_sha==="868294943e9f84e0797b6069f89c647382123f79"&&wr.conclusion==="success"&&eq(wr.observation,w),"wm_receipt");
 need(wp.run_id===47651375846&&wp.conclusion==="success"&&wp.observation.same_run_candidate_calibration_exact===true&&wp.observation.authored_new_stage_coordinates===0,"wm_prior");
 need(w.status==="OBSERVED_SKYBOX_MATRIX_ACCESS"&&w.phase==="complete"&&w.measurement_complete===true&&w.prior_stage_tag_results_reproduced===true&&none(w,["XAPK","actual_uniform_delivery_verified","exact_source_buffer_layout_verified","game_runtime","matrix_orientation_verified","original_numeric_values_verified","original_payload_exported","physical_phone","white_mesh_repair_verified"]),"wm_scope");
 need(w.authored_matrix_controls.length===3&&w.authored_matrix_controls.every(x=>eq(x,{all16_static_lanes:true,coverage:{load_sites:4,static_lane_count:16,vector:4}})),"matrix_controls");
 const src={array_lengths:[],array_rank:0,array_stride:null,matrix_stride:16,row_major:true,type:"mat4"},dst={array_lengths:[4],array_rank:1,array_stride:16,matrix_stride:null,row_major:false,type:"vec4"};
 const u={array_lengths:[],array_rank:0,array_stride:null,matrix_stride:null,row_major:false,type:"uint"};
 const unsupported={actual_candidate_shapes:[u],admitted:false,counts:{metadata_occurrences:1,offset_member_candidates:1,same_reflected_shape:1,stage_descriptor_candidates:1,static_direct_load_candidate:1},metadata_shapes:[[1,1,1,false,0]],source_shape:u};
 need(w.source_tables.fragment.length===3&&w.source_tables.fragment.every(x=>eq(x,{counts:{},matrix_census:[],unsupported_rows:[unsupported]})),"uint_not_admitted");
 need(w.source_tables.vertex.length===3&&w.source_tables.vertex.every(x=>eq(x,w.source_tables.vertex[0])),"repeated_matrix_tables");
 for(const t of w.source_tables.vertex){
  need(eq(t.counts,{both_all16_static_lanes:2,both_static_coverage_resolved:9,matrix_members:9,static_physical_lane_coverage_equal:2})&&t.matrix_census.length===9&&t.unsupported_rows.length===0,"matrix_population");
  let full=0,partial=0;
  for(const r of t.matrix_census){
   need(eq(r.original_shape,src)&&eq(r.actual_shape,dst),"matrix_representation");
   if(r.physical_lane_coverage_equal===true){need(eq(r.original_coverage,{load_sites:16,scalar:16,static_lane_count:16})&&eq(r.actual_coverage,{load_sites:4,static_lane_count:16,vector:4}),"full_coverage");full++;}
   else {need(r.physical_lane_coverage_equal===false&&eq(r.original_coverage,{load_sites:9,scalar:9,static_lane_count:9})&&eq(r.actual_coverage,{load_sites:3,static_lane_count:12,vector:3}),"partial_coverage");partial++;}
  }
  need(full===2&&partial===7,"matrix_partition");
 }
 need(stages.length===2&&eq(stages[0],stages[1]),"stage_replay");
 need(gp.run===47651539237&&gp.conclusion==="success"&&sum(gp.controls_passed)===349&&gp.cleanup_pass===true,"gt_prior");
 need(gr.run===47652413704&&gr.job===146091235036&&gr.head==="7ff40a42da0cf5b75e852a507893695672d110ee"&&gr.conclusion==="success"&&sum(gr.controls_passed)===354&&gr.cleanup_pass===true&&eq(gr.authenticated_providers_before_after,[151,151])&&eq(gr.observed,g),"gt_receipt");
 const {target_assignments_diagnostic:d,...rest}=g;
 need(eq(rest,gp.observed)&&g.providers_read===151&&none(g,["XAPK","actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"]),"gt_scope");
 need(d.scope==="declaring_type_only"&&d.roots.length===2&&d.targets.length===3,"assignment_population");
 const one=(n,i)=>Array.from({length:n},(_,j)=>Number(j===i));
 const assignment=(n,reads,kind,life,role)=>({addresses:0,bodies:n,kinds:one(10,kind),lifecycle:one(6,life),methods:n,other:0,reads,receiver:one(4,2),references:reads+1,rejected:0,roles:one(12,role),stores:1,types:one(4,2),unbounded_bodies:0});
 const roots=[{assignments:assignment(12,7,6,5,4),field_type_base:4,owner_base:1,serialization:4,type_class:3},{assignments:assignment(12,7,7,0,5),field_type_base:4,owner_base:1,serialization:4,type_class:3}];
 const target={assignments:assignment(2,0,4,0,0),field_type_base:0,owner_base:4,serialization:2,type_class:2};
 need(eq(d.roots,roots)&&d.targets.every(x=>eq(x,target)),"assignment_census");
 need(fr.run===47648827119&&fr.job===146079937881&&fr.head==="95494e1b66b36b4eea1d940945b55bc6326aa85d"&&fr.conclusion==="success"&&fr.cleanup_pass===true&&eq(fr.observed,f)&&f.whole_frontier_verified===true&&f.reciprocal===6520&&f.unresolved===0&&f.complete_scene_closure_verified===false,"frontier_receipt_backfill");
 return {wm:{classification:"STATIC_MATRIX_COVERAGE_2_EQUAL_7_DIFFERENT_UINT_CANDIDATE_UNADMITTED",matrix_count:9,equal_static_coverage:2,different_static_coverage:7,uint_candidates:1,uint_admitted:0,matrix_orientation_verified:false},gt:{classification:"DECLARING_TYPE_ASSIGNMENT_SITES_ONLY",root_fields:2,root_stores:2,target_fields:3,target_constructor_stores:3,all_typed_this_stores:5,live_values_verified:false},frontier_receipt_backfill_verified:true};
}
function controls(a){audit(a);let n=1;const bad=f=>{const b=JSON.parse(JSON.stringify(a));f(b);let rejected=false;try{audit(b)}catch{rejected=true}need(rejected,"negative");n++};const wm=(b,f)=>{f(b[1]);b[0].observation=b[1]},gt=(b,f)=>{f(b[4]);b[3].observed=b[4]};
 bad(b=>wm(b,o=>o.matrix_orientation_verified=true));bad(b=>wm(b,o=>o.source_tables.fragment[0].unsupported_rows[0].admitted=true));bad(b=>wm(b,o=>o.source_tables.fragment[1].unsupported_rows[0].metadata_shapes=[[0,1,1,false,0]]));bad(b=>wm(b,o=>o.source_tables.vertex[0].counts.static_physical_lane_coverage_equal=9));bad(b=>wm(b,o=>o.source_tables.vertex[0].matrix_census[0].actual_coverage.static_lane_count=9));bad(b=>wm(b,o=>o.actual_uniform_delivery_verified=true));bad(b=>gt(b,o=>o.target_assignments_diagnostic.scope="whole_assembly"));bad(b=>gt(b,o=>o.target_assignments_diagnostic.roots[0].assignments.stores=2));bad(b=>gt(b,o=>o.target_assignments_diagnostic.roots[1].assignments.lifecycle=[0,1,0,0,0,0]));bad(b=>gt(b,o=>o.target_assignments_diagnostic.targets[2].assignments.types=[0,0,0,1]));bad(b=>gt(b,o=>o.actual_sh_values_verified=true));bad(b=>b[6].observed.reciprocal--);bad(b=>b[8][1][0].saved_float_rows++);return n;}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==9)throw Error("usage: [--controls] wm-receipt.json wm-official.json prior-wm.json gt-receipt.json gt-official.json prior-gt.json frontier-receipt.json frontier-official.json stage-layout-pairs.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
