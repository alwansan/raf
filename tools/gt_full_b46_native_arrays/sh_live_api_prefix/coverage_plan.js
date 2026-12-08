// Source-free planning utility; never authorizes original memory access or binding.
"use strict";
const FIELDS=[
  "BIND_DYN_COUNT",
  "BIND_FIRST_NONZERO",
  "BIND_GRAPHICS",
  "BIND_HAS_DYN",
  "BIND_MULTI_SET",
  "BIND_OTHER",
  "BIND_SETS",
  "BIND_SET_COUNT",
  "BUF_BIND",
  "BUF_BIND_NONZERO",
  "BUF_BIND_OK",
  "BUF_CREATE",
  "BUF_CREATE_OK",
  "BUF_DESTROY",
  "BUF_PNEXT",
  "BUF_STORAGE",
  "BUF_UNIFORM",
  "CAPTURED_DIRECT",
  "CAPTURED_INDEXED",
  "CMD_ALLOC",
  "CMD_ALLOC_COUNT",
  "CMD_ALLOC_OK",
  "CMD_ALLOC_PNEXT",
  "CMD_ALLOC_SECONDARY",
  "CMD_BEGIN",
  "CMD_BEGIN_OK",
  "CMD_END",
  "CMD_END_OK",
  "CMD_FREE",
  "CMD_FREE_COUNT",
  "CMD_POOL_RESET",
  "CMD_POOL_RESET_OK",
  "CMD_RESET",
  "CMD_RESET_OK",
  "COPY_ARRAY",
  "COPY_BUFFER",
  "COPY_PNEXT",
  "COPY_ROWS",
  "DEVICE_CREATED",
  "DEVICE_DESTROYED",
  "DEVICE_IDLE",
  "DEVICE_IDLE_OK",
  "DRAW_DIRECT",
  "DRAW_INDEXED",
  "DRAW_INDEXED_INDIRECT",
  "DRAW_INDIRECT",
  "DSL_ARRAY_BINDINGS",
  "DSL_BINDINGS",
  "DSL_CREATE",
  "DSL_CREATE_OK",
  "DSL_DESTROY",
  "DSL_DYNAMIC_STORAGE",
  "DSL_DYNAMIC_UBO",
  "DSL_FLAGS",
  "DSL_MULTI_BINDINGS",
  "DSL_OTHER",
  "DSL_PNEXT",
  "DSL_STORAGE",
  "DSL_UBO",
  "EXECUTE_SECONDARY",
  "EXECUTE_SECONDARY_COUNT",
  "FILL_BUFFER",
  "FLUSH",
  "FLUSH_OK",
  "FLUSH_RANGES",
  "INVALIDATE",
  "INVALIDATE_OK",
  "INVALIDATE_RANGES",
  "MAP",
  "MAP_FLAGS",
  "MAP_NONZERO",
  "MAP_OK",
  "MAP_WHOLE",
  "MEM_ALLOC",
  "MEM_ALLOC_OK",
  "MEM_ALLOC_PNEXT",
  "MEM_FREE",
  "OVERSIZE",
  "PIPE_BIND_GRAPHICS",
  "PIPE_BIND_OTHER",
  "PL_CREATE",
  "PL_CREATE_OK",
  "PL_DESTROY",
  "PL_MULTI_SET",
  "PL_PNEXT",
  "PL_PUSH_RANGE",
  "POOL_CREATE",
  "POOL_CREATE_OK",
  "POOL_DESTROY",
  "POOL_FLAGS",
  "POOL_PNEXT",
  "POOL_RESET",
  "POOL_RESET_OK",
  "PUSH_CONSTANTS",
  "QUERY_BIND_DESCRIPTOR_BUFFERS",
  "QUERY_BIND_MEMORY2",
  "QUERY_BIND_MEMORY2_KHR",
  "QUERY_BIND_SETS2",
  "QUERY_BIND_SETS2_KHR",
  "QUERY_COPY_BUFFER2",
  "QUERY_COPY_BUFFER2_KHR",
  "QUERY_CREATE_TEMPLATE",
  "QUERY_CREATE_TEMPLATE_KHR",
  "QUERY_DRAW_INDEXED_INDIRECT_COUNT",
  "QUERY_DRAW_INDEXED_INDIRECT_COUNT_KHR",
  "QUERY_GET_DESCRIPTOR",
  "QUERY_MAP2",
  "QUERY_MAP2_KHR",
  "QUERY_PUSH_DESCRIPTOR",
  "QUERY_PUSH_TEMPLATE",
  "QUERY_SET_DESCRIPTOR_BUFFER_OFFSETS",
  "QUERY_SUBMIT2",
  "QUERY_SUBMIT2_KHR",
  "QUERY_UNMAP2",
  "QUERY_UNMAP2_KHR",
  "QUERY_UPDATE_TEMPLATE",
  "QUERY_UPDATE_TEMPLATE_KHR",
  "QUEUE_IDLE",
  "QUEUE_IDLE_OK",
  "RESET_FENCES",
  "RESET_FENCES_OK",
  "SET_ALLOC",
  "SET_ALLOC_COUNT",
  "SET_ALLOC_MULTI",
  "SET_ALLOC_OK",
  "SET_ALLOC_PNEXT",
  "SET_FREE",
  "SET_FREE_COUNT",
  "SET_FREE_OK",
  "SUBMIT",
  "SUBMIT_BATCH",
  "SUBMIT_CMD_COUNT",
  "SUBMIT_FENCE",
  "SUBMIT_MULTI_BATCH",
  "SUBMIT_MULTI_CMD",
  "SUBMIT_OK",
  "SUBMIT_PNEXT",
  "SUBMIT_SEMAPHORES",
  "UNMAP",
  "UPDATE",
  "UPDATE_BUFFER",
  "WAIT_FENCES",
  "WAIT_FENCES_OK",
  "WRITE_ARRAY",
  "WRITE_DYNAMIC_STORAGE",
  "WRITE_DYNAMIC_UBO",
  "WRITE_NONZERO_ARRAY",
  "WRITE_OTHER",
  "WRITE_PNEXT",
  "WRITE_ROWS",
  "WRITE_STORAGE",
  "WRITE_UBO"
];
const GROUPS=[
  {
    "key": "descriptor_layout",
    "metrics": [
      "DSL_ARRAY_BINDINGS",
      "DSL_DYNAMIC_STORAGE",
      "DSL_STORAGE",
      "DSL_OTHER",
      "DSL_MULTI_BINDINGS",
      "DSL_FLAGS",
      "DSL_PNEXT"
    ],
    "need": "Variable layout count/type, descriptor arrays, layout flags and pNext; previous authored observer accepts exactly two bindings and no flags/pNext."
  },
  {
    "key": "pipeline_layout",
    "metrics": [
      "PL_MULTI_SET",
      "PL_PUSH_RANGE",
      "PL_PNEXT",
      "PUSH_CONSTANTS"
    ],
    "need": "Track ordered set layouts, compatible ranges and push-constant paths; previous observer accepts a single set and no push ranges."
  },
  {
    "key": "descriptor_pool_and_set_lifetime",
    "metrics": [
      "POOL_FLAGS",
      "POOL_PNEXT",
      "POOL_RESET",
      "SET_FREE",
      "SET_ALLOC_MULTI",
      "SET_ALLOC_PNEXT"
    ],
    "need": "Track pool generation, reset/free, arbitrary allocation count, allocation pNext and flags; authored fixture admitted exactly two allocated sets."
  },
  {
    "key": "descriptor_update_shape",
    "metrics": [
      "WRITE_ARRAY",
      "WRITE_NONZERO_ARRAY",
      "WRITE_OTHER",
      "WRITE_STORAGE",
      "WRITE_DYNAMIC_STORAGE",
      "WRITE_PNEXT",
      "COPY_ARRAY",
      "COPY_PNEXT"
    ],
    "need": "Classify descriptor type, array spans and copy/update semantics; authored observer accepted one UBO element per write, no pNext."
  },
  {
    "key": "descriptor_bind_shape",
    "metrics": [
      "BIND_FIRST_NONZERO",
      "BIND_MULTI_SET",
      "BIND_OTHER",
      "BIND_HAS_DYN",
      "BIND_DYN_COUNT"
    ],
    "need": "Track firstSet, set layout compatibility, ordered dynamic offsets and bind points; authored observer accepted firstSet=0, one set and exactly one dynamic offset. Nonzero dynamic counts alone do not show a mismatch."
  },
  {
    "key": "command_lifetime",
    "metrics": [
      "CMD_RESET",
      "CMD_POOL_RESET",
      "CMD_ALLOC_SECONDARY",
      "CMD_ALLOC_PNEXT",
      "EXECUTE_SECONDARY",
      "DRAW_INDIRECT",
      "DRAW_INDEXED_INDIRECT"
    ],
    "need": "Track command/pool generations, secondary inheritance/execution and indirect work; reject unsupported target command chains."
  },
  {
    "key": "submission_shape",
    "metrics": [
      "SUBMIT_MULTI_BATCH",
      "SUBMIT_MULTI_CMD",
      "SUBMIT_SEMAPHORES",
      "SUBMIT_PNEXT",
      "SUBMIT_FENCE",
      "WAIT_FENCES",
      "RESET_FENCES",
      "DEVICE_IDLE"
    ],
    "need": "Track batched queue work, fence generations, semaphore dependencies and completion; previous authored observer accepted one batch and command with no semaphores."
  },
  {
    "key": "buffer_memory_provenance",
    "metrics": [
      "BUF_BIND_NONZERO",
      "BUF_STORAGE",
      "BUF_PNEXT",
      "MEM_ALLOC_PNEXT",
      "MAP_NONZERO",
      "MAP_WHOLE",
      "MAP_FLAGS",
      "FLUSH",
      "INVALIDATE",
      "UNMAP"
    ],
    "need": "Track exact allocation type flags, buffer binding range, map lifetime, noncoherent visibility and remapping; do not read original memory. Authored fixture had one small coherent UBO at snapshot."
  },
  {
    "key": "buffer_gpu_writes",
    "metrics": [
      "COPY_BUFFER",
      "UPDATE_BUFFER",
      "FILL_BUFFER"
    ],
    "need": "Track destination range and dependency barriers for potential GPU writes; aggregate counts do not identify overlap with target uniform memory."
  }
];
function classifyPrefix(q,fields,groups){
  function require(ok,code){if(!ok)throw Error(code);}
  require(q&&q.scope==="original_derived_isolated_unity_editor_api_capture_prefix","scope");
  require(q.capture_prefix_aggregate_only===true&&q.prior_abi_replayed_exact===true&&q.prior_authored_memory_calibration_authenticated===true&&q.direct_indexed_capture_replayed===true,"replay");
  for(const k of ["full_lifetime_census_verified","process_lifetime_aggregate_only","complete_api_coverage_verified","original_runtime_binding_verified","original_runtime_descriptor_values_verified","mapped_memory_bytes_read","query_counts_are_invocation_counts","zero_counts_prove_absence","production","device","XAPK"])require(q[k]===false,k);
  require(q.validated_captured_stages===18&&q.coordinate_collision_candidates===14&&q.metric_count===152,"capture_scope");
  const c=q.core_api_metrics,a=q.extension_or_newer_api_lookup_metrics;
  require(c&&a&&typeof c==="object"&&typeof a==="object"&&!Array.isArray(c)&&!Array.isArray(a),"metric_objects");
  const expected=fields.filter(k=>!k.startsWith("QUERY_")),queries=fields.filter(k=>k.startsWith("QUERY_"));
  function exact(o,names){return Object.keys(o).length===names.length&&names.every(k=>Object.prototype.hasOwnProperty.call(o,k)&&Number.isInteger(o[k])&&o[k]>=0&&o[k]<=2147483647);}
  require(exact(c,expected)&&exact(a,queries),"metric_schema");
  require(c.DEVICE_CREATED===1&&c.DEVICE_DESTROYED===0&&c.CAPTURED_DIRECT===0&&c.CAPTURED_INDEXED===9&&c.DRAW_INDEXED>=9&&c.OVERSIZE===0,"prefix_boundary");
  return {scope:"diagnostic_api_path_planning_only",observations:groups.map(g=>({path:g.key,nonzero_metrics:g.metrics.filter(k=>c[k]>0).map(k=>({metric:k,count:c[k]})),zero_metrics:g.metrics.filter(k=>c[k]===0),next_calibration:g.need,counts_establish_target_attribution:false})),newer_or_extension_lookup_only:queries.filter(k=>a[k]>0).map(k=>({metric:k,count:a[k]})),lookup_invocations_verified:false,zero_counts_prove_absence:false,original_memory_read_allowed:false,original_binding_admitted:false,full_lifetime_census_verified:false,production:false,device:false,XAPK:false};
}
function selftest(fields,groups){
 let n=0;function ok(x){if(!x)throw Error("test_failed_"+n);n++;}
 const q={scope:"original_derived_isolated_unity_editor_api_capture_prefix",capture_prefix_aggregate_only:true,prior_abi_replayed_exact:true,prior_authored_memory_calibration_authenticated:true,direct_indexed_capture_replayed:true,validated_captured_stages:18,coordinate_collision_candidates:14,metric_count:152,core_api_metrics:Object.fromEntries(fields.filter(k=>!k.startsWith("QUERY_")).map(k=>[k,0])),extension_or_newer_api_lookup_metrics:Object.fromEntries(fields.filter(k=>k.startsWith("QUERY_")).map(k=>[k,0]))};
 for(const k of ["full_lifetime_census_verified","process_lifetime_aggregate_only","complete_api_coverage_verified","original_runtime_binding_verified","original_runtime_descriptor_values_verified","mapped_memory_bytes_read","query_counts_are_invocation_counts","zero_counts_prove_absence","production","device","XAPK"])q[k]=false;
 Object.assign(q.core_api_metrics,{DEVICE_CREATED:1,CAPTURED_INDEXED:9,DRAW_INDEXED:9});
 function reject(fn){const x=JSON.parse(JSON.stringify(q));fn(x);try{classifyPrefix(x,fields,groups);return false;}catch(e){return true;}}
 ok(classifyPrefix(q,fields,groups).observations.every(g=>g.nonzero_metrics.length===0));
 ok(classifyPrefix(q,fields,groups).original_memory_read_allowed===false);
 q.core_api_metrics.SET_FREE=2;ok(classifyPrefix(q,fields,groups).observations.find(g=>g.path==="descriptor_pool_and_set_lifetime").nonzero_metrics[0].count===2);
 q.core_api_metrics.SUBMIT_MULTI_CMD=4;ok(classifyPrefix(q,fields,groups).observations.find(g=>g.path==="submission_shape").nonzero_metrics[0].metric==="SUBMIT_MULTI_CMD");
 q.extension_or_newer_api_lookup_metrics.QUERY_SUBMIT2=3;let a=classifyPrefix(q,fields,groups);ok(a.newer_or_extension_lookup_only[0].count===3&&!a.lookup_invocations_verified);
 ok(reject(x=>x.core_api_metrics.DEVICE_DESTROYED=1));
 ok(reject(x=>x.core_api_metrics.CAPTURED_INDEXED=8));
 ok(reject(x=>x.core_api_metrics.RAW_HANDLE=1));
 ok(reject(x=>delete x.core_api_metrics.MAP));
 ok(reject(x=>x.core_api_metrics.MAP=-1));
 ok(reject(x=>x.extension_or_newer_api_lookup_metrics.QUERY_SUBMIT2=1.5));
 ok(reject(x=>x.original_runtime_binding_verified=true));
 ok(reject(x=>x.prior_abi_replayed_exact=false));
 ok(reject(x=>x.coordinate_collision_candidates=0));
 ok(reject(x=>x.full_lifetime_census_verified=true));
 ok(reject(x=>x.core_api_metrics.OVERSIZE=1));
 ok(reject(x=>x.scope="authored_only"));
 ok(groups.every(g=>g.metrics.every(k=>fields.includes(k)&&!k.startsWith("QUERY_")))&&fields.length===152);
 return n;
}
if(require.main===module){
  const fs=require("node:fs");
  if(process.argv.length===3&&process.argv[2]==="--selftest"){console.log("GT_SH_API_COVERAGE_PLAN_CONTROLS_PASS="+selftest(FIELDS,GROUPS));}
  else if(process.argv.length===4){const q=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));const result=classifyPrefix(q,FIELDS,GROUPS);fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+"\n",{flag:"wx",mode:0o600});}
  else{console.error("usage: node coverage_plan.js --selftest | prefix.json plan.json");process.exitCode=2;}
}
module.exports={classifyPrefix:q=>classifyPrefix(q,FIELDS,GROUPS),selftest:()=>selftest(FIELDS,GROUPS)};
