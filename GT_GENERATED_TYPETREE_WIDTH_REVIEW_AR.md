# مراجعة عرض حقول PPtr في البنية المولدة — 4 December 2026 (UTC+03)

## Actual evidence
GT [47257437381/job144788185982](https://github.com/alwansan/raf/actions/runs/47257437381) SUCCESS on 62d1306eb9c18c26fae13eff1426bdb8a9d6544e: 64,643 class114 trace rows, 9/9 source consumer joins, three source providers rehashed, 9/9 exact source MonoBehaviour header m_Script, 9/9 opaque/unreadable custom tree, 0/9 exact named pointers. No source binding or runtime/dispatch claim. [Independent aggregate receipt](qa/evidence/gt_consumer_47257437381.json). Artifact metadata and uploaded digest match; ZIP unopened.

Next GT head 0b1dd8e7f1d2460e43482d3aadb389cca33cd495, generated typetree run [47258876428](https://github.com/alwansan/raf/actions/runs/47258876428) in progress, plan47258876240/runner47258876258 PASS. Positive: exact versioned builtin header substituted into a fresh root, authenticated managed DLLs, full consumption, in-memory raw roundtrip and independent script header plus named field pointer checks; no modification of source. WM01 ad780bf12ef3 activates actual native transfer [47258322532](https://github.com/alwansan/raf/actions/runs/47258322532) in progress, additive47258322452 PASS.

## GT_GENERATED_PPTR_CHILD_WIDTH_CONTRACT
Read pinned scripts/gt_nonfft_generated_scene_typetree.py::field_node. It checks parent type PPtr<ComputeShader>, exact child names/order and leaf status, but does not check child scalar type, byte width, level or alignment flags against the versioned canonical builtin PPtr descriptor. read_roundtrip verifies the same parser and writer reproduce bytes; this is important but an internally reversible wrong layout can also reproduce bytes.

Executed local Python using the copied field_node predicate and struct (authored 12-byte fixture only; not actual UnityPy parsing or producer full module). Assertions passed:
- int32 FileID + int64 PathID descriptor accepted.
- Swapped int64 FileID + int32 PathID descriptor also accepted by the predicate.
- Reversed child names rejected.
- Fixture struct.pack("<qi",1,7) parses as (1,7) under swapped widths and (1,30064771072) under canonical widths; each interpretation roundtrips exactly. A synthetic wrong pointer can therefore look exact under a same-layout roundtrip. No claim the actual generated nodes have this defect or that actual fields have these values.

Recommendation: validate generated PPtr scalar widths/types/levels/alignment using exact versioned builtin m_Script PPtr children (or other authoritative same-version descriptor), with negative swapped-width/type tests; verify all required generated field descriptors before considering exact named pointer admission. Retain raw byte roundtrip, actual header and source digest checks. Distinguish generator failure from genuine opaque source. Existing basename scope caveat remains: independent rerun of the six authored owner-resolution cases in GT_ORIGINAL_CONSUMER_OWNER_SCOPE_REVIEW_AR.md completed successfully in local Python during this checkpoint.

No new Android runnable candidate, production, cross-branch edits, redundant emulator run, native ARM64 or XAPK.
