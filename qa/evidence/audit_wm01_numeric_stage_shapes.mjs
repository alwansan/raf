// Aggregate-only: names, calibrated shapes and anchors are not GPU delivery.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(r,p,o,st,ly,oldSt,oldLy,oldO){
 need(r.run_id===47645831463&&r.run_attempt===1&&r.job_id===146070424811&&r.head_sha==="5caa32521a72ecb249d46921d8485f2aab227fac"&&r.conclusion==="success"&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false&&eq(r.observation,o),"receipt_identity");
 need(p.run_id===47645114191&&p.conclusion==="success"&&p.cleanup.job_step==="success"&&eq(p.observation,oldO)&&eq(st,oldSt)&&eq(ly,oldLy)&&st.status==="PREPARED_SKYBOX_BINDING_AUDIT"&&ly.status==="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT"&&ly.all_named_image_graphs_exact===true,"prior_official_stage_layout_replay");
 need(o.status==="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA"&&o.phase==="complete"&&o.measurement_complete===true&&o.source_stage_assignment_is_diagnostic===true&&["XAPK","actual_numeric_values_verified","actual_uniform_delivery_verified","game_runtime","matrix_stride_orientation_verified","original_payload_exported","physical_phone","white_mesh_repair_verified"].every(k=>o[k]===false),"scope");
 const c=o.stage_calibration;
 need(c.calibrated_shapes===5&&c.vertex_tables===3&&c.fragment_tables===0&&c.multiplicity_calibrated===true&&c.stage_anchor_calibrated===true&&c.rows.length===3,"authored_calibration");
 const counts={fragment_anchor_match:3,fragment_expected:3,fragment_observed:3,fragment_shape_consistent:3,shared_anchor_match:1,shared_distinct_block_names:2,shared_distinct_complete_rows:2,shared_distinct_offsets:2,shared_expected:2,shared_observed:2,shared_shape_consistent:1,vertex_anchor_match:2,vertex_expected:2,vertex_observed:2,vertex_shape_consistent:2};
 need(c.rows.every(x=>eq(x,{block_anchor_classes:{fragment:1,vertex:1},counts,metadata_nested_rows:0,metadata_numeric_rows:7,multiplicity_and_shapes_exact:true,stage_anchors_exact:true})),"authored_rows");
 const old=p.observation.authored_calibration;
 need(old.combined_calibrated===false&&old.rows.length===3&&old.rows.every(x=>x.metadata_numeric_rows===7&&eq(x.counts,{fragment_expected:3,fragment_unique:3,shared_ambiguous:1,shared_expected:1,vertex_expected:2,vertex_unique:2})),"prior_ambiguity");
 need(eq(o.original_unique_name_stage_counts,{fragment:29,shared:1,vertex:14}),"distinct_names");
 const totals={};
 for(const side of ["vertex","fragment"]){
  const rows=o.stage_comparisons[side],prev=p.observation.combined_source_table_comparisons[side];
  need(rows.length===3&&prev.length===3&&rows.every(x=>eq(x,rows[0])),"variant_replay");
  for(let i=0;i<3;i++){
   const row=rows[i],old=prev[i];
   need(eq(row.metadata_block_anchor_classes,{fragment:1,unanchored:2,vertex:4})&&row.metadata_nested_rows_unproved===0&&row.source_nested_rows_unproved===0&&eq(Object.keys(row.groups).sort(),Object.keys(old.groups).sort()),"source_anchor_scope");
   for(const [k,g] of Object.entries(row.groups)){
    const h=old.groups[k],d=g.duplicate_name_rows||0,u=g.shape_unproved||0;
    need(g.source_named_rows===h.source_named_rows&&g.unique_name_match===h.unique_name_match&&g.offset_exact===h.offset_exact&&g.block_name_exact===h.block_name_exact&&d===(h.ambiguous_rows||0),"prior_group_replay");
    need(g.source_named_rows===g.unique_name_match+d&&g.unique_stage_anchor_match===g.unique_name_match&&g.calibrated_shape_compared===g.unique_name_match-u&&g.calibrated_shape_exact===g.calibrated_shape_compared&&g.calibrated_shape_mismatch===0,"shape_partition");
    need((g.duplicate_stage_unresolved||0)===d&&(g.duplicate_all_shapes_exact||0)===d&&(g.duplicate_stage_resolved||0)===0,"duplicate_refusal");
   }
  }
  const gs=Object.values(rows[0].groups),count=k=>sum(gs.map(g=>g[k]||0));
  totals[side]={rows:count("source_named_rows"),unique:count("unique_name_match"),anchor:count("unique_stage_anchor_match"),shape_exact:count("calibrated_shape_exact"),shape_unproved:count("shape_unproved"),duplicate_unresolved:count("duplicate_stage_unresolved"),offset:count("offset_exact"),block:count("block_name_exact")};
 }
 need(eq(totals,{vertex:{rows:15,unique:14,anchor:14,shape_exact:14,shape_unproved:0,duplicate_unresolved:1,offset:11,block:4},fragment:{rows:30,unique:29,anchor:29,shape_exact:28,shape_unproved:1,duplicate_unresolved:1,offset:21,block:0}}),"totals");
 return {classification:"NUMERIC_SHAPES_CALIBRATED_SHARED_STAGE_UNRESOLVED",unique_source_names:44,source_stage_rows:45,unique_metadata_matches:43,unique_matches_with_stage_anchor:43,unique_shapes_exact:42,unique_shape_unproved:1,shared_source_names_unresolved:1,shared_stage_rows_unresolved:2,exact_offsets:32,exact_block_names:4,unanchored_metadata_block_name_groups:2,actual_uniform_delivery:false};
}
function controls(a){audit(...a);let n=1;const bad=fn=>{const b=JSON.parse(JSON.stringify(a));fn(b);let f=false;try{audit(...b)}catch{f=true}need(f,"negative");n++};
 const both=(b,f)=>{f(b[2]);b[0].observation=b[2]};
 bad(b=>b[0].run_id++);
 bad(b=>b[3].saved_color_rows++);
 bad(b=>b[4].all_named_image_graphs_exact=false);
 bad(b=>both(b,o=>o.actual_uniform_delivery_verified=true));
 bad(b=>both(b,o=>o.matrix_stride_orientation_verified=true));
 bad(b=>both(b,o=>o.stage_calibration.calibrated_shapes=4));
 bad(b=>both(b,o=>o.stage_calibration.rows[1].counts.shared_observed=1));
 bad(b=>both(b,o=>o.stage_comparisons.vertex[0].metadata_block_anchor_classes.unanchored=0));
 bad(b=>both(b,o=>o.stage_comparisons.fragment.forEach(x=>x.groups.unresolved_owner.duplicate_stage_resolved=1)));
 bad(b=>both(b,o=>o.stage_comparisons.fragment.forEach(x=>x.groups.unresolved_owner.calibrated_shape_exact++)));
 bad(b=>both(b,o=>o.stage_comparisons.fragment.forEach(x=>x.groups.unresolved_owner.shape_unproved=0)));
 bad(b=>b[1].observation.combined_source_table_comparisons.vertex[0].groups.unresolved_owner.offset_exact++);
 bad(b=>both(b,o=>o.original_unique_name_stage_counts.shared=0));
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==8)throw Error("usage: [--controls] current-receipt.json prior-receipt.json official-stage-metadata.json official-staging.json official-layout.json prior-official-staging.json prior-official-layout.json prior-official-result.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(a)}:audit(...a)));
