// Independent receipt checks and minimal authored terminal-presence model. The model is not the Python scanner or SPIR-V execution.
function eq(a,b){const n=x=>Array.isArray(x)?x.map(n):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,n(x[k])])):x;return JSON.stringify(n(a))===JSON.stringify(n(b))}
function need(x,m){if(!x)throw Error(m)}
export function auditCount(q,prior){
  for(const k of ["XAPK","actual_curve_value_verified","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","physical_phone","white_mesh_repair_verified"])need(q[k]===false,k);
  need(q.status==="OBSERVED_COLOR_COUNT_CONSUMER_DETAIL"&&q.phase==="complete"&&q.measurement_complete===true&&q.original_collection_consumer_receipt_reproduced===true,"scope");
  let p=q.count_consumer_provenance,c=p.count_consumer;
  need(prior.status==="OBSERVED_COLOR_COLLECTION_CONSUMERS"&&prior.consumer_provenance.exact_field_loads.consumer_counts.list_index_read===12&&eq(prior.consumer_provenance.count_result_consumers.consumer_counts,{call_argument:1}),"prior");
  need(eq(c,{call_mode:"direct",count_argument_slot_exact:true,count_argument_type_is_int32:true,declared_parameter_count:2,dispatch_exact:true,exact_call_expression_at_store:false,exact_declaration:true,first_result_consumer:"local_store",has_managed_body:true,internal_call:false,public_api:"UnityEngine.Random::Range(int,int)",result_stored_to_exact_primary_index_field:false,return_type_category:"int32"}),"callee");
  need(p.actual_count_value_verified===false&&p.actual_index_value_verified===false&&p.exact_forward_index_sites===12&&eq(p.index_expression_counts,{argument:5,call_result:1,exact_primary_index_field:1,other_field:1,unproved:4})&&eq(p.named_lifecycle_index_expression_counts,{exact_primary_index_field:1}),"index");
  return {api:c.public_api,result:"local_store",count_argument_position_published:false,other_argument_published:false,forward_load_occurrences:12,lifecycle_primary_index_field:1,unproved_index_expressions:4,actual_index:false};
}
export function auditSH(logs,job,sha,prior){
  need(job.id===146973297790&&job.conclusion==="success"&&job.steps.length===5&&job.steps.every(s=>s.conclusion==="success"),"job");
  const one=x=>need(logs.filter(s=>s===x).length===1,x);
  one(sha);one("GT_SH_PAIRED_MEMBER_LOAD_FIXTURE_PASS=15");one("GT_SH_PAIRED_MEMBER_USE_FIXTURE_PASS=16");one("GT_SH_PAIRED_MEMBER_USE_PRIVATE_SOURCE_ABSENT=true");
  const old=logs.findIndex(x=>x==="GT_SH_PAIRED_MEMBER_LOAD_FIXTURE_PASS=15"),nw=logs.findIndex(x=>x==="GT_SH_PAIRED_MEMBER_USE_FIXTURE_PASS=16"),end=logs.findIndex(x=>x==="GT_SH_PAIRED_MEMBER_USE_PRIVATE_SOURCE_ABSENT=true");
  const tests=l=>l.filter(x=>/^test_.* \.\.\. ok$/.test(x));need(old>=0&&nw>old&&end>nw&&tests(logs.slice(0,old)).length===15&&tests(logs.slice(old+1,nw)).length===16,"test order/count");
  need(logs.slice(0,old).some(s=>/^Ran 15 tests in /.test(s))&&logs.slice(old+1,nw).some(s=>/^Ran 16 tests in /.test(s))&&logs.slice(0,old).includes("OK")&&logs.slice(old+1,nw).includes("OK"),"unittest");
  need(prior.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOAD_DIAGNOSTIC"&&prior.paired_member_load_stage_pairs===8&&eq(prior.paired_member_load_totals,{candidate_members:28,cpu_exact_access_loads:54,differing_access_multisets:0,equal_nonzero_access_multisets:14,equal_zero_access_multisets:14,same_offset_member_pairs:28,unity_exact_access_loads:54,unsupported_member_pairs:0})&&prior.admitted_layout_stages===0&&prior.runtime_binding_verified===false&&prior.semantic_identity_verified===false&&prior.negative_absence_proven===false,"historical prior");
  return {old_fixture_controls:15,new_fixture_controls:16,private_source_absent:true,actual_new_stage_analysis:false,prior_full_layout_admitted:0};
}
export function terminalModel(records,seed){
  const out=new Set(),seen=new Set(),pending=[seed];
  while(pending.length){let v=pending.pop();if(seen.has(v))continue;seen.add(v);let uses=records.filter(x=>x.args.includes(v));if(!uses.length)out.add("dead_end");
    for(const x of uses){if(x.op==="OpStore"&&x.args[1]===v)out.add(x.storage==="Output"?"direct_output_store":"direct_local_store");else if(["OpFAdd","OpFSub","OpFMul","OpCopyObject","OpCompositeExtract"].includes(x.op))pending.push(x.dst);else out.add("unsupported_use");}}
  return [...out].sort();
}
