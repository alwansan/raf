"""GT G6: finish the original Light hierarchy source cohort, levels 6-39."""
import argparse
from collections import Counter
import contextlib
import json
import os
from pathlib import Path
import tempfile

from tools.gt_original_light_hierarchy.audit import classify
from tools.gt_remaining_light_hierarchy.audit import assessment
from tools.gt_remaining_scene_lighting.audit import PIN, load_pins, safe, verified_scene

EXPECTED = {
    6: {"kind":"plain","bytes":2470032,"sha256":"fcafc8d31a023b539076bd64c08089a4d1b4d475fdf46b7aa20c76141c7b76c9","git_object":"2077e6084a784606a36630694b25191571443d6c","lights":7},
    8: {"kind":"plain","bytes":3432968,"sha256":"1e20c7c3508f03f3736c2b685e51359d7ef4ef59144bce695d7654c7ef8882ae","git_object":"a52d2085d59a937bdfeb6ca18506e829a3179176","lights":1},
    9: {"kind":"plain","bytes":4370048,"sha256":"2d53731b5645722d985b3108e6714f5f56b65c2fddb4de33730fdbdd98cea46f","git_object":"a1579c5cc601c263f73611d05960c1ebab35fbf7","lights":1},
    10: {"kind":"plain","bytes":4915736,"sha256":"2f058038da957e7ccd120767c6431b05331da694a1328d760ff5c60e52e6522b","git_object":"a6d98f7f7ed213f140edfcd14575a7d80d4cba83","lights":1},
    12: {"kind":"plain","bytes":6408532,"sha256":"99529b95eb7231351604790f6c280bd48814c1b55d932d5ea77d33fe379f9542","git_object":"debdbd0177738ca7a0377dbbf3ba148a4760e3e7","lights":1},
    25: {"kind":"plain","bytes":8507616,"sha256":"a1f194f103818a855ceabf317e333081517e3c6ad2b2e6b1611af2d69453dd31","git_object":"44585cde1ebe61d24f3222a317fcda8fe467b569","lights":1},
    26: {"kind":"plain","bytes":1153248,"sha256":"e6b40ae4a8f86cbcef553230bd25e40b589e5b885adb49bf18644f37091f76cd","git_object":"3071a3dbe60aea27b276cd8a4f5f3b5faf2c304b","lights":1},
    27: {"kind":"plain","bytes":1306904,"sha256":"5e12b60b087367f3aa19ad66a906385bf4b592867bb7e7721e53997c847815be","git_object":"e452b6ece8d34fe82fe4533b56710b7f72330ee5","lights":1},
    28: {"kind":"plain","bytes":994008,"sha256":"033ca631126eb09672d722deac7e2ce78f406c14bd131c6c886e99325d2f8fbe","git_object":"c15f0269a74139271c5ebd830501bfb11b2afa1a","lights":1},
    31: {"kind":"plain","bytes":2428320,"sha256":"240fa2926afce581b03ae85cc09601c6ad8aec6aad9e2666253cb98bae3dfe2e","git_object":"92884377e1ac4dc5a5100840ad32069a1320f047","lights":1},
    32: {"kind":"plain","bytes":1317544,"sha256":"c527c55f9ee411b9db8d36cb4ab5d0b7f2e82a5f8c99388a1ef8b11307ea8da6","git_object":"2fad8fa6ff3cd1ba6fa0f226749d0e7a1476e566","lights":1},
    33: {"kind":"plain","bytes":2507592,"sha256":"859a97705cb0570fcd8d4bd894c5b87e6b4c4f8e1e92752a16a43a7518b8126c","git_object":"cdecb01d905be51a4662db92edc9a9516fa2dc20","lights":1},
    34: {"kind":"split","bytes":52351536,"sha256":"6ebcf37fe3d2c07305d1b8091b0284c213537e860e0ff068d9d8ea0692c749d4","git_object":"61d83f7e1e438b12f840bfd9d9761ab406d51d23","parts":[{"name":"part-00000","bytes":47185920,"blob":"17daf947bdbafee3a7154c9f03762bfd58bd1c1d"},{"name":"part-00001","bytes":5165616,"blob":"5c19a82c92982621c2c59f5bc202f5175d5c65b5"}],"lights":11},
    37: {"kind":"plain","bytes":293840,"sha256":"6b6276d92ef94d7729239c730525721e392e551c0d23a40cdb3b103e2cf3e1a6","git_object":"95054d2b997614cd42bbb622626e74f65991a74c","lights":1},
    39: {"kind":"plain","bytes":202252,"sha256":"8be4fd42f444ab37c58a4eef9ddb7e196bfde7ad186d9edf5cd2d9d4b2e0cf07","git_object":"88f2030a20371db3aabe6eeaeaacdc0d7eba4776","lights":1},
}


def selected_rows(rows):
    selected = [r for r in rows if r.get("level") in EXPECTED]
    if [r["level"] for r in selected] != list(EXPECTED):
        raise ValueError("cohort_population")
    for row in selected:
        expected = {"level": row["level"], **{k: v for k, v in EXPECTED[row["level"]].items() if k != "lights"}}
        if row != expected:
            raise ValueError("cohort_pin")
    if sum(r["bytes"] for r in selected) != 92660176:
        raise ValueError("cohort_byte_budget")
    return selected


def run(source, pins, output):
    import UnityPy
    source = safe(source, True)
    rows = selected_rows(load_pins(pins, source))
    out = {"source_commit": PIN, "unitypy_version": getattr(UnityPy, "__version__", "unknown"),
           "scope": "15 remaining light-bearing scenes in levels6..39 only", "levels": {},
           "source_export_mapping_proven": False, "runtime_active_hierarchy_observed": False,
           "runtime_world_transform_observed": False, "device_pixels_proven": False,
           "original_assets_modified": False, "original_assets_published": False,
           "Unity_import_verified": False, "XAPK": False}
    total = Counter()
    with tempfile.TemporaryDirectory(prefix="gt-final-light-cohort-") as td, open(os.devnull, "w") as quiet:
        for row in rows:
            n = row["level"]
            item = {"bytes": row["bytes"], "sha256": row["sha256"],
                    "expected_lights": EXPECTED[n]["lights"], "source_verified": False,
                    "status": "SOURCE_NOT_ADMITTED"}
            try:
                with verified_scene(source, row, Path(td)) as path:
                    item["source_verified"] = True
                    item["status"] = "READER_INCONCLUSIVE"
                    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                        env = UnityPy.load(str(path))
                        result = classify(list(env.file.objects.values()))
                        del env
                    item.update(result)
                    item["status"] = assessment(result, EXPECTED[n]["lights"])
                    total.update(result["counts"])
            except Exception:
                # Fixed status only; never disclose exception text or source object identity.
                pass
            out["levels"][str(n)] = item
    out["aggregate_observed_counts"] = dict(sorted(total.items()))
    passed = [v for v in out["levels"].values() if v["status"] == "PASS_COMPLETE_SOURCE_HIERARCHY"]
    out["source_verified_scenes"] = sum(x["source_verified"] for x in out["levels"].values())
    out["complete_scenes"] = len(passed)
    out["admitted_source_lights"] = sum(x["expected_lights"] for x in passed)
    out["status"] = "PASS_SELECTED_SOURCE_HIERARCHIES" if len(passed) == len(EXPECTED) else "PARTIAL_INCONCLUSIVE"
    output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print("GT_FINAL_LIGHT_HIERARCHY " + json.dumps(out, sort_keys=True, separators=(",", ":")))
    return 0 if len(passed) == len(EXPECTED) else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--pins", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    raise SystemExit(run(a.source, a.pins, a.output))
