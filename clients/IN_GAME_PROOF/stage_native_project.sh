#!/usr/bin/env bash
# Independent private diagnostic stages using the existing restoration tools.
# No owner-only limitation, skipped required gate or delivery packaging.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
d="$RUNNER_TEMP/in-game-private"
root="$d/project/ExportedProject"
src="$d/input/Raft_Data"
pristine="$d/pristine"
zip="$GITHUB_WORKSPACE/.gt-zip2"
engine="$d/engine"
managed="$GITHUB_WORKSPACE/Raft/Raft_Data/Managed"
logs="$d/native-stage-logs"
mkdir -m 700 "$logs"
test -d "$root/Assets" && test -d "$src" && test -d "$pristine" && test -s "$d/mesh.json"
test "$(git -C "$zip" rev-parse HEAD)" = 15964ea8f246b6e076ce26b60931ee2e1a9a2385
phase=entry
trap 'rc=$?; if [ "$rc" -ne 0 ]; then printf "RAFT_INDEPENDENT_NATIVE_STAGE phase=%s exit=%s\n" "$phase" "$rc"; fi' EXIT
step(){
  phase="$1"; shift
  if "$@" > "$logs/$phase.log" 2>&1; then
    printf "RAFT_INDEPENDENT_NATIVE_STAGE phase=%s status=success\n" "$phase"
  else
    rc=$?
    python3 - "$logs/$phase.log" "$phase" "$rc" <<'PY'
import collections,json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text(errors="replace")
print("RAFT_INDEPENDENT_NATIVE_STAGE_FAILURE "+json.dumps(dict(phase=sys.argv[2],exit_code=int(sys.argv[3]),log_bytes=p.stat().st_size,
 exception_types=dict(collections.Counter(re.findall(r"\b(?:ValueError|RuntimeError|OSError|KeyError|TypeError|ImportError|ModuleNotFoundError|FileNotFoundError|CalledProcessError|TimeoutError)\b",s))),
 compiler_codes=dict(collections.Counter(re.findall(r"\b(?:CS|NETSDK|NU)[0-9]{4}\b",s)))),sort_keys=True))
PY
    return "$rc"
  fi
}
py(){ label="$1"; shift; step "$label" timeout 1800s python3 -B -m "$@"; }
py native_arrays scripts.gt_write_unity_array_import_contract --original-source "$pristine" --native-stream-source "$src" --manifest "$zip/RAFT_FILE_MANIFEST.tsv" --trace "$d/w1.json" --project "$root" --report "$d/array-contract-safe.json"
py mesh_geometry scripts.gt_verify_original_mesh_export --source "$pristine" --stream-source "$src" --zip2-checkout "$zip" --project "$root" --mesh-trace "$d/mesh.json" --export-trace "$d/w1.json" --report "$d/mesh-geometry-safe.json"
py external_material_links scripts.gt_external_original_texture_links --source "$pristine" --manifest "$zip/RAFT_FILE_MANIFEST.tsv" --project "$root" --trace "$d/w1.json" --report "$d/texture-links-safe.json"
python3 - "$d/texture-links-safe.json" <<'PY'
import json,sys
q=json.load(open(sys.argv[1]))
assert q["authenticated_owner_tables"]==82 and q["original_external_texture_slots"]==416
assert q["exact_cross_owner_source_export_texture_links"]==416
assert q["all_external_links_verified"] is True and q["source_or_exported_assets_modified"] is False
PY
py material_colors scripts.b44_verify_material_colors --source "$pristine" --zip2-manifest "$zip/RAFT_FILE_MANIFEST.tsv" --private-export-trace "$d/w1.json" --project "$root" --out "$d/material-colors-safe.json"
py linear_settings scripts.b04_restore_original_color_settings --original "$src/globalgamemanagers" --project "$root" --apply
py color_gamuts scripts.b11_restore_original_color_gamuts --original "$src/globalgamemanagers" --project "$root" --apply
py engine_sources scripts.w1_full_engine_sources --zip2-checkout "$zip" --destination "$engine"
# Ownership verifier also reads the two pinned Unity Resources owners for fonts.
# Reuse the two already staged overlapping shader owners via the existing authenticated cache.
py engine_builtin_owners scripts.w1_stage_zip2_owners --zip2-checkout "$zip" --destination "$engine"
step engine_db timeout 600s dotnet run --project android-port/Experiments/W1EngineDatabase/W1EngineDatabase.csproj -c Release -- "$d/engine-db.json" "$d/engine-db-safe.json"
py builtin_shaders scripts.restore_builtin_shaders --project "$root" --backup "$d/original-builtin" --engine-source "$engine" --private-export-trace "$d/w1.json" --private-engine-database "$d/engine-db.json" --engine-reader-summary "$d/engine-db-safe.json"
py scene_assets scripts.reembed_scene_bound_assets --project "$root" --apply --backup-dir "$d/original-scene-bound"
step ilspy_install timeout 240s dotnet tool install ilspycmd --version 11.2.0.10050 --tool-path "$d/ilspy"
mkdir "$d/ilspy-src"
step ilspy timeout 360s "$d/ilspy/ilspycmd" -p -lv CSharp9_0 -o "$d/ilspy-src" "$managed/Assembly-CSharp.dll"
py ilspy_empty scripts.recover_empty_ilspy_sources --root "$d/ilspy-src" --assembly "$managed/Assembly-CSharp.dll" --ilspy "$d/ilspy/ilspycmd"
py sdk_manifest scripts.build_sdk_script_manifest --project "$root" --managed "$managed" --out "$root/Assets/Editor/RaftAndroid/sdk-script-manifest.json"
py font_contract scripts.audit_exported_font_materials --project "$root" --manifest "$root/Assets/Editor/RaftAndroid/sdk-script-manifest.json" --require-valid --expected-fonts 13
py gameplay_overlay scripts.overlay_ilspy_gameplay --project "$root" --ilspy "$d/ilspy-src" --report "$d/overlay-report.json" --recover-unqualified-stubs --recover-unlinked-decompiled --apply
py helper_overlay scripts.supplement_ilspy_gameplay --project "$root" --ilspy "$d/ilspy-src" --report "$d/ilspy-supplement.json" --coverage-mode decompiled --min-original-sources 2393 --apply
py render_contracts scripts.audit_render_input_contracts --project "$root"
py fmod_layout scripts.restore_fmod_resource_layout --project "$root" --apply
py tmp_shaders scripts.restore_tmp_shaders --project "$root" --backup "$d/original-tmp"
py postfx_shaders scripts.restore_postfx_shaders --project "$root" --backup "$d/original-postfx"
py postfx_compute scripts.restore_postfx_compute --project "$root" --backup "$d/original-postfx-compute"
py volumetric_shaders scripts.restore_volumetric_shaders --project "$root" --backup "$d/original-volumetric"
py depth_wrapper scripts.w1_build_depth_wrapper --source "$engine/Raft_Data" --out "$d/depth-safe.json" --private-shader "$d/depth.shader"
py depth_install scripts.w1_install_depth_copy --project "$root" --private-shader "$d/depth.shader" --backup "$d/original-depth" --trace "$d/w1.json" --out "$d/depth-install-safe.json"
mkdir "$d/blur"
py blur_host scripts.w5_blur_raster_host --template scripts/w1_depth_raster_vulkan.cpp --output "$d/blur/host.cpp"
step blur_compile g++ -O2 -std=c++17 "$d/blur/host.cpp" -lvulkan -o "$d/blur/host"
export VK_DRIVER_FILES="$(find /usr/share/vulkan/icd.d -maxdepth 1 -name '*lvp*.json' -print -quit)"
test -n "$VK_DRIVER_FILES"
py blur_source scripts.b45_stage_original_blur --source "$engine/Raft_Data" --repo "$GITHUB_WORKSPACE" --runner "$d/blur/host" --private-shader "$d/blur/private.shader" --out "$d/blur/safe.json"
py blur_install scripts.b45_install_original_blur --project "$root" --private-shader "$d/blur/private.shader" --backup "$d/original-blur" --out "$d/blur/install-safe.json"
mkdir "$d/fft-backup"
py fft scripts.gt_stage_indexed_fft_candidate --original-data "$engine/Raft_Data" --project "$d/fft-stage" --install-project "$root" --private-export-trace "$d/w1.json" --backup "$d/fft-backup"
mkdir "$d/spectrum"
py spectrum_packet scripts.b09_stage_original_spectrum --source "$engine/Raft_Data" --repo "$GITHUB_WORKSPACE" --private "$d/spectrum/packet" --out "$d/spectrum/packet.json"
py spectrum_states scripts.gt_spectrum_original_pass_states --source "$engine/Raft_Data" --repo "$GITHUB_WORKSPACE" --private "$d/spectrum/states" --out "$d/spectrum/states.json"
py spectrum_variants scripts.gt_spectrum_original_private_seven_pass_shaderlab --source "$engine/Raft_Data" --repo "$GITHUB_WORKSPACE" --packet "$d/spectrum/packet" --manifest "$d/spectrum/packet.json" --states "$d/spectrum/states" --private-dest "$d/spectrum/variants" --out "$d/spectrum/variants.json" --source-authentic-resource-names
py spectrum_router scripts.gt_spectrum_private_keyword_routed_shaderlab --source "$engine/Raft_Data" --packet-dir "$d/spectrum/packet" --packet-report "$d/spectrum/packet.json" --private-dir "$d/spectrum/variants" --out "$d/spectrum/router.json"
py spectrum_install scripts.gt_install_original_spectrum --project "$root" --private-shader "$d/spectrum/variants/spectrum-keyword-index4-router-private.shader" --source-proof "$d/spectrum/router.json" --backup "$d/original-spectrum" --out "$d/spectrum-install-safe.json" --apply
mkdir "$d/foam"
py foam_packet scripts.b20_private_foam_packet --source "$engine" --repo "$GITHUB_WORKSPACE" --private "$d/foam/packet" --out "$d/foam/packet.json"
py foam_source scripts.t2_foam_private_shaderlab_candidate --source "$engine" --packet "$d/foam/packet" --manifest "$d/foam/packet.json" --private-dest "$d/foam/original.shader" --out "$d/foam/candidate-safe.json"
foam_sha="$(sha256sum "$d/foam/original.shader" | cut -d ' ' -f1)"
py foam_install scripts.t2_foam_private_installer --project "$root" --candidate "$d/foam/original.shader" --backup "$d/original-foam" --source-stage-report "$d/foam/candidate-safe.json" --expected-candidate-sha256 "$foam_sha" --out "$d/foam-install-safe.json"
py render_lifetimes scripts.adapt_android_render_lifetimes --source "$root" --backup "$d/original-render-lifetimes"
py fft_trace scripts.t1_stage_original_fft_dispatch_trace --project "$root" --original-backup "$d/original-render-lifetimes" --managed-original "$d/ilspy-src" --backup "$d/original-fft-trace"
py save_paths scripts.adapt_original_save_paths --project "$root" --backup "$d/original-save-paths" --apply
py offline_startup scripts.adapt_android_offline_startup --project "$root" --backup "$d/original-offline" --apply
py runtime_operations scripts.instrument_android_runtime_operations --project "$root" --backup "$d/original-operations" --manifest config/runtime-operation-traces.json --apply
py mouse_axes scripts.t4_adapt_original_mouse_axes --original-dll "$managed/Assembly-CSharp.dll" --project "$root" --backup "$d/original-mouse-axes" --apply
py mouse_buttons scripts.t4_adapt_original_mouse_buttons_wheel --original-dll "$managed/Assembly-CSharp.dll" --project "$root" --backup "$d/original-mouse-buttons" --apply
mkdir -p "$root/Assets/RaftAndroid/Platform"
for name in AndroidStreamingAssets.cs AndroidExpansionArchiveProbe.cs TouchPointerGesture.cs TouchPointerButtons.cs AndroidTouchPointer.cs AndroidPhysicalMouseCapture.cs PhysicalMouseDeltaAccumulator.cs PhysicalMouseMotionSource.cs AndroidImmersiveSystemBars.cs AndroidSystemBarPolicy.cs AndroidTouchUiPanel.cs LocalProfileStore.cs LocalPlayerIdentity.cs AndroidTestDiagnostics.cs AndroidTouchGamepadOverlay.cs PersistentDiagnosticLog.cs AndroidRuntimeLog.cs T1FftDirectDispatchTrace.cs; do
  cp "android-port/Runtime/Platform/$name" "$root/Assets/RaftAndroid/Platform/"
done
py mesh_cleanup scripts.adapt_editor_mesh_cleanup --project "$root" --backup "$d/original-mesh-collector" --apply
py managed_closure scripts.resolve_managed_closure --managed "$managed" --sdk-manifest "$root/Assets/Editor/RaftAndroid/sdk-script-manifest.json" --out "$d/sdk-dependency-plan.json"
py managed_dlls scripts.stage_raft_managed_dlls --managed "$managed" --project "$root" --report "$d/managed-refs.json" --plan "$d/sdk-dependency-plan.json" --apply
py unity_packages scripts.add_unity_packages --project "$root" --apply
py asmdefs scripts.rename_conflicting_sdk_asmdefs --project "$root" --apply
py url_codecs scripts.adapt_unity_url_codecs --project "$root" --apply
py sdk_isolation scripts.isolate_sdk_source_assemblies --project "$root" --manifest "$root/Assets/Editor/RaftAndroid/sdk-script-manifest.json" --apply --disable-template-compilation
py csharp9 scripts.normalize_csharp_namespaces --root "$root/Assets" --apply --require-clean
py exporter_stubs scripts.repair_assetripper_stub_classnames --assets "$root/Assets" --apply --require-clean --repair-timeline
py case_collisions scripts.repair_asset_case_collisions --project "$root" --apply
py fmod_native scripts.stage_fmod_android_runtime --cipher android-port/Dependencies/fmod-2.02.15-android-arm64.aesgcm --manifest config/fmod-android-runtime.json --project "$root" --apply
mkdir -p "$root/Assets/RaftAndroid/Audio"
cp android-port/Runtime/Audio/*.cs "$root/Assets/RaftAndroid/Audio/"
py original_masterbank scripts.gt_zip2_export_resources --zip2-checkout "$zip" --input-root "$d/audio/Raft_Data" --profile selected --path Raft_Data/StreamingAssets/MasterBank.bank --byte-budget 150000000 --report "$d/bank-source-safe.json"
py original_streaming_assets scripts.stage_original_streaming_assets --repo "$GITHUB_WORKSPACE" --project "$root" --verified-external-master-bank "$d/audio/Raft_Data/StreamingAssets/MasterBank.bank" --report "$d/original-streaming-assets.json" --apply
mkdir -p "$root/Assets/Editor/RaftAndroid"
cp android-port/Editor/*.cs android-port/Recovery/PropertyTextures/*.cs "$root/Assets/Editor/RaftAndroid/"
py runtime_source_parity scripts.t5_validate_runtime_staging_parity --project "$root"
phase=complete
printf 'RAFT_INDEPENDENT_NATIVE_STAGE phase=complete status=success playerBuilt=false\n'
