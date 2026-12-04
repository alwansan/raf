# مراجعة نطاق هوية مزود مشهد ComputeShader — 4 December 2026 (UTC+03)

## Producer checkpoint
GT head 62d1306eb9c18c26fae13eff1426bdb8a9d6544e: [47257437381/job144788185982](https://github.com/alwansan/raf/actions/runs/47257437381/job/144788185982) in progress at genuine export; source-level audit only. Plan 47257437258 and runner 47257437281 completed success. WM01 head 8db8986a0e1f additive 47257134139 success; manual final multi draw and transfer have no observed workflow_dispatch runs at checked heads 83ae3df26505 and 8db8986a0e1f.

## GT_CONSUMER_EXTERNAL_BASENAME_SCOPE
Read pinned [gt_nonfft_original_scene_consumer.py](https://github.com/alwansan/raf/blob/62d1306eb9c18c26fae13eff1426bdb8a9d6544e/scripts/gt_nonfft_original_scene_consumer.py) and its tests. Positive: exact scene GUID/localID/export type/class/collection join, same original pathID, original provider SHA rehash, script header and full named typetree PPtr check, no guessed offsets; missing/opaque/mismatch partitioned. The report deliberately leaves original_resource_bindings_verified false.

The owner helper maps only the basename to a unique manifest entry; resolve additionally requires a unique matching external list entry. Directory/archive qualifiers and other serialized external identity fields are not checked. This is a basename-resolved candidate, not independent proof of equivalence of an arbitrary qualified external path to that original provider.

Executed local Python six authored fixtures on copied owner, ptr, resolve, field_kind functions from the pinned source; not the full producer module, UnityPy actual source, exporter or device. Each fixture has a script PPtr FileID1/PathID4 and field FileID2/PathID5, with three synthetic known paths Raft_Data/level1, Raft_Data/sharedassets1.assets, Raft_Data/resources.assets. Expected original script and target are latter two paths and respective pathIDs.

| External label form | Actual result |
|---|---|
| bare basename | exact_named_pointer |
| archive:/basename | exact_named_pointer |
| archive:/other_bundle/basename | exact_named_pointer |
| /other_build/basename | exact_named_pointer |
| extra manifest entry with duplicate target basename | field_target_mismatch |
| extra external entry with duplicate target basename | field_target_mismatch |

All six assertions passed. No claim actual original labels are foreign, or that any such archive qualifier is invalid in actual Unity serialization. This is a precise scope limitation, not a reason to reject authenticated source SHA or all prior evidence. Do not treat the hypothetical path forms as actual original data.

Recommendation: inspect private actual external path grammar and external identity metadata (GUID/type where meaningful), publish counts of bare/archive/other-qualified labels and ambiguous/conflicting cases only; independently corroborate the exact UnityPy/serialized owner resolution before elevating original resource binding or destination runtime identity. Retain unique basename checks and fail closed for unproved qualifiers, rather than inventing path normalization. If actual scene tree is opaque, report opacity without guessing offsets.

No new producer writes, duplicate emulator CI, native ARM64, production or XAPK.