// Classify the observed failed normal-contrast receipt; no attribution without a guest first-failure checkpoint.
import {readFileSync} from 'node:fs';
function auditMissingRaster(t,b,o,v){
 const checks={
 transport:t.run_id==="47565852562-1"&&t.android_api===30&&t.requested_gpu==="lavapipe"&&["clean_exit","process_exit_observed","four_input_byte_comparisons","layer_disabled_exact"].every(k=>t[k]===true)&&["fatal_signal_count","java_fatal_count","matched_process_records"].every(k=>t[k]===0)&&t.raster_pulled===false,
 boot:b.apk_sha256===t.apk_sha256&&b.actual_runtime_receipt_pulled===true&&b.ready_pulled===true&&b.input_published===true&&b.exit===0&&b.global_fatal_exception_seen===false&&b.global_native_signal_seen===false,
 bundle:v.status==="OBSERVED_FOUR_TRACED_ANDROID_SCENE_BUNDLES_ABA"&&v.verified_binary_cases===4&&v.editor_scene_bundles_built===12&&v.android_scene_bundle_binary_verified===true&&v.android_runtime_draw_verified===false&&v.cases.length===4&&v.cases.every(c=>c.admitted===true&&c.candidate_scene_pair_hashes_exact===524),
 rejection:o.status==="INCONCLUSIVE"&&o.phase==="guest"&&o.case_index===2&&o.failure_type==="ValueError"&&o.failure_reason==="private_failure"&&["game_runtime","physical_phone","white_mesh_repair_verified","original_lighting_verified","original_shader_sampling_semantics_verified","actual_engine_selected_module_pairs_verified","original_payload_exported","XAPK"].every(k=>o[k]===false)
 };
 return {checks,admitted:Object.values(checks).every(Boolean),classification:"NO_RASTER_PULLED_GUEST_REJECTION",renderAdmitted:false,rootCauseIdentified:false,nativeCrashProven:false};
}
const paths=process.argv.slice(2);if(paths.length!==4)throw Error('Use transport.json boot.json contrast.json bundle.json');const r=auditMissingRaster(...paths.map(p=>JSON.parse(readFileSync(p,'utf8'))));console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
