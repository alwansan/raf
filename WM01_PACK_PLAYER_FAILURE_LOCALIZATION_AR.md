# WM01: integrated bundle and authored player failure localization — 4 December 2026 (UTC+03)

## Actual observations
[47263152649/job144807326733](https://github.com/alwansan/raf/actions/runs/47263152649) FAILURE on 653f62435ad4ab4e32f95e24960d48523625e9c8. Fresh same-job native transfer PASS, 12 assets,29 pointer changes, exact rollback. Integrated stage PREPARED (5 materials/12 textures/1 shader); Unity editor exit0, shader error0, built bundle 5232493 bytes, all33 exact serialized vertex/fragment routes (8,13,8,4), shader observation PASS. Integrated verifier INCONCLUSIVE at android_pack_shader_routes with ValueError/android_pack_bundle_container. Texture payload and material numeric/pointer checks not reached. This is not an integrated restoration PASS.

[47266973764/job144819906440](https://github.com/alwansan/raf/actions/runs/47266973764) FAILURE on 5bb25a66ca31f32e211273a561b252aedf1c68b9. Safe diagnostics: wrapper guard exact, editor child exit1, method not entered, no APK or build receipt, six compiler locations, CS0103/CS1069. No emulator run. [Independent receipt](qa/evidence/wm01_pack_player_failure_47263152649_47266973764.json): aggregate checks and both artifact metadata/upload digest agreement PASS, ZIPs unopened.

## WM01_PLAYER_BUILTIN_MODULES
Mapped every actual compiler location to the pinned Wm01AndroidNativeRuntime.cs (1-based line and column):
- 62:69,72:94,91:74,131:112 -> JsonUtility (CS0103).
- 86:4 -> AssetBundle (CS1069);96:33 -> AssetBundle (CS0103).
The preflight workflow stages Packages/manifest.json with empty dependencies. Unity's 2021.3 manual (https://docs.unity3d.com/2021.3/Documentation/Manual/pack-build.html) lists built-in com.unity.modules.jsonserialize and com.unity.modules.assetbundle. This is a strong source-correlated missing module hypothesis, not a confirmed fix. Recommend explicit built-in dependency declarations at version 1.0.0 in authored player manifest, then compile-only preflight before costly IL2CPP/emulator. Preserve real build method, exact ABI and runtime gates. No reason to change architecture based on these compiler locations.

## WM01_PACK_CONTAINER_FAILURE_PARTITION
The current container_reader and verify combine nonempty string key, casefold duplicate, canonical ObjectReader, required exact address set, and expected class checks under android_pack_bundle_container. Actual safe aggregate cannot distinguish these. UnityPy upstream master ContainerHelper returns a list-backed multidict with PPtr entries; this is not a pinned 1.23.0 implementation proof (tag lookup unsuccessful). Existing authored preflight does not contain a built Android bundle fixture. No evidence that a particular required address is absent or any raw texture was altered.

Recommendation: add safe fixed counters for raw entry count, duplicate normalized key, null/unresolved wrapper, reader table identity, expected addresses missing, expected class mismatches, unrelated entries, unique exact address/reader identity. Compare expected vs actual by committed exact addresses only, not basename or fuzzy name fallback. Read the actual pinned reader version and raw AssetBundle m_Container in the same private bundle; report only bounded counts. Do not weaken admission or repeat successful GPU draws solely to discover container reason. If possible, first exercise a tiny authored multiasset bundle on the same Unity/UnityPy toolchain to validate the adapter before the full original transfer. No private original names, IDs, raw bundle or logs in artifacts.

GT head 9bf54948416153a26ab5cfb29ad2b0c33e506300: [47267130439](https://github.com/alwansan/raf/actions/runs/47267130439) full AssetsTools layout read in progress; plan47267130279/runner47267130345 PASS. Preserve prior strict complete consumption/byte roundtrip and managed type identity requirements.

No producer edits, no runnable admitted original candidate, no duplicate emulator CI, native ARM64, production or XAPK.
