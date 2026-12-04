# WM01 D binding retry — independent read-only source audit (4 December 2026 UTC+03)

## Actual new public evidence
- [47250855437/job144765891141](https://github.com/alwansan/raf/actions/runs/47250855437/job/144765891141) FAILURE, producer b76a05441c1e. Official WM01_D_NATIVE_BINDING_STAGE aggregate: exact selected Material/Shader trace6/6, Texture2D trace12/12, source12/134 mips/17476520 compressed bytes and4 providers, exact sampler/extent; phase=binding_material_stage, ValueError/private_failure, original export unchanged. The earlier B02 KeyError no longer prevents this stage. No Unity native material A/B/A or fresh Android bundle completed in this run. Artifact15802617166 uploaded digest c599b30ff8dd9a82104b364ca44a4fb21056d9a7971473de0eb6477a439daf88, ZIP not opened.
- [47250855676/job144765892814](https://github.com/alwansan/raf/actions/runs/47250855676/job/144765892814) SUCCESS, producer b76a05441c1e. Two exact original material-to-shader traces, both engine redirects; both original serialized-game-owner Shader objects authenticated. One canonical provider staged936628 bytes, both canonical_shader_object_unproved; no canonical object, exact pointer, parsed identity, original program equivalence, Android engine program or full unrelated closure proof. Source/export inventory exact. Artifact15801716248 uploaded digest c3569ccefe68cca29b5748eadf674c6d88defa19baff7250989b1b31c2367f1d, ZIP not opened. Treat success as diagnostic classification, not closure.
- [47252062416](https://github.com/alwansan/raf/actions/runs/47252062416) SUCCESS at workflow level: synthetic native transfer contract, no real installation. Case0 visibility [47249686160](https://github.com/alwansan/raf/actions/runs/47249686160) in progress when inspected. GT [47252372138](https://github.com/alwansan/raf/actions/runs/47252372138) in progress on da2d33168cad, CPU only.

## WM01_D_BINDING_HEADER_NEWLINE_CONTRACT
At pinned producer [b76a05441c1e](https://github.com/alwansan/raf/tree/b76a05441c1e02291c15e8e4d4f9f9cb5553e206):
- d_native_binding.stage sets binding_material_stage immediately before per-material clones.material_body(data). The helper in tools/gt_distinct_rank_native_clones/audit.py decodes UTF-8-SIG, finds header with r"(?m)^---[^\\n]*$", and checks fanout.HEAD.fullmatch. HEAD permits spaces and tabs before end-of-string but not a CR.
- tools/gt_shader_fanout/audit.py scan normalizes CRLF before matching material headers; scripts/verify_exported_material_texture_links.py _read_text also normalizes CRLF. Thus the earlier accepted material fanout and the binding header parser have different lexical acceptance.
- Executed local Python with the copied header expressions on an authored one-document Material fixture, not the full producer module or original project. LF: binding header true, normalized fanout header true. CRLF: binding header false, normalized fanout header true. Assertions PASS. This demonstrates a parser contract difference; no claim the actual source had CRLF or that selected_material_storage caused the current failure.

Reproduction:
```python
import re
HEAD = re.compile(r"---[ \t]+!u!([0-9]{1,10})[ \t]+&(-?[0-9]{1,19})(?:[ \t]+(stripped))?[ \t]*\Z")
raw = b"--- !u!21 &2100000\nMaterial:\n  m_Name: authored\n"
def ok(raw, normalize):
    s = raw.decode("utf-8-sig")
    if normalize: s = s.replace("\r\n", "\n")
    heads = list(re.finditer(r"(?m)^---[^\n]*$", s))
    assert len(heads) == 1
    return bool(HEAD.fullmatch(heads[0].group()))
assert ok(raw, False) and ok(raw, True)
crlf = raw.replace(b"\n", b"\r\n")
assert not ok(crlf, False) and ok(crlf, True)
```

## Next narrow diagnostic
Current public error is masked by fixed SAFE filtering. Preserve private logs and do not print exception messages/identifiers. Add fixed pre/post checkpoints for header/body parse, identity, old.material_slots, original join, UV encoding, patch/inverse, blob staging and the accepted material count; add coarse LF/CRLF/mixed header classification. First verify the cause in actual authorized source. If CRLF is confirmed, normalize only a parse-view or use a CRLF-aware header match; patch raw bytes and require byte-exact inverse/unchanged nonpointer lines and strict PPtr, UV, shader and source joins. Add LF/CRLF regression and reject mixed or ambiguous headers unless explicitly supported. Do not weaken guards or rerun prior successful mip readbacks just for this fixture.

For engine redirect diagnostic, split canonical lookup miss, wrong object class, parse shape failure and exact pointer mismatch into safe categories before new attribution; do not substitute by shader name or declare Android equivalence. Existing source can fail within a broad exception without distinguishing these cases.

No producer edits, actual native ARM64, original runnable Android candidate or XAPK. No redundant emulator run requested.