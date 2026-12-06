// Static aggregate audit, not private SPIR-V or semantic dataflow equivalence.
// Authenticate exact run/head/log/artifact separately. Names can be compiler-generated;
// authored sentinel stores calibrate the control, not source dataflow.
import fs from "node:fs";
function audit(stage,obs){
 const need=(x,l)=>{if(!x)throw Error(l)},count=x=>Number.isSafeInteger(x)&&x>=0&&x<=7,bool=x=>typeof x==="boolean";
 need(stage.status==="PREPARED_SKYBOX_BINDING_AUDIT"&&stage.phase==="complete"&&stage.authored_varying_lanes===7&&stage.offline_pair_receipt_exact===true&&stage.section_join_exact===true,"stage");
 need(obs.status==="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT"&&obs.phase==="complete"&&obs.measurement_complete===true&&obs.all_named_image_graphs_exact===true&&obs.graph_rows.length===3&&obs.graph_rows.every(x=>x.graph_exact===true),"prior_graph");
 for(const x of [stage,obs])need(["game_runtime","original_payload_exported","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>x[k]===false),"scope");
 need(obs.runtime_binding_verified===false&&obs.original_skybox_render_verified===false,"runtime_scope");
 const q=obs.varying_semantics;
 need(q&&count(q.control_vertex_count)&&count(q.control_fragment_count)&&bool(q.sentinel_identity_complete)&&bool(q.both_stage_identity_complete)&&bool(q.same_cross_stage_identity_map)&&bool(q.all_interpolation_decorations_exact)&&q.runtime_varying_equivalence_verified===false,"schema");
 if(q.sentinel_identity_complete)need(q.control_failure_type===null&&q.control_vertex_count===7&&q.control_fragment_count===7&&count(q.sentinel_locations_changed),"sentinel");
 else need(typeof q.control_failure_type==="string","failed_control");
 need(q.stage_rows&&Object.keys(q.stage_rows).sort().join(",")==="0,4","stages");
 const rows=["0","4"].map(k=>q.stage_rows[k]);
 for(let i=0;i<2;i++){
   const r=rows[i],s=obs.interface[i===0?"vertex_outputs":"fragment_inputs"];
   need(["actual_location_count","actual_named_count","actual_explicit_semantic_count","ambiguous_identity_rows","independent_identity_matches","matched_interpolation_decorations_exact"].every(k=>count(r[k]))&&bool(r.unique_complete_identity),"row");
   need(r.actual_location_count===s.actual_count&&r.actual_named_count<=r.actual_location_count&&r.actual_explicit_semantic_count<=r.actual_location_count&&r.independent_identity_matches+r.ambiguous_identity_rows<=r.actual_location_count&&r.independent_identity_matches<=r.actual_named_count+r.actual_explicit_semantic_count&&r.matched_interpolation_decorations_exact<=r.independent_identity_matches,"partition");
   need(!r.unique_complete_identity||(r.independent_identity_matches===7&&s.original_count===7&&r.actual_location_count===7&&r.ambiguous_identity_rows===0),"unique");
 }
 need(q.both_stage_identity_complete===rows.every(r=>r.unique_complete_identity)&&(!q.same_cross_stage_identity_map||q.both_stage_identity_complete)&&q.all_interpolation_decorations_exact===(q.same_cross_stage_identity_map&&rows.every(r=>r.matched_interpolation_decorations_exact===7)),"aggregate");
 return {classification:"STATIC_IDENTIFIER_CORRESPONDENCE_ONLY",sentinel_control_complete:q.sentinel_identity_complete,control_locations_changed:q.sentinel_locations_changed??null,vertex_identifier_matches:rows[0].independent_identity_matches,fragment_identifier_matches:rows[1].independent_identity_matches,explicit_semantic_rows:rows.reduce((s,r)=>s+r.actual_explicit_semantic_count,0),cross_stage_map_reported_exact:q.same_cross_stage_identity_map,interpolation_reported_exact:q.all_interpolation_decorations_exact,dataflow_equivalence_verified:false,runtime_verified:false};
}
function controls(stage,obs){
 let n=0;const good=audit(stage,obs);
 if(good.vertex_identifier_matches!==7||good.fragment_identifier_matches!==7||good.explicit_semantic_rows!==0||!good.interpolation_reported_exact||good.runtime_verified)throw Error("actual");
 n++;
 const bad=(fn)=>{let p=JSON.parse(JSON.stringify(stage)),o=JSON.parse(JSON.stringify(obs));fn(p,o);let fail=false;try{audit(p,o)}catch{fail=true}if(!fail)throw Error("negative");n++};
 bad((p,o)=>p.authored_varying_lanes=6);
 bad((p,o)=>o.varying_semantics.control_vertex_count=6);
 bad((p,o)=>o.varying_semantics.control_failure_type="ValueError");
 bad((p,o)=>o.varying_semantics.sentinel_locations_changed=8);
 bad((p,o)=>o.varying_semantics.stage_rows["0"].actual_location_count=6);
 bad((p,o)=>o.varying_semantics.stage_rows["4"].actual_named_count=6);
 bad((p,o)=>o.varying_semantics.stage_rows["4"].ambiguous_identity_rows=1);
 bad((p,o)=>o.varying_semantics.stage_rows["0"].matched_interpolation_decorations_exact=6);
 bad((p,o)=>o.varying_semantics.stage_rows["0"].unique_complete_identity=false);
 bad((p,o)=>o.varying_semantics.same_cross_stage_identity_map=false);
 bad((p,o)=>o.varying_semantics.runtime_varying_equivalence_verified=true);
 bad((p,o)=>o.original_skybox_render_verified=true);
 bad((p,o)=>o.graph_rows[0].graph_exact=false);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;if(files.length!==2)throw Error("usage: [--controls] stage.json observed.json");const [p,o]=files.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(test?{controls:controls(p,o)}:audit(p,o)));
