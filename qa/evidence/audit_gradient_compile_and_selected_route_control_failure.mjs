// Independent bounded failure receipt gates, not compiler or runtime execution.
function eq(a,b){const n=x=>Array.isArray(x)?x.map(n):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,n(x[k])])):x;return JSON.stringify(n(a))===JSON.stringify(n(b))}
function need(x,m){if(!x)throw Error(m)}
export function auditCompile(d,q,x){
  need(d.scope==="bounded_editor_failure_diagnostic_no_private_payload"&&d.verification_failure==="none"&&d.editor_outcome==="failure"&&d.private_stage_marker_present===true&&d.editor_result_file_present===false&&d.verification_report_present===true,"diagnostic");
  need(eq(d.editor_log,{assembly_load_failure:false,compilation_failed:true,compiler_codes:["CS0117"],compiler_error_lines:2,method_missing:false,present:true,within_bound:true})&&eq(d.editor_stdout,{assembly_load_failure:false,compilation_failed:true,compiler_codes:[],compiler_error_lines:0,method_missing:false,present:true,within_bound:true}),"compiler");
  need(q.editor_failure_stage==="other"&&q.editor_outcome==="failure"&&q.editor_guard===true&&q.editor_result_present===false&&q.input_drift===0&&q.managed_dlls_rehashed===21&&q.external_dependencies===33&&q.original_export_unchanged===true&&q.original_private_unchanged===true&&q.destination_kind===1&&q.original_plugin_meta_exact===false,"import integrity");
  for(const k of ["XAPK","device","production"])need(q[k]===false&&d[k]===false,k);
  for(const k of ["active_gradient_import_verified","diagnostic_remap_only","full_scene_import_verified","runtime_reachability_verified","unchanged_export_script_binding_verified"])need(q[k]===false,k);
  need(eq(q.counts,{alphaCountExact:0,alphaTimesQuantizedExact:0,alphaValuesExact:0,arrays:0,colorCountExact:0,colorTimesQuantizedExact:0,colorValuesExact:0,gradients:0,modeExact:0})&&Object.keys(q.flags).length===13&&Object.values(q.flags).every(v=>v===false),"probe not observed");
  need(x.exact_document===true&&x.exact_script_tuple===true&&eq(x.key_categories,[[2,2,2],[2,2,2],[2,2,2]])&&x.unity_import_verified===false,"source export");
  return {compiler_error_code:"CS0117",compiler_error_lines:2,distinct_error_causes_proved:false,exact_member_proved:false,integrity_verified:true,active_import_verified:false};
}
export function auditDecoderFailure(log,job,nArtifacts){
  need(job.id===147006687975&&job.conclusion==="failure"&&job.steps.length===16&&nArtifacts===0,"job");
  const step=n=>job.steps.find(s=>s.name===n)?.conclusion;
  need(step("Verify source skybox calibrated binding audit controls")==="failure"&&step("Checkout exact immutable ZIP2 manifest only")==="skipped"&&step("Join selected scene script identities to bounded declared skybox routes")==="skipped"&&step("Clean all private original shader, material, decoder and logs")==="success","failure stage");
  need(log.some(s=>s.startsWith("test_exact_identity_and_anonymity ")&&s.endsWith("... ERROR"))&&log.includes("ValueError: scene_shader_transaction_contract")&&log.some(s=>s.includes('p=tuple(fields.decode(s).split("\\t"))'))&&log.includes("FAILED (errors=1, skipped=1)")&&log.some(s=>/^Ran 26 tests in /.test(s)),"decoder failure");
  return {tests_reported:26,errors:1,skips:1,source_acquired:false,selected_scene_route_result:false};
}
