// Aggregate-only. Combined metadata names are not uniform delivery;
// reciprocal references are not a loaded scene or safe projection.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function metadata(w,p,actual,sky){
 need(w.run_id===47645114191&&w.job_id===146068141853&&w.head_sha==="0feeab45df60810f78479b1cceae0e504b48c033"&&w.conclusion==="success"&&w.cleanup.job_step==="success"&&eq(w.observation,actual),"metadata_receipt");
 need(sky.run_id===47641458739&&sky.run_attempt===2&&sky.conclusion==="success"&&Object.values(sky.observation.numeric_candidate_contrasts).length===3&&Object.values(sky.observation.numeric_candidate_contrasts).every(x=>eq(x,{finite_both_pixels:1536,finite_changed_pixels:0,new_finite_nonblack_pixels:0})),"prior_raster");
 const o=w.observation,c=o.authored_calibration;
 need(o.status==="OBSERVED_SKYBOX_COMBINED_NUMERIC_METADATA"&&o.measurement_complete===true&&["XAPK","actual_numeric_values_verified","actual_uniform_delivery_verified","cross_stage_combined_name_comparison_calibrated","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"].every(k=>o[k]===false),"scope");
 need(c.combined_calibrated===false&&c.vertex_tables===3&&c.fragment_tables===0&&c.rows.length===3&&c.rows.every(x=>eq(x,{table_side:"vertex",metadata_numeric_rows:7,metadata_nested_rows:0,counts:{fragment_expected:3,fragment_unique:3,shared_expected:1,shared_ambiguous:1,vertex_expected:2,vertex_unique:2}})),"shared_duplicate");
 need(o.source_vertex_tables===3&&o.source_fragment_tables===0,"table_count");
 const v={known_engine_symbol:{block_name_exact:4,offset_exact:4,shape_unproved:4,source_named_rows:4,unique_name_match:4},unresolved_owner:{ambiguous_rows:1,block_name_exact:0,offset_exact:7,shape_unproved:10,source_named_rows:11,unique_name_match:10}};
 const f={saved_material:{block_name_exact:0,offset_exact:2,shape_unproved:2,source_named_rows:2,unique_name_match:2},unresolved_owner:{ambiguous_rows:1,block_name_exact:0,offset_exact:19,shape_unproved:27,source_named_rows:28,unique_name_match:27}};
 for(const [k,g] of [["vertex",v],["fragment",f]]){const rows=o.combined_source_table_comparisons[k];need(rows.length===3&&rows.every(x=>eq(x,{groups:g,source_nested_rows_unproved:0,metadata_nested_rows_unproved:0})),"named_partition");need(Object.values(g).every(x=>x.source_named_rows===x.unique_name_match+(x.ambiguous_rows||0)&&x.shape_unproved===x.unique_name_match),"shape_not_admitted")}
 need(p.run_id===47625556911&&p.conclusion==="success"&&p.observation.metadata_comparison.fragment.length===0&&p.observation.metadata_comparison.vertex.length===3&&p.observation.metadata_comparison.vertex.every(x=>x.counts.metadata_numeric_rows===45&&x.counts.original_named_rows===15&&x.counts.name_present===14&&x.counts.offset_exact===11&&x.counts.block_name_exact===4&&x.counts.ambiguous===1),"prior_vertex_census");
 return {classification:"COMBINED_TABLE_NAMES_PRESENT_SHARED_CALIBRATION_UNPROVED",source_vertex_unique:14,source_fragment_unique:29,source_total_stage_rows:45,unique_stage_rows:43,exact_offset_stage_rows:32,ambiguous_stage_rows:2,shape_admitted:false,actual_uniform_delivery:false};
}
function residual(r,actual,prior,pin){
 need(r.run===47637911306&&r.job===146045279826&&r.conclusion==="success"&&r.cleanup_pass===true&&r.independent_aggregate_pass===true&&r.authored_residual_controls_passed===17&&r.authored_prior_gap_controls_passed===41&&eq(r.observed,actual)&&eq(r.totals,actual.totals),"residual_receipt");
 need(prior.run===47630846536&&prior.conclusion==="success"&&actual.exact_prior_nonchild_aggregate_replayed===true&&actual.full_transform_stream_repeated===false&&actual.scene_count===3,"prior_gap");
 need(["XAPK","device","dispatch_executed","external_resolution_verified","original_scene_loaded","production","projection_authorized","script_callback_safety_verified","semantic_binding_verified","whole_frontier_verified"].every(k=>actual[k]===false),"residual_scope");
 const s=actual.scene_aggregates;
 need(s.length===3&&eq(s.map(x=>x.residual.residual_pairs),[5,2,1])&&eq(s.map(x=>x.prior_transform_pairs),[212,4279,1939])&&eq(s.map(x=>x.prior_nonchild_reciprocal),[29,19,33])&&eq(s.map(x=>x.prior_nonchild_unavailable),[0,0,1]),"scene_counts");
 for(const x of s){const q=x.residual,n=q.residual_pairs;need(q.new_component_schema_admitted===n&&q.unavailable_endpoint_documents===0&&q.selected_endpoint_documents===2*n&&eq(q.outcomes,[0,0,0,0,0,0,0,n])&&eq(q.path_families,[0,n,0,0])&&eq(q.public_schema_partition,[0,0,0,n])&&eq(q.reason_partition,[0,n,0])&&q.callback_safety_verified===false,"residual_exact_partition");need(x.frontier_replay.prior.frontier===x.prior_transform_pairs+x.prior_nonchild_reciprocal+x.prior_nonchild_unavailable+n,"scene_frontier_balance");}
 const t=actual.totals;
 need(eq(t,{combined_frontier:6520,combined_reciprocal:6519,prior_nonchild_reciprocal:81,prior_nonchild_unavailable:1,prior_transform_pairs:6430,residual_outcomes:[0,0,0,0,0,0,0,8],residual_pairs:8,unresolved_frontier:1})&&sum(s.map(x=>x.frontier_replay.prior.frontier))===t.combined_frontier&&t.combined_reciprocal===6430+81+8&&t.combined_frontier===t.combined_reciprocal+1,"frontier_total");
 need(pin.run===47645134501&&pin.head==="d2904cb9f84f58140b3681f56df6a5e548be37b7"&&pin.expected==="075bd3f06f7f4a7f5aa583dbbd40da6b64ee6e1"&&pin.actual==="075bd3f06f7f4a7f5aa583dbbd40da6b64ee6ee1"&&pin.expected.length===39&&pin.actual.length===40&&pin.actual.replace(/ee1$/,"e1")===pin.expected&&pin.other_pins_matched===14,"pin_typo");
 return {classification:"6519_OF_6520_SCOPED_RECIPROCAL_REFERENCES_ONE_UNAVAILABLE",new_reciprocal_components:8,remaining:1,preflight_blocker:"39_CHARACTER_EXPECTED_GIT_BLOB_HASH",whole_frontier_verified:false};
}
function audit(a){return {metadata:metadata(...a.slice(0,4)),residual:residual(...a.slice(4,8))};}
function controls(a){audit(a);let n=1;const bad=fn=>{const b=JSON.parse(JSON.stringify(a));fn(b);let f=false;try{audit(b)}catch{f=true}need(f,"negative");n++};
 bad(b=>b[0].observation.authored_calibration.combined_calibrated=true);
 bad(b=>b[2].actual_uniform_delivery_verified=true);
 bad(b=>b[2].source_fragment_tables=3);
 bad(b=>b[3].observation.numeric_candidate_contrasts.combined.finite_changed_pixels=1);
 bad(b=>b[1].observation.metadata_comparison.vertex[0].counts.name_present=15);
 bad(b=>b[4].observed.scene_aggregates[0].residual.outcomes[7]--);
 bad(b=>b[5].whole_frontier_verified=true);
 bad(b=>b[4].totals.unresolved_frontier=0);
 bad(b=>b[6].conclusion="failure");
 bad(b=>b[7].expected=b[7].actual);
 bad(b=>b[7].other_pins_matched=13);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==8)throw Error("usage: [--controls] wm-metadata-receipt.json wm-prior.json wm-official.json wm-android-attempt2.json gt-residual-receipt.json gt-official.json gt-prior.json pin-audit.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
