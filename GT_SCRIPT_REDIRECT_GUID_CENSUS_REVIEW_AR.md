# مراجعة مستقلة — GT script redirect GUID census (4 December 2026, UTC+03)

## Scope and actual observations

Read-only producer source at [GT a433a061a7de](https://github.com/alwansan/raf/tree/a433a061a7debdb594a75c892233a785b87daacb), specifically [destination helper](https://github.com/alwansan/raf/blob/a433a061a7debdb594a75c892233a785b87daacb/scripts/gt_nonfft_script_redirect_destination.py) and its [controls](https://github.com/alwansan/raf/blob/a433a061a7debdb594a75c892233a785b87daacb/tests/test_gt_nonfft_script_redirect_destination.py). The helper is diagnostic only. Its 10 authored controls passed in [47250852697/job144765881505](https://github.com/alwansan/raf/actions/runs/47250852697/job/144765881505).

GT actual [47249807809/job144762344879](https://github.com/alwansan/raf/actions/runs/47249807809/job/144762344879) completed SUCCESS, public aggregate COMPLETE_NONEXPORTABLE_SCRIPT_SOURCE_DIAGNOSTIC: 9 references in 3 consumer scenes, 1 distinct diagnostic exact script metadata, 9 original MonoScript metadata rows diagnostically authenticated, 1 source provider rehashed, 3844 trace rows, 41177 files unchanged; original_script_identity_verified=false, original_monoscript_bytes_authenticated=false (strict admission), full_dependency_closure=false, dispatch_executed=false. Independent PASS logged. Artifact 15800400624, uploaded ZIP digest 7d473de0f812a51f824b45bdce1cd72613d389effd0ed582b1e6cfbca926a35e, not downloaded or opened. No device or Unity evidence.

WM01 [47248292778/job144757103095](https://github.com/alwansan/raf/actions/runs/47248292778/job/144757103095) FAILURE on fe37dd284cd7: 5 original selected graphs and material/shader links exact, 29 nonnull/16 null slots, 12 authenticated source textures, 134 mips / 17476520 bytes, source extent and sampler descriptors exact. Binding staging KeyError, original export unchanged; no Unity or native binding ABA. Producer b76a05441c1e adds same-instance W1/B02 handling and a control omitting the B02 exportable flag; corrected [47250855437](https://github.com/alwansan/raf/actions/runs/47250855437) and unrelated shader identity [47250855676](https://github.com/alwansan/raf/actions/runs/47250855676) in progress at observation. Do not infer actual success.

## GT_REDIRECT_GUID_PREFILTER_NONCANONICAL_SCALAR

The destination candidate helper returns None **before** parsing if the raw bytes do not contain the full target GUID (case-insensitive). The shared strict_yaml parser accepts ordinary double-quoted YAML scalar escapes; its node.value is the decoded scalar, not raw spelling. These contracts are inconsistent: a second semantic GUID can be skipped before the parser sees it, so the diagnostic uniqueness counter can be understated.

Independent local Python/PyYAML 6.0.3 reproduction, authored fixture only; copied the relevant prefilter, strict_yaml scan/compose/walk/safe_load logic, lexical node comparison and uniqueness predicate, not the full producer module:

```python
import yaml
G = "a" * 32
def meta(s):
    return ("fileFormatVersion: 2\nguid: " + s +
            "\nMonoImporter:\n  externalObjects: {}\n").encode()
normal = meta(G)
escaped = meta('"' + r'\x61' + G[1:] + '"')
assert yaml.safe_load(normal)["guid"] == G
assert yaml.safe_load(escaped)["guid"] == G
assert G.encode() in normal.lower()
assert G.encode() not in escaped.lower()
```

The strict parser's alias/tag/root/depth/duplicate-key constraints all passed for both test documents; the copied diagnostic returned source_script_candidate for canonical and None for escaped. With two separate authored .cs/.meta pairs, observed candidate count 1, semantic matching GUID count 2, unique_source_script_candidate predicate true. No claim that AssetRipper emits escaped GUIDs, that Unity accepts these noncanonical GUID spellings, or that any actual original project contains such a duplicate. No original identity/runtime bypass asserted; current diagnostic never admits production.

## Recommended bounded correction

Parse or validate canonical root GUID spelling for **every** snapshotted Assets .meta, before using any target substring fast path. If allowing YAML scalar spelling variants, compare decoded root scalar for every file and count all matching and case-variant candidates; for unparseable/ambiguous metadata fail closed for uniqueness (or explicitly mark census incomplete). If only canonical Unity GUID syntax is admissible, require that grammar on all scanned metadata and do not silently skip invalid/noncanonical files. Keep size/hash/path, importer and signed ID checks, unchanged snapshot recheck, no production admission. Add authored tests for escaped duplicate, folded/quoted representation, and malformed unrelated metadata; retain existing controls. Do not rerun full export solely to prove this authored counterexample. No GT or WM01 writes from the lab, no new CI required for this source review, no XAPK/native ARM64.
