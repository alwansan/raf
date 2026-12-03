"""Authenticate the nine original compute names; write private static managed query only."""
import argparse
import json
from pathlib import Path
from scripts.gt_compute_same_export_identity import source_names, OWNERS, PINS, FFT, fingerprint
from scripts.gt_zip2_payloads import safe
DLL_PIN = (3211776, "0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e")

def query(names):
    if set(names) != set(PINS):
        raise ValueError("population")
    if any(type(n) is not str or not 0 < len(n) <= 256 or any(c in n for c in ("\0", "\r", "\n")) for n in names.values()):
        raise ValueError("name_shape")
    return {"fft_name": names[FFT], "nonfft_names": [names[k] for k in sorted(PINS) if k != FFT]}

def main():
    p = argparse.ArgumentParser()
    for name in ("root", "dll", "receipt", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    try:
        safe(a.output)
        if a.output.exists() or a.output.is_relative_to(a.root) or fingerprint(a.dll) != DLL_PIN:
            raise ValueError("input")
        prior = json.loads(a.receipt.read_text())
        if prior["actual_run"] != 47120061858 or prior["conclusion"] != "success" or not prior["aggregate"]["historical_same_assembly_field_evidence_joined"]:
            raise ValueError("prior")
        names = source_names(a.root)
        q = query(names)
        if fingerprint(a.dll) != DLL_PIN or any(fingerprint(a.root / n) != v for n, v in OWNERS.items()):
            raise ValueError("rehash")
        with a.output.open("x", encoding="utf-8") as f:
            json.dump(q, f)
        print("GT_COMPUTE_MANAGED_SOURCE_PASS objects=9 nonfft=8 owners=3 dll=1", flush=True)
    except Exception:
        print("GT_COMPUTE_MANAGED_SOURCE_INCONCLUSIVE", flush=True)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
