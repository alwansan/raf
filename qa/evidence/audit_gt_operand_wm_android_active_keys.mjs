// Pinned aggregate-only audit. Authenticate official job/run/head, step conclusions and API artifact metadata separately. No private archives.
import {readFileSync} from 'node:fs';
export function audit(gtLog,priorLog,wmLog) {
  const assert=(v,m)=>{if(!v)throw Error(m)};
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const records=(log,marker)=>log.split(/\r?\n/).filter(x=>/^\d{4}-\d\d-\d\dT\S+Z /.test(x)&&x.slice(x.indexOf(" ")+1).startsWith(marker)).map(x=>x.slice(x.indexOf(" ")+1+marker.length));
  const one=(log,marker)=>{const r=records(log,marker);assert(r.length===1,"marker count "+marker);return r[0]};
  const obj=(log,marker)=>JSON.parse(one(log,marker+" "));
  const p=obj(priorLog,"GT_GRADIENT_CONSUMER_IL_CENSUS"),g=obj(gtLog,"GT_GRADIENT_CONSUMER_OPERAND_CENSUS"),d=g.operand_diagnostic;
  assert(one(gtLog,"GT_GRADIENT_CONSUMER_OPERAND_SELFTEST_PASS=")==="16","operand selftests");
  one(gtLog,"GT_GRADIENT_CONSUMER_IL_EXACT_REPLAY_PASS");
  const copy={...g};delete copy.operand_diagnostic;assert(same(copy,p),"exact old graph replay");
  assert(g.providers_rehashed===151&&g.methods_scanned===19118&&g.instructions_scanned===491490&&g.target_root_read_sites===29&&same(g.target_array_read_sites,[3,3,3])&&g.resolved_evaluate_sites===12&&g.unresolved_evaluate_sites===0&&g.unresolved_selected_call_operands===14&&g.unresolved_watched_field_operands===0&&g.unique_consumer_fields===4,"graph partition");
  assert(g.consumer_rows.length===9&&g.consumer_rows.every((r,i)=>r.source_mode===(i<6?"prefix":"full")&&r.exact_declared_target_type===true),"source rows");
  assert(g.method_graph_only===true&&g.operand_dataflow_verified===false&&g.runtime_reachability_verified===false&&g.unity_import_verified===false&&g.production===false&&g.device===false&&g.XAPK===false,"GT scope");
  assert(d.bounded_basic_block_proof_only===true&&d.runtime_reachability_verified===false&&d.array_sites===9&&d.evaluate_sites===12&&d.direct_array_argument_sites===3,"operand scope");
  assert(same(d.array_receiver_categories,["unresolved_or_other","root_from_parameter","root_from_exact_consumer_field","root_other_receiver","nested_parameter_only"])&&same(d.array_receiver_rows,Array.from({length:3},()=>[1,0,1,1,0])),"array split");
  assert(same(d.evaluate_receiver_categories,["unresolved_or_other","parameter_array_element","exact_array_other_receiver","exact_consumer_array_constant_index","exact_consumer_array_unknown_index"])&&same(d.evaluate_receiver_counts,[9,3,0,0,0])&&same(d.direct_evaluate_by_array,[0,0,0]),"Evaluate split");
  assert(same(d.joined_index_rows,Array.from({length:3},()=>[1,1,1,0]))&&d.consumer_occurrence_transfer_rows.length===9&&d.consumer_occurrence_transfer_rows.every((r,i)=>r.source_mode===g.consumer_rows[i].source_mode&&same(r.exact_call_parameter_to_evaluate,i===1||i===4?[3,3,3]:[0,0,0])),"transfer occurrence partition");
  const w=records(wmLog,"WM01_ACTIVE_KEYS_ANDROID ").map(JSON.parse);
  assert(w.length===2,"two WM receipts");const [stage,final]=w;
  assert(stage.status==="PREPARED_ACTIVE_KEYS_ANDROID"&&stage.phase==="complete"&&stage.source_active_keys_exact===true&&stage.same_run_editor_reference===true&&stage.single_threaded_mobile_rendering_requested===true&&stage.graphics_jobs_disabled_requested===true,"stage");
  const b=obj(wmLog,"WM01_AUTHORED_PLAYER_BUILD_DIAGNOSTIC");
  assert(b.status==="OBSERVED_AUTHORED_PLAYER_BUILD"&&b.child_exit===0&&b.apk_present===true&&b.build_receipt_present===true&&b.wrapper_guard_exact===true&&b.original_assets_loaded===false&&b.run_id==="47885854026-1"&&b.build.run_id===b.run_id&&b.build.android_vulkan_only===true&&b.build.android_gles3_only===false&&b.build.graphics_api==="Vulkan"&&b.build.x86_64_enum===true&&b.build.unity_version==="2021.3.45f2"&&b.build.apk_bytes===12355258,"build");
  const guest=obj(wmLog,"WM01_ACTIVE_KEYS_GUEST");
  assert(same(guest,final.guest_diagnostics),"guest receipt parity");
  for(const k of ["android_player","api30","boot_identity_checked","boot_resource_loaded","exact_unity_version","independent_construction","lavapipe_device","linear","run_identity_matches","vulkan_backend"])assert(guest[k]===true,"guest "+k);
  assert(guest.graphics_multi_threaded===false&&guest.guest_error==="none"&&guest.guest_phase==="complete"&&guest.guest_status==="OBSERVED"&&guest.gradient_samples===51&&guest.curve_samples===51,"guest sample/scope");
  assert(one(wmLog,"WM01_ACTIVE_KEYS_RECEIPT=")==="PASS explicit_draws=0 authored_gpu_resources=0","receipt");
  const t=obj(wmLog,"WM01_LAYER_TEARDOWN");
  assert(t.mode==="baseline"&&t.process_exit_observed===true&&t.fatal_signal_count===0&&t.java_fatal_count===0&&same(t.signal_numbers,[]),"teardown");
  assert(one(wmLog,"WM01_ACTIVE_KEYS_TEARDOWN_GATE=")==="PASS"&&one(wmLog,"WM01_ACTIVE_KEYS_TRANSPORT_EXIT ")==="phase=complete rc=0","transport");
  assert(final.status==="OBSERVED_ACTIVE_KEYS_ANDROID"&&final.phase==="complete","final status");
  for(const k of ["actual_android_vulkan_player","clean_exit","editor_android_active_evaluation_exact","independent_android_evaluation_repeat_exact","measurement_complete","source_active_keys_exact"])assert(final[k]===true,"final "+k);
  for(const k of ["full_native_state_verified","game_runtime","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","physical_phone","source_shader_raster_verified","white_mesh_repair_verified","XAPK"])assert(final[k]===false,"scope "+k);
  const grid=final.editor_android_grid;assert(grid.all_sample_bits_exact===true&&["curve_bit_exact","curve_numeric_equal","curve_samples","gradient_bit_exact","gradient_numeric_equal","gradient_samples"].every(k=>grid[k]===51),"grid");
  for(const [kind,f,i] of [["gradients",39,20],["curves",60,16]]){const r=final.active_key_readback[kind];assert(r.all_source_members_exact===true&&r.same_mismatch_census===true,"readback scope");for(const key of ["first","second","independent"])assert(r[key].float_members===f&&r[key].integer_members===i&&r[key].float_mismatches===0&&r[key].integer_mismatches===0,"readback counts");}
  const digests=[one(gtLog,"SHA256 digest of uploaded artifact zip is "),one(priorLog,"SHA256 digest of uploaded artifact zip is "),one(wmLog,"SHA256 digest of uploaded artifact zip is ")];assert(same(digests,["de5596a7e9eaf9df5fe44435a6fa746dc30b82d68f6142025d66d1ae6ee1709b","f1c1ad3b4034a9581c7a3a870fe7511fa87b5b8779938eaa02e70e71fed19e09","7405c757de7e8ace59362c1d072736254ea11be36b4c990d6fbf0b3906ce84c6"]),"pinned upload digests");
  return {gt:"BOUNDED_STATIC_ARRAY_ARGUMENT_TRANSFER_PARTIAL",wm:"ACTIVE_PUBLIC_KEYS_ANDROID_EDITOR_BIT_EXACT_NO_RASTER",unresolved_evaluate_receivers:9,parameter_array_element_sites:3,gradient_samples:51,curve_samples:51,explicit_draws:0,fatal_signals:0,digests};
}
if (process.argv[1] && process.argv[1].endsWith('audit_gt_operand_wm_android_active_keys.mjs')) {
 if(process.argv.length!==5){console.error('Usage: node qa/evidence/audit_gt_operand_wm_android_active_keys.mjs GT.log GT_PRIOR.log WM.log');process.exitCode=2;} else {try {console.log(JSON.stringify(audit(...process.argv.slice(2).map(p=>readFileSync(p,'utf8'))),null,2));}catch(e){console.error(String(e));process.exitCode=1;}}
}
