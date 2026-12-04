// Independent lab-only check of safe receipts; no original game or device admission.
function reconcileVulkanCase(build, level, entry) {
  const sha = build?.build?.apk_sha256;
  const validBuild = typeof sha === "string" && /^[a-f0-9]{64}$/.test(sha)
    && build?.status === "OBSERVED_AUTHORED_PLAYER_BUILD" && build?.child_exit === 0
    && build?.apk_present === true && build?.build?.graphics_api === "Vulkan"
    && build?.build?.android_vulkan_only === true && build?.build?.x86_64_enum === true
    && build?.build?.linear === true && build?.original_assets_loaded === false;
  const d = entry?.diagnostic, r = entry?.boot;
  const checks = {
    build: validBuild,
    api: (level === 30 || level === 35) && entry?.api === level,
    host_sha: entry?.host_apk_sha256 === sha,
    host_exit: entry?.host_exit === 0,
    diagnostic_sha: d?.apk_sha256 === sha,
    diagnostic_api: d?.requested_android_api === level && d?.observed_android_api === level,
    diagnostic_exit: d?.exit === 0 && d?.phase === "complete",
    diagnostic_launch: d?.launcher_resolved === true && d?.run_as_admitted === true,
    diagnostic_markers: d?.internal_before_scene_hash_verified === true && d?.internal_awake_hash_verified === true && d?.internal_first_frame_hash_verified === true && d?.receipt_pulled === true,
    diagnostic_scope: d?.original_assets_loaded === false,
    receipt_identity: r?.apk_sha256 === sha && r?.android_api === level && r?.guest_abi === "x86_64",
    receipt_backend: r?.status === "OBSERVED_AUTHORED_ANDROID_PLAYER_BOOT" && r?.backend === "Vulkan" && r?.expected_graphics_api === "Vulkan",
    receipt_compute: r?.before_scene_hash_verified === true && r?.internal_storage_awake_and_frame_verified === true && r?.compute_readback_exact === true && r?.vulkan_runtime_verified === true,
    receipt_scope: r?.original_assets_loaded === false && r?.game_runtime === false && r?.physical_phone === false && r?.XAPK === false,
    requested_gpu: d?.requested_emulator_gpu === "lavapipe" && r?.requested_emulator_gpu === "lavapipe",
  };
  const rejected = Object.keys(checks).filter(k => checks[k] !== true);
  return {api: level, independent_vulkan_case_admitted: rejected.length === 0, rejected_checks: rejected, physical_phone: false, original_game_runtime: false};
}

function reconcileVulkanComparison(input) {
  if (!Array.isArray(input?.cases) || input.cases.length !== 2 || ![30,35].every(api => input.cases.filter(c => c?.api === api).length === 1))
    return {status:"INVALID_CASE_POPULATION",cases:[],passed:0,original_game_runtime:false,XAPK:false};
  const rows = [35,30].map(api=>reconcileVulkanCase(input.build,api,input.cases.find(c=>c.api===api)));
  return {status:"INDEPENDENT_CASE_RECONCILIATION",cases:rows,passed:rows.filter(r=>r.independent_vulkan_case_admitted).length,original_game_runtime:false,XAPK:false};
}

function selfTest() {
  const sha="a".repeat(64);
  const build={status:"OBSERVED_AUTHORED_PLAYER_BUILD",child_exit:0,apk_present:true,original_assets_loaded:false,build:{apk_sha256:sha,graphics_api:"Vulkan",android_vulkan_only:true,x86_64_enum:true,linear:true}};
  function fixture(api){return {api,host_exit:0,host_apk_sha256:sha,diagnostic:{apk_sha256:sha,requested_android_api:api,observed_android_api:api,exit:0,phase:"complete",launcher_resolved:true,run_as_admitted:true,internal_before_scene_hash_verified:true,internal_awake_hash_verified:true,internal_first_frame_hash_verified:true,receipt_pulled:true,original_assets_loaded:false,requested_emulator_gpu:"lavapipe",target_window_focus_observed:false},boot:{apk_sha256:sha,android_api:api,guest_abi:"x86_64",status:"OBSERVED_AUTHORED_ANDROID_PLAYER_BOOT",backend:"Vulkan",expected_graphics_api:"Vulkan",before_scene_hash_verified:true,internal_storage_awake_and_frame_verified:true,compute_readback_exact:true,vulkan_runtime_verified:true,original_assets_loaded:false,game_runtime:false,physical_phone:false,XAPK:false,requested_emulator_gpu:"lavapipe"}}}
  let n=0;const check=(v)=>{if(!v)throw Error("fixture failed "+(n+1));n++;};
  const fresh=()=>({build:JSON.parse(JSON.stringify(build)),cases:[fixture(35),fixture(30)]});
  check(reconcileVulkanComparison(fresh()).passed===2);
  const mutations=[
    c=>{c.diagnostic.internal_before_scene_hash_verified=false},
    c=>{c.diagnostic.apk_sha256="b".repeat(64)},
    c=>{c.diagnostic.exit=1},
    c=>{c.diagnostic.phase="autonomous_receipt_wait"},
    c=>{c.diagnostic.internal_awake_hash_verified=false},
    c=>{c.diagnostic.internal_first_frame_hash_verified=false},
    c=>{c.diagnostic.receipt_pulled=false},
    c=>{c.host_exit=1},
    c=>{c.host_apk_sha256="b".repeat(64)},
    c=>{c.boot.android_api=30},
    c=>{c.boot.compute_readback_exact=false},
    c=>{c.boot.backend="OpenGLES3"},
    c=>{c.diagnostic.observed_android_api=30},
    c=>{delete c.diagnostic},
    c=>{c.boot.original_assets_loaded=true},
    c=>{c.diagnostic.requested_emulator_gpu="swiftshader"}
  ];
  for(const mutate of mutations){const x=fresh();mutate(x.cases[0]);const o=reconcileVulkanComparison(x);check(o.passed===1&&!o.cases[0].independent_vulkan_case_admitted&&o.cases[1].independent_vulkan_case_admitted);}
  const dup=fresh();dup.cases[1].api=35;check(reconcileVulkanComparison(dup).status==="INVALID_CASE_POPULATION");
  const bad=fresh();bad.build.build.apk_sha256="";check(reconcileVulkanComparison(bad).passed===0);
  return {status:"PASS_AUTHORED_RECONCILIATION_CONTROLS",tests:n,actual_guest_data:false};
}

export {reconcileVulkanCase,reconcileVulkanComparison,selfTest};
