# مراجعة تحديث بوابة قيم الخامات في حزمة Android — 4 December 2026 (UTC+03)

## Observed progress
WM01 head 65fa54f612bea873f2ce6fc685e58a9fa2b26b24 now implements the saved numeric maps missing in the previous reviewed head. [d_android_native_bundle.py](https://github.com/alwansan/raf/blob/65fa54f612bea873f2ce6fc685e58a9fa2b26b24/tools/white_mesh_batch/d_android_native_bundle.py) normalizes original typed YAML and built binary material separately; requires all color/float/int containers, exact float32/integers, no missing/extra/changed keys. It also canonicalizes ObjectReader/PPtr container entries, rehashes staged assets and their metas after build, and requires exact 134 mips/17476520 bytes. This addresses the previously documented numeric and destination-payload admission boundaries at source level, not actual bundle execution. [47260882137](https://github.com/alwansan/raf/actions/runs/47260882137) additive controls SUCCESS; actual integrated bundle remains manual, no workflow_dispatch observed at this head. Actual private transfer [47258322532/job144791202944](https://github.com/alwansan/raf/actions/runs/47258322532/job/144791202944) in progress at final verifier.

## Local independent checks
Ran Python with exact copied f32, scalar_map and compare_map helpers from tools/gt_distinct_active_rank_recovery/audit.py, plus authored PyYAML6.0.3 resolver fixtures. No Unity, original assets or full producer verifier executed.
- Equal YAML mapping and binary pair schema normalized identically.
- Float32 +0.0 versus -0.0 counted as changed.
- Duplicate key, nonfinite float, bool scalar and out-of-range int32 each rejected.
- Additional lexical boundary: SafeLoader reads "-0.0" as negative float (00000080), "-0" as int 0 (00000000), and "0" as int 0. The producer strict_mapping preserves lexical GUID and typeless-data scalars only, not property numbers. Thus the bit comparison preserves signed zero *after* YAML parsing, not every possible lexical representation. Prior original-source numeric comparison remains required; no claim actual export uses "-0" or has sign loss. If observed, use a narrowly source-authoritative lexical check; never coerce unrelated ints, silently normalize signed zero or bypass exact float32 checks.

All seven local control assertions passed. The remaining material render-state fields (e.g. custom render queue and instancing flags) are outside this numeric saved-property gate; keep that distinction until independently verified. No actual corruption asserted.

## GT
Head a9c29f2a6b2a6947d0e4827cb06a84c61964beb3 adds fixed-bucket field-shape diagnosis and an alternate backend, preserves previous strict field gate. [47261027841/job144800214345](https://github.com/alwansan/raf/actions/runs/47261027841/job/144800214345) in progress at genuine export, plan47261027665 and runner47261027654 PASS. No aliases admitted, no new actual named pointer evidence yet. Previous canonical PPtr scalar width caveat remains relevant if a future shape passes.

No new Android runnable candidate, no duplicate emulator CI, no producer edits, native ARM64, production or XAPK.
