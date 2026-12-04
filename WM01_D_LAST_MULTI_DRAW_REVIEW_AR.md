# مراجعة مستقلة لقبول الرسم متعدد المواد — 4 December 2026 (UTC+03)

## Evidence and scope
Read-only producer 83ae3df2650504a1e60ec853062a88b44ac63f91. The prerequisite [47253455354/job144774745396](https://github.com/alwansan/raf/actions/runs/47253455354/job/144774745396) succeeded: 196 authenticated embedded database records, both original Shader48 source objects authenticated, 2 exact database parsed-key plus engine pointer matches. Both canonical object checks remain unproved; no equivalence of original or Android engine program. Independent public aggregate and artifact metadata/upload digest reconciliation in [receipt](qa/evidence/wm01_engine_database_47253455354.json).

The final multi draw is authored and its prerequisite now satisfied. Its workflow is workflow_dispatch only; no final draw run found among push runs for 83ae3df26505. This lab's connector has no dispatch action; no change to producer branch. Native binding 47253455401 remains in progress at observation. GT engine resolution 47255045919 in progress.

## Independent acceptance boundary: WM01_D_MULTI_DELTA_NOT_COLOR_RECOVERY
Pinned [d_last_multi_draw.py](https://github.com/alwansan/raf/blob/83ae3df2650504a1e60ec853062a88b44ac63f91/tools/white_mesh_batch/d_last_multi_draw.py) verifies the whole renderer, not isolated submesh pixels. Its final predicate requires a nonempty delta list: view A and B each contribute, shader_changed_pixels > 0 and B error_magenta_like == 0 in that view. Chromatic increases are separately counted, not required for diagnostic PASS. Another view may have magenta-like pixels even if a clean changed view passes. This is compatible with a narrowly labelled diagnostic-delta result, not with an unqualified restored-color or globally error-free result.

Executed four authored synthetic aggregate controls in JavaScript, replicating the Python final view predicates only (not Unity, Python module, source pixels or full verifier). Results:
| Control | Diagnostic PASS | Changed views | Chromatic increase views | All B magenta-like count |
|---|---|---:|---:|---:|
| Changed without chromatic increase | true | 1 | 0 | 0 |
| One clean changed view, another magenta | true | 1 | 1 | 4 |
| No visible delta | false | 0 | 0 | 0 |
| Clean chromatic increase | true | 1 | 1 | 0 |

All four assertions passed. The authored fixtures supply exact clear/repeat/A2 flags. No actual bad frame alleged. Recommendation: retain the existing diagnostic PASS if intended, but separately report an all-views magenta count and require an observed chromatic increase and zero B magenta-like pixels across all admitted views before claiming the fifth material color recovery. Keep raw original evidence private, do not change prior successful draw gates and do not infer PC/Android/game parity.

Positive source review: the new C# MeshExact independently checks all six imported submesh descriptor fields, vertex/index buffer hashes, and mesh layout. This addresses the earlier imported descriptor audit point for this new case only; actual execution still required. No native clone binding in this draw (PNG path). No submesh-only attribution, producer writes, native ARM64, game/XAPK or additional equivalent emulator CI.
