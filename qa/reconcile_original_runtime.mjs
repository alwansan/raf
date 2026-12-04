// Independent public aggregate reconciliation; not a private oracle or installed APK hash.
function reconcileOriginalRuntime(e) {
  const p=e?.pack,s=e?.stage,b=e?.build,r=e?.receipt,v=e?.verify,t=e?.transport;
  const run=e?.run_id;
  const checks={
    same_run_pack: typeof run==="string" && /^\d+-\d+$/.test(run) && p?.run_id===run && typeof p?.bundle_sha256==="string" && /^[a-f0-9]{64}$/.test(p.bundle_sha256),
    pack_scope: p?.status==="OBSERVED_WM01_D_ANDROID_NATIVE_BUNDLE" && p?.phase==="complete" && p?.device_runtime_verified===false && p?.original_game_runtime_verified===false && p?.serialized_shader_and_texture_pointers_exact===true && p?.material_numeric_value_equivalence_verified===true,
    pack_counts: p?.material_rows_exact===5 && p?.material_uv_slots_exact===45 && p?.native_slots_exact===29 && p?.null_slots_exact===16 && p?.container_exact_address_matches===19 && p?.compressed_mip_levels===134,
    stage: s?.status==="PREPARED_WM01_D_ANDROID_NATIVE_RUNTIME" && s?.calibration_points===170 && s?.original_points===6524 && s?.original_textures===12 && s?.original_materials===5 && s?.original_payload_exported===false,
    player: b?.status==="OBSERVED_AUTHORED_PLAYER_BUILD" && b?.run_id===run && b?.build?.run_id===run && b?.child_exit===0 && b?.apk_present===true && b?.original_assets_loaded===false && b?.build?.probe_mode==="bundle" && b?.build?.graphics_api==="Vulkan" && b?.build?.android_vulkan_only===true && b?.build?.x86_64_enum===true && b?.build?.linear===true && typeof b?.build?.apk_sha256==="string" && /^[a-f0-9]{64}$/.test(b.build.apk_sha256),
    transport: t?.phase==="complete" && t?.rc===0,
    receipt: r?.status==="OBSERVED" && r?.phase==="complete" && r?.calibration_rows===2 && r?.texture_rows===12 && r?.material_rows===5,
    runtime: v?.status==="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME" && v?.device_runtime_verified===true && v?.guest_api===30 && v?.guest_abi==="x86_64" && v?.emulator===true && v?.observed_device_family==="lavapipe",
    oracle: v?.calibration_points===170 && v?.calibration_mismatch_channels===0 && v?.native_textures===12 && v?.mips===134 && v?.gpu_points===6524 && v?.gpu_mismatch_channels===0 && v?.original_materials===5 && v?.runtime_texture_uv_edges===29,
    scope: v?.original_renderer_draw_verified===false && v?.original_game_runtime_verified===false && v?.production===false && v?.physical_phone===false && v?.original_payload_exported===false && v?.XAPK===false,
  };
  const rejected=Object.keys(checks).filter(k=>checks[k]!==true);
  return {status:rejected.length===0?"CONSISTENT_SCOPED_RUNTIME_AGGREGATES":"INCONCLUSIVE_RUNTIME_AGGREGATES",rejected_checks:rejected,private_receipt_oracle_independently_recomputed:false,installed_apk_independently_hashed:false,original_renderer_draw_verified:false,original_game_runtime_verified:false,XAPK:false};
}

function selfTest(){
  const run="123-1",sha="a".repeat(64);
  const fixture=()=>({run_id:run,pack:{run_id:run,bundle_sha256:sha,status:"OBSERVED_WM01_D_ANDROID_NATIVE_BUNDLE",phase:"complete",device_runtime_verified:false,original_game_runtime_verified:false,serialized_shader_and_texture_pointers_exact:true,material_numeric_value_equivalence_verified:true,material_rows_exact:5,material_uv_slots_exact:45,native_slots_exact:29,null_slots_exact:16,container_exact_address_matches:19,compressed_mip_levels:134},stage:{status:"PREPARED_WM01_D_ANDROID_NATIVE_RUNTIME",calibration_points:170,original_points:6524,original_textures:12,original_materials:5,original_payload_exported:false},build:{status:"OBSERVED_AUTHORED_PLAYER_BUILD",run_id:run,child_exit:0,apk_present:true,original_assets_loaded:false,build:{run_id:run,probe_mode:"bundle",graphics_api:"Vulkan",android_vulkan_only:true,x86_64_enum:true,linear:true,apk_sha256:sha}},transport:{phase:"complete",rc:0},receipt:{status:"OBSERVED",phase:"complete",calibration_rows:2,texture_rows:12,material_rows:5},verify:{status:"OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME",device_runtime_verified:true,guest_api:30,guest_abi:"x86_64",emulator:true,observed_device_family:"lavapipe",calibration_points:170,calibration_mismatch_channels:0,native_textures:12,mips:134,gpu_points:6524,gpu_mismatch_channels:0,original_materials:5,runtime_texture_uv_edges:29,original_renderer_draw_verified:false,original_game_runtime_verified:false,production:false,physical_phone:false,original_payload_exported:false,XAPK:false}});
  let tests=0;const assert=(v)=>{if(!v)throw Error("control "+(tests+1));tests++};
  assert(reconcileOriginalRuntime(fixture()).rejected_checks.length===0);
  const changes=[
    e=>{e.pack.run_id="122-1"},e=>{e.pack.bundle_sha256=""},e=>{e.pack.native_slots_exact=28},e=>{e.stage.calibration_points=169},e=>{e.build.build.probe_mode="boot"},e=>{e.build.build.graphics_api="OpenGLES3"},e=>{e.build.build.run_id="122-1"},e=>{e.transport.rc=1},e=>{e.receipt.status="INCONCLUSIVE"},e=>{e.receipt.phase="calibration"},e=>{e.receipt.texture_rows=11},e=>{delete e.verify},e=>{e.verify.guest_api=35},e=>{e.verify.observed_device_family="swiftshader"},e=>{e.verify.calibration_mismatch_channels=1},e=>{e.verify.gpu_mismatch_channels=1},e=>{e.verify.runtime_texture_uv_edges=28},e=>{e.verify.original_renderer_draw_verified=true},e=>{e.verify.original_game_runtime_verified=true},e=>{e.verify.XAPK=true}
  ];
  for(const change of changes){const e=fixture();change(e);assert(reconcileOriginalRuntime(e).status==="INCONCLUSIVE_RUNTIME_AGGREGATES")}
  return {tests,status:"PASS_AUTHORED_CONTROLS",actual_guest_data:false};
}

export {reconcileOriginalRuntime,selfTest};
