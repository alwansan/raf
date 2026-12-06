// Aggregate-only audit of static skybox call paths and bounded G6 scalar proof.
// No original assemblies executed; no private value or dynamic reachability proof.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function wmAudit(r,p){
 const rc=(x,id,j,h)=>need(x.run_id===id&&x.job_id===j&&x.head_sha===h&&x.run_attempt===1&&x.conclusion==="success"&&x.authored_controls===3&&x.cleanup.job_step==="success"&&x.cleanup.private_payload_published===false&&x.artifact.zip_opened===false,"wm_receipt");
 rc(r,47640520477,146053616039,"f75721121298990760fc1c0b7e3f4222db6d3eb9");
 rc(p,47638760455,146048046060,"15273ea70f0355d807fc219649b4cc472aed96b5");
 const {dependency_census:d,local_expansion_contrast:c,status,...rest}=r.observation;
 const {dependency_census:prior,status:oldStatus,...old}=p.observation;
 need(status==="OBSERVED_SKYBOX_NUMERIC_STATIC_CALL_PATHS"&&oldStatus==="OBSERVED_SKYBOX_NUMERIC_STATIC_DEPENDENCIES"&&eq(rest,old),"wm_population_replay");
 need(["XAPK","actual_numeric_values_verified","full_script_layout_verified","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_reachability_verified","physical_phone","white_mesh_repair_verified"].every(k=>rest[k]===false)&&rest.source_owners_rehashed===true&&rest.managed_files_rehashed===true&&rest.managed_files_authenticated===152&&rest.phase==="complete","wm_scope");
 need(Object.values(d).every(x=>Number.isSafeInteger(x)&&x>=0),"wm_counts");
 const stable=Object.keys(prior).filter(k=>! /^(setter|writer|return)_expr_/.test(k));
 need(stable.every(k=>d[k]===prior[k]),"wm_stable_dependencies");
 need(d.direct_fields_distinct===19&&d.direct_fields_unique_definitions===19&&d.direct_fields_with_observed_stores===19&&d.direct_fields_with_address_sites===0&&d.direct_fields_total_store_sites===71&&d.writer_store_sites===71&&d.writer_this_receiver_exact===71&&d.writer_constructor_store_sites===16&&d.distinct_writer_methods===3&&d.callee_declaration_exact===7&&d.callee_managed_body===7&&d.callee_single_return_site===7,"wm_dependency_counts");
 need(sum(["color","math","scene_engine_state","vector_matrix"].map(k=>d["method_result_api_"+k]))===d.method_result_setter_sites&&d.method_result_setter_sites===19&&d.method_result_virtual_dispatch_unproved===5,"wm_result_sites");
 need(d.owner_lifecycle_named_roots===2&&d.owner_intra_type_declared_call_sites===136&&d.owner_intra_type_admitted_call_sites===136&&d.owner_intra_type_declared_call_sites===d.owner_intra_type_admitted_call_sites+(d.owner_virtual_call_sites_unproved??0)&&d.owner_methods_with_declared_lifecycle_path===20,"wm_paths");
 need(d.numeric_setter_methods_distinct===3&&d.setter_methods_with_declared_lifecycle_path===3&&d.setter_methods_lifecycle_roots===1&&d.setter_methods_called_from_owner===2&&d.writer_methods_with_declared_lifecycle_path===2&&d.writer_methods_lifecycle_roots===1&&d.writer_methods_called_from_owner===1&&d.writer_and_setter_methods_overlap===1,"wm_path_subsets");
 const keys=["setter","writer","return"];
 for(const k of keys){
  const x=k+"_expr_";need(eq(c[k],{prior_roots:prior[x+"roots"],prior_complete:prior[x+"bounded_stack_graph_complete"]??0,new_complete:d[x+"bounded_stack_graph_complete"]??0,exact_out_declaration:d[x+"local_exact_out_declaration"]??0,unique_store:d[x+"local_unique_store"]??0})&&d[x+"roots"]===prior[x+"roots"]&&c[k].new_complete<=c[k].prior_roots,"wm_local_contrast");
 }
 need(eq(keys.map(k=>c[k].prior_roots),[46,71,7])&&eq(keys.map(k=>c[k].new_complete),[44,53,0])&&eq(keys.map(k=>c[k].prior_complete),[44,53,0]),"wm_no_new_complete");
 need(d.writer_expr_local_unique_store===40&&prior.writer_expr_local_unexpanded===49&&d.writer_expr_local_unexpanded===9&&d.writer_expr_unsupported===40&&d.writer_expr_instance_field-prior.writer_expr_instance_field===40,"wm_writer_nodes_not_sites");
 need(d.return_expr_local_exact_out_declaration===1&&d.return_expr_local_unexpanded===6&&prior.return_expr_local_unexpanded===7&&d.return_expr_out_declaration_internal_call===1&&d.return_expr_out_declaration_without_body===1&&d.return_expr_out_api_scene_engine_state===1,"wm_unresolved_native_out");
 return {classification:"STATIC_DECLARATION_PATHS_ONLY",setter_methods_on_declared_paths:3,writer_methods_on_declared_paths:2,writer_local_node_expansions:40,new_complete_graphs:0,exact_internal_out_declaration:1,numeric_values_verified:false};
}
function gtAudit(r,p){
 need(r.run===47640707635&&r.job===146054210539&&r.head==="0b5de8d333f6af1abf7678b1cf2bc54273980702"&&r.conclusion==="success"&&r.prior_run===p.run&&p.run===47639828542&&p.conclusion==="success"&&r.cleanup_pass===true&&r.exact_prior_aggregate_replayed===true&&eq(r.authenticated_providers_before_after,[151,151]),"gt_receipt");
 need(r.actual_observed===true&&r.clamp_partition_proven===true&&r.composed_caller_equivalence_verified===false&&r.all_gates_open===true&&["original_managed_execution","actual_sh_values_verified","runtime_reachability_verified","method_signature_resolution_verified","production","device","XAPK"].every(k=>r[k]===false),"gt_scope");
 const {scalar_partition_diagnostic:d,...rest}=r.observed;
 need(eq(rest,p.observed)&&rest.providers_read===151&&rest.actual_sh_values_verified===false&&rest.scene_association_verified===false&&rest.runtime_reachability_verified===false,"gt_prior_replay");
 need(sum(r.controls_passed)===296&&eq(r.controls_passed.slice(0,-1),p.controls_passed)&&r.controls_passed.at(-1)===10,"gt_controls");
 need(d.groups.length===2,"gt_groups");
 const [a,b]=d.groups;
 // Symbol codes from the pinned implementation: 1=x,2=+0,3=1,4=-0.
 const allowed=[[2],[1,4],[1,2],[1],[1,3],[3],[1]];
 need(a.partition_return_symbols.length===7&&a.partition_return_symbols.every((v,i)=>allowed[i].includes(v))&&eq(a.admission,[0,0,0,1]),"gt_clamp_partition");
 need(eq(a.caller_outcomes,[0,1,0,0])&&a.caller_nodes===8&&a.caller_instructions===8&&a.caller_argument_slots===3&&a.synthetic_cases===0&&a.synthetic_pass===0,"gt_caller_arity_rejected");
 need(eq(b,{admission:[1,0,0,0],caller_argument_slots:0,caller_instructions:0,caller_nodes:0,caller_outcomes:[1,0,0,0],partition_return_symbols:[0,0,0,0,0,0,0],synthetic_cases:0,synthetic_pass:0}),"gt_other_group");
 return {classification:"RESTRICTED_CLAMP_PARTITION_ONLY",symbolic_classes:7,caller_distinct_slots:3,caller_comparison_cases:0,caller_equivalence_verified:false,actual_sh_values_verified:false};
}
function controls(w,p,g,q){
 let n=0;wmAudit(w,p);gtAudit(g,q);n+=2;
 const bad=(fn,which)=>{const a=[w,p,g,q].map(x=>JSON.parse(JSON.stringify(x)));fn(...a);let f=false;try{which==="wm"?wmAudit(a[0],a[1]):gtAudit(a[2],a[3])}catch{f=true}need(f,"negative");n++};
 bad(a=>a.observation.actual_numeric_values_verified=true,"wm");
 bad(a=>a.observation.dependency_census.owner_intra_type_admitted_call_sites--,"wm");
 bad(a=>a.observation.dependency_census.setter_methods_with_declared_lifecycle_path=4,"wm");
 bad(a=>a.observation.dependency_census.writer_expr_local_unique_store=41,"wm");
 bad(a=>a.observation.dependency_census.return_expr_out_declaration_internal_call=0,"wm");
 bad(a=>a.observation.local_expansion_contrast.writer.new_complete=54,"wm");
 bad(a=>a.observation.dependency_census.direct_fields_with_observed_stores=18,"wm");
 bad(a=>a.observation.original_runtime_reachability_verified=true,"wm");
 bad((a,b)=>b.observation.managed_methods_scanned--,"wm");
 bad((a,b,g)=>g.observed.scalar_partition_diagnostic.groups[0].partition_return_symbols[6]=2,"gt");
 bad((a,b,g)=>g.observed.scalar_partition_diagnostic.groups[0].partition_return_symbols[1]=2,"gt");
 bad((a,b,g)=>g.observed.scalar_partition_diagnostic.groups[0].caller_argument_slots=2,"gt");
 bad((a,b,g)=>g.observed.scalar_partition_diagnostic.groups[0].synthetic_cases=2197,"gt");
 bad((a,b,g)=>g.composed_caller_equivalence_verified=true,"gt");
 bad((a,b,g)=>g.actual_sh_values_verified=true,"gt");
 bad((a,b,g,q)=>q.observed.providers_read--,"gt");
 bad((a,b,g)=>g.controls_passed.pop(),"gt");return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==4)throw Error("usage: [--controls] wm.json wm-prior.json gt.json gt-prior.json");
const [w,p,g,q]=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(w,p,g,q)}:{wm:wmAudit(w,p),gt:gtAudit(g,q)}));
