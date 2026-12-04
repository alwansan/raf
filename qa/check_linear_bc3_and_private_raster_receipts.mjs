// Aggregate-only independent verifier, no Unity or original data execution.
function validate(g,w){const q=g.observation,rows=q.cases,r=w.observation,eq=(o,ks,v)=>ks.every(k=>o[k]===v);return {
 scope:q.status==="OBSERVED_SYNTHETIC_PERSISTENCE_PHASES"&&q.cleanup===true&&eq(q,["original_source","device","production","XAPK"],false),
 population:JSON.stringify(rows.map(x=>x.case))===JSON.stringify(["legacy_linear_named","legacy_srgb_empty_name","explicit_linear_named","explicit_srgb_empty_name"]),
 linear:rows.every(x=>x.activeColorSpace===1&&x.projectColorSpace===1),
 format:rows.every((x,i)=>x.explicitFormatConstructor===(i>=2)&&x.requestedFormat===(i%2===0?101:100)&&x.formatAfterSet===x.requestedFormat&&x.formatAfterReload===x.requestedFormat&&x.binary_format===x.requestedFormat&&x.binary_format_exact===true),
 identity:rows.every(x=>x.phase==="complete"&&eq(x,["savedArrays","reloadArrays","reloadGuidMatches","reloadFileIdMatches","reloadSamplerMatches"],1)&&eq(x,["binary_read","binary_file_id_exact","binary_name_exact","primaryIdMatches"],true)),
 payload:rows.every(x=>x.nativeByteExactMips===8&&x.nativeByteExactBytes===224&&x.reloadByteExactMips===8&&x.reloadByteExactBytes===224&&x.binary_bytes_exact===true&&x.tempSidecarExists===false),
 sampler:rows.every(x=>x.samplerAfterSetMask===127&&x.samplerAfterCreateMask===126&&x.samplerAfterReserializeMask===127&&x.samplerAfterReloadMask===127),
 tombstone:rows.every(x=>eq(x,["oldGuidMapped","oldPathAbsent","occupiedBeforePersist","occupiedBeforeRebind"],true)&&x.oldGuidLive===false),
 guest:r.guest_api===30&&r.guest_abi==="x86_64"&&r.device_family==="lavapipe"&&r.actual_backend==="Vulkan"&&r.payload_bytes===5500000&&r.unity_final_hashes_exact===true,
 raster:r.authored_loaded_draw_exact===true&&r.authored_draw_receipt_complete===true&&r.authored_raster_frames_exact===5&&r.authored_raster_private_bytes_exact===true&&r.authored_raster_payload_exported===false&&JSON.stringify(r.authored_draw_rows.map(x=>x.label))===JSON.stringify(["empty0","A","B","A2","empty1"])&&r.authored_draw_rows.every(x=>eq(x,["all_exact","coverage_exact","pixels_exact","samples_exact"],true)),
 gpu:r.authored_loaded_bundle_gpu_mesh_exact===true&&r.authored_loaded_gpu_mesh_rows.length===2&&r.authored_loaded_gpu_mesh_rows.every((x,i)=>x.readable===(i===0)&&eq(x,["vertex_bytes_exact","index_bytes_exact","metadata_exact","handles_released"],true)),
 build:w.build.child_exit===0&&w.build.apk_present===true&&w.build.compiler_error_codes.length===0&&w.build.build.apk_sha256===w.boot.apk_sha256,
 boundary:eq(r,["original_assets_loaded","original_bundle_gpu_mesh_verified","original_renderer_draw_verified","game_runtime","physical_phone","XAPK"],false)&&w.boot.global_native_signal_seen===true&&w.boot.process_alive===false&&w.boot.app_exit_records.length===0
}}
export {validate};
