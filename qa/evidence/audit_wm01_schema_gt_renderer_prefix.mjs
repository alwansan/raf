// Audit only safe aggregate receipts. A canonical prefix is not a full layout proof.
// A proven managed interpolation contract is not a live renderer or SH binding.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function wmAudit(r,p){
 need(r.run_id===47643180759&&r.job_id===146062006291&&r.run_attempt===1&&r.head_sha==="22fda836b661c8807d1715f1a4ee337bfae9b06a"&&r.conclusion==="success"&&r.authored_controls===5&&r.cleanup.job_step==="success"&&r.cleanup.private_payload_published===false&&r.artifact.zip_opened===false,"wm_receipt");
 need(p.run_id===47634315545&&p.conclusion==="success","wm_prior");
 const {schema_comparison:c,native_schema_catalog:n,both_candidate_bodies_exact:both,actual_numeric_values_verified:values,original_native_type_equivalence_verified:native,status,...rest}=r.observation;
 const {status:old,...prev}=p.observation;
 need(status==="OBSERVED_SKYBOX_SCRIPT_SCHEMA_CONTRACT"&&old==="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX"&&eq(rest,prev),"wm_prior_replay");
 need(both===false&&values===false&&native===false&&["full_script_layout_verified","game_runtime","white_mesh_repair_verified","original_texture_ownership_verified","original_payload_exported","physical_phone","XAPK"].every(k=>rest[k]===false),"wm_scope");
 need(eq(n,{builtin_classes_read:31,builtin_classes_unavailable:0,template_shapes:{AnimationCurve:3,Gradient:1,Keyframe:3}}),"catalog");
 need(c.length===2&&eq(c.map(x=>x.body_bytes),[6552,6604]),"body_population");
 for(const x of c){
  const b=x.baseline,t=x.version_matched_native_candidate,s=x.substitution_counts;
  need(eq(s,{ambiguous_template_occurrences:1,different_unique_template_occurrences:1,exact_shape_occurrences:6,native_occurrences:8})&&s.native_occurrences===s.ambiguous_template_occurrences+s.different_unique_template_occurrences+s.exact_shape_occurrences,"substitutions");
  need(eq(b,t)&&x.candidate_prefix_improved===false&&x.candidate_full_body_exact===false,"no_improvement");
  need(b.children===105&&b.body_bytes===x.body_bytes&&b.bytes_consumed+b.remaining_bytes===x.body_bytes&&b.verified_prefix_bytes<=b.bytes_consumed&&b.verified_prefix_bytes>=140&&b.verified_children>=13&&b.verified_texture_fields===5&&b.failed_child_ordinal===b.verified_children+1&&sum(Object.values(b.failed_child_node_categories))===b.failed_child_subtree_nodes,"prefix_arithmetic");
 }
 const a=c[0].baseline,b=c[1].baseline;
 need(a.state==="bounded_reader_stopped"&&a.failure_category==="array"&&a.failure_reason==="count_budget"&&a.verified_children===35&&a.verified_prefix_bytes===4744&&a.bytes_consumed===4852&&a.nonzero_alignment_bytes===1&&eq(a.failed_child_native_types,{AnimationCurve:1,Keyframe:1}),"first_reader_stop");
 need(b.state==="prefix_roundtrip_mismatch"&&b.verified_children===36&&b.verified_prefix_bytes===4972&&b.bytes_consumed===5080&&b.nonzero_alignment_bytes===2&&b.independent_writer_exact===false&&b.native_writer_exact===false&&b.independent_writer_extent===5080&&b.native_writer_extent===5080&&eq(b.failed_child_native_types,{}),"second_roundtrip_stop");
 return {classification:"CANONICAL_PREFIX_EXTENDED_NATIVE_SUBSTITUTION_NO_IMPROVEMENT",prefix_children:[35,36],prefix_bytes:[4744,4972],unproved_suffix_bytes:c.map(x=>x.body_bytes-x.baseline.verified_prefix_bytes),candidate_full_bodies:0,shared_writer:true,numeric_values_verified:false};
}
function gtAudit(p,o){
 need(p.run===47642385309&&p.job===146059469924&&p.conclusion==="success"&&sum(p.controls_passed)===307&&p.cleanup_pass===true&&p.prefix_binding_verified===false,"gt_prior");
 const {renderer_prefix_binding_diagnostic:b,...rest}=o;
 need(eq(rest,p.observed)&&o.providers_read===151,"gt_prior_replay");
 need(["XAPK","actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>o[k]===false),"gt_scope");
 need(eq(b,{groups:[{calls:0,instructions:1,outcomes:[0,1,0,0],return_symbols:[0,0,0,0,0,0,0],stores:0,synthetic_cases:0,synthetic_pass:0},{calls:1,instructions:4,outcomes:[0,0,1,0],return_symbols:[2,1,1,1,1,3,1],stores:1,synthetic_cases:13,synthetic_pass:13}]}),"gt_prefix");
 const s=o.renderer_contract_diagnostic.groups;
 need(s[0].matched_channels===1&&s[1].matched_channels===4&&b.groups.every((x,i)=>x.instructions===s[i].prefix[0]&&x.calls===s[i].prefix[1]&&x.stores===s[i].prefix[2])&&s[1].prefix[3]===1,"gt_prefix_reconciled");
 need(eq(b.groups[1].return_symbols,o.scalar_partition_diagnostic.groups[0].partition_return_symbols)&&o.scalar_partition_diagnostic.groups[0].synthetic_pass===2197&&o.return_equivalence_diagnostic.groups[1].synthetic_pass===64,"gt_scalar_and_vector_prior");
 return {classification:"BOUNDED_STATIC_INTERPOLATION_PREFIX_AND_SUFFIX_ADMITTED",scalar_identity_prefix:true,vector_clamp_slot2:true,prefix_samples:13,matched_vector_channels:4,live_renderer_inputs_verified:false,actual_sh_values_verified:false};
}
function controls(w,p,g,o){
 let n=0;wmAudit(w,p);gtAudit(g,o);n+=2;
 const bad=(fn,k)=>{const a=[w,p,g,o].map(x=>JSON.parse(JSON.stringify(x)));fn(...a);let f=false;try{k==="wm"?wmAudit(a[0],a[1]):gtAudit(a[2],a[3])}catch{f=true}need(f,"negative");n++};
 bad(a=>a.observation.both_candidate_bodies_exact=true,"wm");
 bad(a=>a.observation.actual_numeric_values_verified=true,"wm");
 bad(a=>a.observation.schema_comparison[0].baseline.verified_children++,"wm");
 bad(a=>a.observation.schema_comparison[1].candidate_prefix_improved=true,"wm");
 bad(a=>a.observation.schema_comparison[1].baseline.native_writer_exact=true,"wm");
 bad(a=>a.observation.native_schema_catalog.template_shapes.Keyframe=1,"wm");
 bad(a=>a.observation.schema_comparison[0].substitution_counts.ambiguous_template_occurrences=0,"wm");
 bad((a,p)=>p.observation.scan.selected_scene_caller_type_instances++,"wm");
 bad((a,p,g,o)=>o.renderer_prefix_binding_diagnostic.groups[1].synthetic_pass--,"gt");
 bad((a,p,g,o)=>o.renderer_prefix_binding_diagnostic.groups[1].return_symbols[6]=2,"gt");
 bad((a,p,g,o)=>o.renderer_prefix_binding_diagnostic.groups[0].calls=1,"gt");
 bad((a,p,g,o)=>o.renderer_prefix_binding_diagnostic.groups[1].stores=0,"gt");
 bad((a,p,g,o)=>o.actual_sh_values_verified=true,"gt");
 bad((a,p,g,o)=>o.renderer_contract_diagnostic.groups[1].matched_channels=3,"gt");
 bad((a,p,g,o)=>o.runtime_reachability_verified=true,"gt");
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==4)throw Error("usage: [--controls] wm-schema.json wm-prior.json gt-renderer-contract.json gt-prefix-official.json");
const [w,p,g,o]=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(w,p,g,o)}:{wm:wmAudit(w,p),gt:gtAudit(g,o)}));
