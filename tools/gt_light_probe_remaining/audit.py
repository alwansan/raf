"""Complete the remaining 42 serialized owners for the four lighting resource classes.
Do not rerun the accepted forty scene owners. No raw source assets/values/IDs leave CI.
"""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_light_probe_source import audit as scene_probe
from scripts.w1_stage_zip2_owners import stage, fingerprint, safe

a, r, c, scene = scene_probe.a, scene_probe.r, scene_probe.c, scene_probe.scene
PRIOR = Path("clients/GT/sessions/20261202-light-probe-source/actual-46901716534.json")
PRIOR_BLOB = "8f5bcf95a114a14066e030624d5b217852b220f9"
TOTAL = 586357383
PASS = "OBSERVED_ALL_82_SCOPED_LIGHT_PROBE_OWNERS"


def validate_prior(q):
    x = q["observed"]
    a.require(q["run"] == 46901716534 and x["status"] == scene_probe.PASS
              and x["source_commit"] == scene.PIN
              and x["observed_scenes"] == x["source_verified_scenes"] == x["source_unchanged_scenes"] == 40
              and x["counts"] == {"settings_headers": 40, "settings_decoded": 40}
              and x["field_states"] == {"m_LightProbes": {"exact_null": 40}, "m_LightingDataAsset": {"absent": 40}}
              and x["typed_probe_class_headers"] == {}
              and x["catalog_provider_counts"] == {k:{} for k in scene_probe.FIELDS}
              and x["asset_owner_population_proven"] is False, "prior_scene_scope")
    rows = q["scenes"]
    a.require(set(rows) == set(scene_probe.OWNERS), "prior_scene_population")
    for row in rows.values():
        a.require(row["status"] == "OBSERVED" and row["source_verified"] is True
                  and row["source_unchanged"] is True
                  and row["counts"] == {"settings_headers":1, "settings_decoded":1}
                  and row["field_states"] == {"m_LightProbes":{"exact_null":1}, "m_LightingDataAsset":{"absent":1}}
                  and row["catalog_provider_counts"] == {k:{} for k in scene_probe.FIELDS}
                  and row["typed_probe_class_headers"] == {}, "prior_scene_row")
    return x


def plan(source):
    old = validate_prior(c.pinned_json(PRIOR, PRIOR_BLOB))
    rows = r.catalog()
    a.require(len(rows) == 42 and sum(v["bytes"] for v in rows.values()) == TOTAL
              and sum(len(v.get("parts", [])) for v in rows.values()) == 9
              and not(set(rows) & set(scene_probe.OWNERS)), "remaining_owner_budget")
    r.authenticate_manifest(source)
    root = scene.safe(source/"Raft/Raft_Data", True)
    a.require({v.name for v in root.iterdir()} == set(rows), "source_population")
    return old, rows


def summarize(results, old, catalog):
    a.require(len(catalog) == 42 and set(results) == set(catalog), "asset_owner_partition")
    observed = [v for v in results.values() if v["status"] == "OBSERVED"]
    counts, classes = Counter(), Counter()
    fields = {k: Counter() for k in scene_probe.FIELDS}
    providers = {k: Counter() for k in scene_probe.FIELDS}
    for row in observed:
        counts.update(row["counts"])
        classes.update(row["typed_probe_class_headers"])
        for k in fields:
            fields[k].update(row["field_states"][k])
            providers[k].update(row["catalog_provider_counts"][k])
    a.require(counts["settings_headers"] == counts["settings_decoded"] + counts["settings_unresolved"]
              and all(sum(fields[k].values()) == counts["settings_decoded"]
                      and sum(providers[k].values()) == fields[k]["external_provider_identified_not_typed"]
                      for k in fields)
              and set(classes) <= scene_probe.CLASS_NAMES, "asset_aggregate_partition")
    verified = sum(v["source_verified"] for v in results.values())
    unchanged = sum(v.get("source_unchanged", False) for v in results.values())
    complete = len(observed) == verified == unchanged == 42 and not counts["probe_class_identity_unproven"] and not counts["settings_unresolved"]
    merged = {k: dict(Counter(old["field_states"][k]) + fields[k]) for k in fields}
    return {"status": PASS if complete else "PARTIAL_REMAINING_LIGHT_PROBE_OWNERS",
            "source_commit": scene.PIN, "scope": "four class header pairs and two LightmapSettings links; scene receipt retained separately",
            "prior_scene_owners_verified":40, "asset_owners_selected":42, "asset_owners_verified":verified,
            "asset_owners_unchanged":unchanged, "asset_owners_observed":len(observed),
            "combined_distinct_owner_observations":40+len(observed),
            "asset_owner_counts":dict(counts), "combined_typed_probe_class_headers":dict(classes),
            "asset_owner_field_states":{k:dict(v) for k,v in fields.items()}, "combined_field_states":merged,
            "asset_owner_catalog_provider_counts":{k:dict(v) for k,v in providers.items()},
            "all_82_scoped_owner_population_proven":complete,
            "no_headers_for_four_classes_observed":complete and not classes,
            "external_target_class_verified":False, "baked_coefficients_verified":False,
            "same_export_mapping_proven":False, "full_scene_provider_closure_proven":False,
            "Unity_import_verified":False, "device_pixels_proven":False, "production_integration":False, "XAPK":False,
            "asset_owner_results":results}


def run(source, output):
    import UnityPy
    old, rows = plan(source)
    results = {}
    with tempfile.TemporaryDirectory(prefix="gt-light-probe-assets-") as td, open(os.devnull,"w") as quiet:
        for name, pin in rows.items():
            row = {"source_verified":False, "status":"INCONCLUSIVE"}
            try:
                r.verify_payload(source, {"provider":name,"pin":pin})
                with tempfile.TemporaryDirectory(dir=td) as sub:
                    dest = Path(sub)
                    staged = stage(source,dest,{"Raft_Data/"+name:(pin["bytes"],pin["sha256"])})
                    a.require(staged["verified_bytes"] == pin["bytes"] and not staged["lfs_used"]
                              and len(staged["owners"]) == 1, "staged_owner")
                    path = dest/"Raft_Data"/name
                    safe(path)
                    a.require(fingerprint(path) == (pin["bytes"],pin["sha256"]), "owner_digest")
                    row["source_verified"] = True
                    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                        env = UnityPy.load(str(path))
                        observation = scene_probe.inspect(env,rows)
                        del env
                    a.require(fingerprint(path) == (pin["bytes"],pin["sha256"]), "owner_recheck")
                r.verify_payload(source, {"provider":name,"pin":pin})
                row.update(observation,source_unchanged=True,status="OBSERVED")
            except Exception:
                row["reason"] = "owner_source_or_reader_unresolved"
            results[name] = row
    report = summarize(results,old,rows)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_LIGHT_PROBE_REMAINING " + json.dumps({k:v for k,v in report.items() if k!="asset_owner_results"},sort_keys=True,separators=(",",":")))
    print("GT_LIGHT_PROBE_ASSET_OWNERS " + json.dumps(results,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] == PASS else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x = p.parse_args()
    raise SystemExit(run(x.source,x.output))
