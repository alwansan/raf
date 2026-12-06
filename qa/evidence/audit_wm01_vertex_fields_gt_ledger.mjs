// Aggregate-only independent audit. Authenticate official runs, upload/API digests, pinned blobs separately.
// No guest execution, original runtime field value, or full scene proof inferred.
import {readFileSync} from "node:fs";
function audit(current,prior,build,beforePlan,beforeState,afterPlan,afterState,oldShard,newShard) {
 const ck=(b,m)=>{if(!b)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 for(const k of ["XAPK","game_runtime","physical_phone","original_payload_exported","white_mesh_repair_verified"])ck(current[k]===false,"scope "+k);
 for(const k of ["actual_numeric_values_verified","original_managed_execution_verified","runtime_field_write_order_verified"])ck(current[k]===false,"scope "+k);
 ck(current.status==="OBSERVED_VERTEX_FIELD_PROVIDERS"&&current.phase==="complete"&&current.measurement_complete===true&&current.exact_field_definitions===4,"current header");
 const rows=current.vertex_provider_rows,old=prior.provenance.anonymous_rows.filter(r=>r.group==="vertex_only");
 ck(eq(rows.map(r=>r.ordinal),[2,6,7,37])&&eq(rows.map(r=>r.ordinal),old.map(r=>r.ordinal))&&old.every(r=>r.dimension===1&&r.setter_sites===1),"ordinal join");
 for(const [i,r] of rows.entries()){
  const f=r.exact_field;
  ck(f.definition_count===1&&f.field_type==="float"&&f.public===true&&f.metadata_serialization_candidate===true&&[f.static,f.readonly,f.not_serialized,f.serialize_field].every(x=>x===false),"metadata "+r.ordinal);
  ck(f.address_sites===0&&f.this_receiver_stores===f.store_sites&&f.constructor_stores===1&&f.writer_expression_counts.roots===f.store_sites,"writer counts");
  ck(old[i].operand_kinds[r.operand_kind]===1&&r.setter_expression_counts.roots===1&&r.setter_expression_counts.bounded_stack_graph_complete===1,"setter join");
  if(i<3){
   ck(r.operand_kind==="direct_this_field"&&r.receiver_kind==="this"&&r.receiver_field===null,"direct receiver");
   ck(f.store_sites===4&&f.distinct_writer_methods===3&&f.named_lifecycle_stores===1&&f.finite_literal_stores===2&&f.distinct_finite_literal_values===2&&f.field_root_store_sites===1,"direct stores");
   ck(f.writer_expression_counts.bounded_stack_graph_complete===3&&f.writer_expression_counts.local_unexpanded===2&&f.all_direct_stores_same_finite_literal_candidate===false&&f.sole_observed_constructor_literal_candidate===false,"partial writer graph");
  } else {
   ck(r.operand_kind==="other_field_receiver"&&r.receiver_kind==="instance_field"&&f.store_sites===1&&f.distinct_writer_methods===1&&f.finite_literal_stores===1&&f.distinct_finite_literal_values===1&&f.field_root_store_sites===0&&f.named_lifecycle_stores===0&&f.sole_observed_constructor_literal_candidate===true&&f.all_direct_stores_same_finite_literal_candidate===true,"nested candidate");
   const n=r.receiver_field;
   ck(n.definition_count===1&&n.field_type==="other"&&n.store_sites===1&&n.address_sites===0&&n.constructor_stores===1&&n.metadata_serialization_candidate===true&&n.finite_literal_stores===0&&n.writer_expression_counts.constructor===1&&n.writer_expression_counts.api_other_unity===1,"nested receiver");
  }
 }
 ck(build.status==="INCONCLUSIVE"&&build.apk_present===false&&build.child_exit===2&&build.wrapper_guard_exact===true&&build.build_receipt_present===true&&build.method_entered===true,"failed build");
 ck(build.build.apk_bytes===0&&build.build.android_vulkan_only===true&&build.build.phase==="build"&&build.build.failure_category==="InvalidOperationException"&&build.compiler_error_codes.length===0&&eq(build.categories,["gradle_dependency_resolution","gradle_failure","gradle_network_timeout"]),"build failure scope");
 const a="ledger/20261206-common-03.json",b="ledger/20261206-common-04.json";
 for(const d of [beforePlan,beforeState,afterPlan,afterState])ck(d.ledger_parts.length===32,"manifest count");
 ck(Object.keys(oldShard).length===15&&Object.keys(newShard).length===52&&Object.keys(oldShard).every(k=>eq(oldShard[k],newShard[k])),"archive preservation");
 const newKeys=Object.keys(newShard).filter(k=>!(k in oldShard));
 ck(newKeys.length===37&&newKeys.every(k=>k.startsWith("latest_")&&eq(beforePlan[k],newShard[k])&&eq(beforeState[k],newShard[k])&&!(k in afterPlan)&&!(k in afterState)),"new shared keys");
 const strip=(d,p)=>d.ledger_parts.filter(x=>x.path!==p);
 const merge=(d,s)=>{let z={...d};delete z.ledger_parts;for(const [k,v] of Object.entries(s)){ck(!(k in z),"duplicate "+k);z[k]=v}return z};
 const repair="latest_gt_ledger_repair_20261206_dynamic_palette",checkpoint="latest_g6_original_managed_light_dynamic_palette_checkpoint";
 for(const [x,y] of [[beforePlan,afterPlan],[beforeState,afterState]]){
  ck(eq(strip(x,a),strip(y,b))&&strip(x,a).length===31,"other manifests");
  const old=x.ledger_parts.find(t=>t.path===a),now=y.ledger_parts.find(t=>t.path===b);
  ck(old.blob_sha==="0fc722a816b6fd3661663bbc73443cdfdd2b4a3b"&&now.blob_sha==="7ae52fc0e43fc1c440467d53f324d3c084f6d710"&&eq([...old.keys].sort(),Object.keys(oldShard).sort())&&eq([...now.keys].sort(),Object.keys(newShard).sort()),"manifest archive pins");
  const i=merge(x,oldShard),j=merge(y,newShard);
  ck(Object.keys(i).every(k=>k in j)&&eq(Object.keys(j).filter(k=>!(k in i)),[repair])&&eq(Object.keys(i).filter(k=>!eq(i[k],j[k])),[checkpoint]),"logical conservation");
  ck(i[checkpoint].status==="ACTUAL_COMPILE_FAILURE_CORRECTED_RETRY_PREPARED"&&j[checkpoint].status==="ACTUAL_ORIGINAL_AMBIENT_DYNAMIC_PALETTE_FIVE_GETTERS_PASS","checkpoint transition");
  ck(j[repair].original_limit_bytes===262144&&j[repair].archived_shared_keys===37&&j[repair].replacement_keys===52,"repair bound");
 }
 return {classification:["STATIC_VERTEX_FIELD_WRITER_CANDIDATES_ONLY","VERTEX_SINGLETON_PRE_GUEST_GRADLE_FAILURE","BOUNDED_GT_LEDGER_LOGICAL_CONSERVATION"],directFields:3,nestedField:1,directWriterSites:13,movedKeys:37,unchangedParts:31};
}
const args=process.argv.slice(2);if(args.length!==9)throw Error("usage: node audit_wm01_vertex_fields_gt_ledger.mjs field.json prior.json build.json before-plan.json before-state.json after-plan.json after-state.json old-shard.json new-shard.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
