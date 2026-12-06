// Historical partial binary diagnostic. Prefix reads do not admit texture pointers.
import fs from "node:fs";
function audit(r,p){
 const need=(x,l)=>{if(!x)throw Error(l)},sum=a=>a.reduce((x,y)=>x+y,0),nat=x=>Number.isSafeInteger(x)&&x>=0;
 const can=x=>Array.isArray(x)?`[${x.map(can).join(",")}]`:x&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>can(a)===can(b);
 need(r.run_id===47633380178&&r.job_id===146030844000&&r.head_sha==="c9257809a695a26b189d0084993feeb690b2f75f"&&r.conclusion==="success"&&r.authored_controls===5&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false,"receipt");
 const o=r.observation,d=o.script_layout,old=p.observation;
 need(p.run_id===47632459372&&p.conclusion==="success"&&o.status==="OBSERVED_SKYBOX_SCRIPT_BINARY_WALK"&&o.phase==="complete"&&o.script_layout_phase==="complete","source");
 need(["exact_original_pair_reproduced","source_owners_rehashed","managed_files_rehashed"].every(k=>o[k]===true),"auth");
 need(["actual_global_setter_verified","actual_setter_execution_verified","actual_texture_contents_verified","black_sky_root_cause_verified","game_runtime","original_payload_exported","original_texture_argument_verified","original_texture_payload_verified","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false),"scope");
 need(eq(o.scan,old.scan)&&eq(o.operand_classes,old.operand_classes)&&eq(o.candidate_groups,old.candidate_groups),"prior_population");
 need(d.instances.length===2&&d.generated_schema_versions===1&&d.original_asset_modified===false&&d.both_strict_full_body_roundtrip_exact===false,"layout");
 const order=[...d.instances].sort((a,b)=>a.bytes-b.bytes),prior=[...old.script_layout.instances].sort((a,b)=>a.bytes-b.bytes);
 for(let i=0;i<2;i++){
   const x=order[i],y=prior[i],w=x.independent_walk;
   need(x.bytes===y.bytes&&x.embedded_node_present===false&&x.base_fields===4&&x.missing_target_fields===5&&x.generated_children===105&&eq(x.generator_load,y.generator_load),"schema_replay");
   need(eq(x.prior_strict,{category:"extent_mismatch",consumed_bytes:32,expected_bytes:x.bytes})&&eq(x.native_graft_read,{category:"other",error:"ValueError"})&&x.admission==="layout_unproved","strict_failure");
   need(w.body_bytes===x.bytes&&w.schema_children===105&&w.state==="bounded_walk_stopped"&&w.failure_category==="array"&&w.failure_reason==="count_budget","stop");
   need(w.completed_target_fields===5&&w.completed_children===[35,103][i]&&w.completed_prefix_bytes===[4744,5556][i]&&w.bytes_consumed===[4852,5560][i]&&w.failed_child_category===["struct","array"][i],"prefix");
   need(w.completed_prefix_bytes<=w.bytes_consumed&&w.bytes_consumed+w.remaining_bytes===x.bytes&&w.remaining_bytes>0&&w.completed_children<105,"extent");
   need(Object.values(w.node_categories).every(nat)&&sum(Object.values(w.node_categories))===w.nodes_visited&&w.nodes_visited<=100000&&w.max_count_observed===366&&w.array_and_string_counts===[6,7][i],"node_count");
   need(w.alignment_bytes===[14,32][i]&&w.nonzero_alignment_bytes===[1,2][i]&&w.nonzero_alignment_bytes<=w.alignment_bytes,"padding");
   need(!Object.hasOwn(x,"exact_raw_roundtrip")&&!Object.hasOwn(x,"header_exact")&&!Object.hasOwn(x,"target_fields_exact"),"unobserved_gate");
 }
 return {classification:"PARTIAL_BINARY_PREFIX_DIAGNOSTIC_ONLY",instances:2,body_bytes:order.map(x=>x.bytes),completed_children:order.map(x=>x.independent_walk.completed_children),completed_target_fields:order.map(x=>x.independent_walk.completed_target_fields),remaining_bytes:order.map(x=>x.independent_walk.remaining_bytes),strict_admitted:0,roundtrip_verified:false,field_order_verified:false,actual_array_count_verified:false,actual_texture_identity_verified:false,game_repair_verified:false};
}
function controls(r,p){let n=0;if(audit(r,p).strict_admitted!==0)throw Error("positive");n++;const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};bad(x=>x.observation.script_layout.instances[0].independent_walk.remaining_bytes--);bad(x=>x.observation.script_layout.instances[1].independent_walk.completed_children=105);bad(x=>x.observation.script_layout.instances[0].independent_walk.completed_target_fields=4);bad(x=>x.observation.script_layout.instances[0].independent_walk.failure_reason="negative_count");bad(x=>x.observation.script_layout.instances[0].independent_walk.node_categories.scalar++);bad(x=>x.observation.script_layout.instances[1].independent_walk.nonzero_alignment_bytes=33);bad(x=>x.observation.script_layout.instances[0].exact_raw_roundtrip=true);bad(x=>x.observation.script_layout.instances[0].admission="strict_full_body_header_roundtrip_exact");bad(x=>x.observation.original_texture_argument_verified=true);bad(x=>x.observation.candidate_groups.texture2D.counts.inputs_with_unique_matching_dimension_candidate=1);bad((x,y)=>y.observation.scan.caller_type_instances++);bad(x=>x.cleanup.job_step="failure");return n;}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
