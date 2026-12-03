"""Correlate the newly observed opaque ComputeShader candidate to historical pinned FFT evidence.
Read only the authenticated MonoBehaviour subset; never publish private names or paths.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
from scripts.gt_compute_consumer_pptr import (
    OWNERS, PINS, FFT, PHASES, file_targets, raw_patterns, classify_object, fingerprint
)
from scripts.gt_zip2_payloads import safe

SCRIPT_OWNER = "globalgamemanagers.assets"
SCRIPT_PIN = (758412, "b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28")
DLL_PIN = (3211776, "0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e")
COMPONENT_SHA = "de71d828e84ce3960008a31cf82f0e0253bad89600f81a1ec9670d619eab7245"
SCRIPT_SHA = "a0ae3f9edfd39bfc4a4df2af896d40ffb4fa0e81963f06c2ee0589e0bf2ad979"
CLASS_SHA = "cb4d4c048bb81a9c6260539769f50e73b91b44ae5d6ccc048038d342154ed687"
EXPECTED = [0, 0, 9260, 1, 0, 0, 0]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def tail_matches(raw, path_id):
    if type(raw) is not bytes or len(raw) != 272:
        return False
    p = struct.pack("<iq", 0, path_id)
    return raw[256:260] == struct.pack("<i", 1) and raw[260:] == p and raw.find(p) == 260


def script_pointer(tree, externals):
    if not isinstance(tree, dict):
        return False
    p = tree.get("m_Script")
    if (not isinstance(p, dict) or set(p) != {"m_FileID", "m_PathID"} or
            type(p["m_FileID"]) is not int or type(p["m_PathID"]) is not int or
            p["m_FileID"] != 1 or p["m_PathID"] != 2305 or not externals):
        return False
    # Only historical external owner; reject archives, alternative paths, duplicates.
    return externals[0] == SCRIPT_OWNER and externals.count(SCRIPT_OWNER) == 1


def class_identity(tree):
    if not isinstance(tree, dict):
        return False
    name, ns, asm = (tree.get(k) for k in ("m_ClassName", "m_Namespace", "m_AssemblyName"))
    return (type(name) is str and 0 < len(name) <= 256 and type(ns) is str and
            len(ns) <= 512 and asm in ("Assembly-CSharp", "Assembly-CSharp.dll") and
            digest((ns + "." + name).encode("utf-8")) == CLASS_SHA)


def historical_receipt(r):
    q = r["receipt"]
    return (r["run"] == 46200489786 and r["conclusion"] == "success" and
            q["assembly_sha256"] == DLL_PIN[1] and q["component_type_identity_sha256"] == CLASS_SHA and
            q["original_component_array_field_type_matched"] is True and
            q["structural_component_to_caller_path_observed"] is True and
            q["asset_argument_dataflow_verified"] is False)


def report(root, prior, historical):
    import UnityPy
    dll = root / "Managed" / "Assembly-CSharp.dll"
    pins = {root / name: pin for name, pin in OWNERS.items()}
    pins[root / SCRIPT_OWNER] = SCRIPT_PIN
    pins[dll] = DLL_PIN
    if any(fingerprint(p) != pin for p, pin in pins.items()):
        raise ValueError("source_digest")
    if (prior["actual_run"] != 47117005459 or prior["conclusion"] != "success" or
            prior["aggregate"]["monobehaviour_phase_counts"] != EXPECTED or
            not historical_receipt(historical)):
        raise ValueError("prior_contract")
    phases = Counter()
    opaque = []
    for owner in OWNERS:
        env = UnityPy.load(str(root / owner))
        f = env.file
        ext = [getattr(e, "path", None) for e in f.externals]
        mapping = file_targets(owner, ext)
        patterns = raw_patterns(mapping)
        for obj in f.objects.values():
            if obj.type.name != "MonoBehaviour":
                continue
            if phases.total() >= 100000:
                raise ValueError("object_bound")
            cat, _ = classify_object(obj, mapping, patterns)
            phases[cat] += 1
            if cat == "tree_unreadable":
                if opaque:
                    raise ValueError("multiple_opaque")
                raw = obj.get_raw_data()
                exact = owner == FFT[0] and int(obj.path_id) == 23172 and digest(raw) == COMPONENT_SHA
                tail = tail_matches(raw, FFT[1]) if exact else False
                try:
                    script = script_pointer(obj.read_typetree(check_read=False), ext) if exact else False
                except Exception:
                    script = False
                opaque.append((exact, tail, script))
        if owner == FFT[0]:
            obj = f.objects.get(FFT[1])
            if obj is None or obj.type.name != "ComputeShader" or digest(obj.get_raw_data()) != PINS[FFT][0]:
                raise ValueError("fft_object_digest")
        del env
    if [phases[k] for k in PHASES] != EXPECTED or len(opaque) != 1:
        raise ValueError("prior_partition_drift")
    exact, tail, pointer = opaque[0]
    env = UnityPy.load(str(root / SCRIPT_OWNER))
    script = env.file.objects.get(2305)
    script_digest = script is not None and script.type.name == "MonoScript" and digest(script.get_raw_data()) == SCRIPT_SHA
    metadata = class_identity(script.read_typetree()) if script_digest else False
    if any(fingerprint(p) != pin for p, pin in pins.items()):
        raise ValueError("source_rehash")
    return {"status": "COMPLETE_OPAQUE_COMPUTE_CANDIDATE_CORRELATION",
            "source_files": 5, "source_bytes": sum(v[0] for v in pins.values()),
            "monobehaviour_phase_counts": EXPECTED, "opaque_candidates": 1,
            "exact_historical_fft_component": exact, "raw_one_item_tail_shape": tail,
            "partial_head_exact_script_pointer": pointer, "exact_monoscript_object": script_digest,
            "exact_managed_class_metadata": metadata,
            "historical_same_assembly_field_evidence_joined": exact and tail and pointer and script_digest and metadata,
            "source_rehash_verified": True, "parsed_compute_pointer_verified": False,
            "current_managed_field_redecoded": False, "consumer_export_pointer_verified": False,
            "full_dependency_closure": False, "kernel_runtime_indices_verified": False,
            "migration_authorized": False, "production": False, "unity": False, "device": False, "XAPK": False}


def main():
    p = argparse.ArgumentParser()
    for name in ("root", "prior", "historical", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    try:
        safe(a.output)
        if a.output.exists() or a.output.is_relative_to(a.root):
            raise ValueError("output_scope")
        r = report(a.root, json.loads(a.prior.read_text()), json.loads(a.historical.read_text()))
        with a.output.open("x", encoding="utf-8") as f:
            json.dump(r, f, sort_keys=True)
            f.write("\n")
        print("GT_COMPUTE_OPAQUE_CORRELATION " + json.dumps(r, sort_keys=True), flush=True)
    except Exception:
        print("GT_COMPUTE_OPAQUE_CORRELATION_INCONCLUSIVE", flush=True)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
