# GT: مراجعة استهلاك البنية المولدة — 4 December 2026 (UTC+03)

## Actual evidence
[47263315591/job144807851279](https://github.com/alwansan/raf/actions/runs/47263315591) SUCCESS diagnostic on c779593766b8417974c1455639ef07838a448a46. Native and independent bounded reader each classify 9/9 rows at consumption, zero exact rows, native consumption exception9 and bounded exception0. 151 managed and3 scene providers rehashed; original resource binding/dispatch still false. [Independent receipt](qa/evidence/gt_read_phases_47263315591.json): aggregate checks and artifact15807149097 metadata/upload digest equality passed, ZIP not opened. GT plan47263315281/runner47263315324 PASS.

WM01 653f62435ad4ab4e32f95e24960d48523625e9c8 recorded actual transfer and activated [47263152649/job144807326733](https://github.com/alwansan/raf/actions/runs/47263152649) integrated Android bundle, in progress at exact D large-scene/fanout and shader ABA when inspected. Preflight47263152728 14 authored controls PASS and additive47263152719 PASS. No new bundle admitted yet.

## GT_BOUNDED_CONSUMPTION_REMAINDER_DIAGNOSTIC
Reviewed pinned scripts/gt_nonfft_generated_scene_read_phases.py. Positive: exact pointer scalar type/level/alignment gate now rejects swapped int32/int64 and noncanonical alias, strict bounded independent reader and separate read/write/consumption phases. This addresses previous reviews at source level. Exact pointer shape is still not an actual named pointer admission.

Cursor.take bounds every read to remaining raw bytes, and bounded_read returns tree,c.pos==len(raw). Since all nine bounded rows reach consumption without exception, they underconsume the original object bytes. No exact remaining count, shape, or byte values are reported. Native exception classifier does not retain the two extent numbers; native mismatch direction and magnitude remain unreported. A common layout omission is plausible, but exact cause is not proved.

Executed five independent authored JS controls modelling the final extent predicate and a proposed residual classifier, not the actual Cursor or UnityPy. Exact 4/4 bytes accepts. Four underconsumption cases (1 zero byte,4 zero bytes,4 mixed bytes,16 mixed bytes) all return false under current predicate; residual length and zero-only classification distinguish them. All assertions passed. This does not mean any actual tail is zero/padding or a missing pointer.

Recommendation: add bounded safe histograms of consumed versus raw extent, remaining length, all-zero/nonzero residual counts; compare native reported extent with bounded extent on each row before aggregating. Compare canonical generated custom-field order/types/flags between authenticated backends, including prior inherited fields; never infer unknown field identity from length or search raw byte offsets. Treat zero tail as diagnostic only, never permit padding to make roundtrip pass. Preserve exact complete read, raw-byte roundtrip, canonical PPtr and exact source target gates. Do not repeat the same full export merely for unchanged boolean classification.

No producer modifications, redundant emulator CI, original runnable Android candidate, native ARM64, production or XAPK.
