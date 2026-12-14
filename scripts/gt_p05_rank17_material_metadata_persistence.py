#!/usr/bin/env python3
"""Persist five admitted original metadata fields on exact rank17 candidates.
Retain all prior texture, numeric and identity checks; source values stay private.
No keyword mutation: the four original invalid entries remain a separate gate.
No claim about texture stacks, original GUID, variant selection or game rendering.
"""
import argparse, contextlib, json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_complete_saved_material as full
from scripts import gt_p05_rank17_material_metadata_source as source

BASE = full.BASE
EDITOR = Path("android-port/Experiments/GT/Editor/P05Rank17MaterialMetadataPersistence.cs")
META = BASE / "p05-rank17-material-metadata-source-actual-49401991692.json"
SAVED = BASE / "p05-rank17-complete-saved-material-actual-49395833897.json"
need, sha, dump = full.need, full.sha, full.dump
native, shell = full.declared.native, full.declared.shell
FILE = "GTPrivate/material-metadata-input.json"

def previous():
    source.previous()
    m = json.loads(META.read_text())
    s = json.loads(SAVED.read_text())
    need(m["run"] == 49401991692 and m["head"] == "20b6bbe70cdc0ebf4d29554e1d14ae1d3fbce324"
         and m["conclusion"] == "success" and m["actual_observed"]
         and m["artifact_api_and_upload_log_digest_agree"] and m["independent_aggregate_pass"]
         and m["cleanup_pass"] and m["source_only"], "metadata_receipt")
    q = m["observed"]
    need(q["metadata_field_partition"] == {"typed": 10, "absent": 0, "unsupported": 0}
         and q["all_target_metadata_fields_typed"] and q["exact_source_material_rejoin"]
         and [r["all_owner_slots"] for r in q["source_rows"]] == [3, 15]
         and all(r["queue_mode"] == "default_sentinel" and r["override_tag_pair_count"] == 0 for r in q["source_rows"])
         and q["invalid_keyword_entries"] == 4 and q["distinct_invalid_keywords"] == q["shared_invalid_keywords"] == 2
         and not q["source_metadata_persistence_verified"] and not q["source_serialized_keywords_persisted"] and not q["source_variant_execution_verified"], "metadata_scope")
    need(s["run"] == 49395833897 and s["conclusion"] == "success"
         and s["actual_observed"] and s["strict_saved_material_gate_pass"] and s["cleanup_pass"]
         and s["observed"]["all_source_saved_property_families_restored"], "saved_receipt")
    return m, s

def private_values(tree, expected, ordinal):
    observed = source.classify(tree)
    need(all(observed[k] == expected[k] for k in observed), "source_metadata_replay")
    need(set(observed["field_states"].values()) == {"typed"} and observed["queue_mode"] == "default_sentinel"
         and observed["override_tag_pair_count"] == 0, "source_metadata_shape")
    flags = tree["m_LightmapFlags"]
    need(type(flags) is int and 0 <= flags < 2**32, "source_flags")
    return dict(ordinal=ordinal, rawQueue=tree["m_CustomRenderQueue"],
                lightmapFlags=full.declared.signed(flags), instancing=bool(tree["m_EnableInstancingVariants"]),
                doubleSidedGI=bool(tree["m_DoubleSidedGI"]), overrideTagCount=0)

def stage(a):
    m, s = previous()
    captured, pending = [], []
    old_numeric = full.full_numeric
    keywords = full.declared.prop.keywords
    old_normalize = keywords.normalize
    def numeric(saved, families, expected, ordinal):
        v = old_numeric(saved, families, expected, ordinal)
        need(ordinal == len(captured), "capture_order")
        need(not pending and len(captured) < 2, "capture_order")
        pending.append(saved)
        return v
    def normalize(tree):
        q = old_normalize(tree)
        if pending:
            need(tree["m_SavedProperties"] is pending[0] and tuple(map(len,q)) == (0,2,0), "metadata_same_material")
            i = len(captured)
            captured.append(private_values(tree, m["observed"]["source_rows"][i], i))
            pending.clear()
        return q
    with patch.object(full,"EDITOR",EDITOR), patch.object(full,"full_numeric",side_effect=numeric), patch.object(keywords,"normalize",side_effect=normalize):
        q = full.stage(a)
    need(q == s["source_stage"] and not pending and len(captured) == 2, "saved_stage_replay")
    dump(a.project / FILE, dict(runId=a.run_id, materials=captured))
    dump(a.project / "GTPrivate/material-metadata-input-state.json", {FILE: sha((a.project / FILE).read_bytes())})
    q.update(status="STAGED_P05_RANK17_MATERIAL_METADATA_PERSISTENCE", prior_metadata_source_run=49401991692,
             prior_complete_saved_run=49395833897, source_metadata_field_slots=10, source_default_queue_count=2,
             source_empty_override_maps=2, source_metadata_values_published=False)
    return q

def verify_metadata(d, expected):
    need(native.int_field(d,"m_CustomRenderQueue") == expected["rawQueue"] == -1, "yaml_queue")
    flags = native.int_field(d,"m_LightmapFlags")
    need(0 <= flags < 2**32 and full.declared.signed(flags) == expected["lightmapFlags"], "yaml_flags")
    for key,name in (("m_EnableInstancingVariants","instancing"),("m_DoubleSidedGI","doubleSidedGI")):
        need(type(expected[name]) is bool and native.int_field(d,key) == int(expected[name]), "yaml_boolean")
    found = [k for k in source.FIELDS["override_tags"] if k in d]
    need(len(found) == 1 and source.tags(d[found[0]]) == expected["overrideTagCount"] == 0, "yaml_override_tags")

def verify(a):
    _, s = previous()
    p = a.project / "GTPrivate"
    state = json.loads((p / "material-metadata-input-state.json").read_text())
    need(set(state) == {FILE} and sha((a.project / FILE).read_bytes()) == state[FILE], "metadata_input_drift")
    cfg = json.loads((a.project / FILE).read_text())
    need(cfg["runId"] == a.run_id and [r["ordinal"] for r in cfg["materials"]] == [0,1], "metadata_input_identity")
    with patch.object(full,"EDITOR",EDITOR):
        q = full.verify(a)
    need(q == s["observed"], "saved_result_replay")
    v = json.loads((p / "result.json").read_text())
    need(v["runId"] == a.run_id and v["metadataComplete"] is True, "editor_metadata_receipt")
    for row,o,x in zip(q["rows"],v["materials"],cfg["materials"],strict=True):
        need(row["ordinal"] == o["ordinal"] == x["ordinal"] and o["metadataBeforeSave"] is True
             and o["metadataAfterReload"] is True, "editor_metadata_row")
        _,d = shell.yaml_material((a.project / "Assets/GTNative" / ("m%d.mat" % x["ordinal"])).read_bytes())
        verify_metadata(d,x)
        row.update(metadata_scalar_fields_api_and_serialized_exact=4, metadata_scalar_fields_yaml_exact=4,
                   empty_override_map_yaml_exact=True, default_queue_sentinel_exact=True)
    q.update(status="OBSERVED_P05_RANK17_MATERIAL_METADATA_PERSISTENCE", prior_metadata_source_run=49401991692,
             prior_complete_saved_run=49395833897, metadata_scalar_fields_api_and_serialized_exact=8,
             metadata_fields_yaml_exact=10, default_queue_sentinels_exact=2, empty_override_maps_yaml_exact=2,
             admitted_source_metadata_persistence_verified=True, source_metadata_values_published=False,
             source_invalid_keywords_not_restored=4, texture_stack_contents_verified=False, original_runtime_queue_or_variant_verified=False)
    return q

def selftest():
    previous()
    full.selftest()
    row = dict(m_CustomRenderQueue=-1,m_LightmapFlags=4,m_EnableInstancingVariants=True,m_DoubleSidedGI=False,stringTagMap=[])
    x = private_values(row,source.classify(row),0)
    d = dict(m_CustomRenderQueue="-1",m_LightmapFlags="4",m_EnableInstancingVariants="1",m_DoubleSidedGI="0",stringTagMap={})
    verify_metadata(d,x)
    for bad in (dict(d,m_CustomRenderQueue="2000"),dict(d,m_LightmapFlags="0"),dict(d,m_EnableInstancingVariants="0"),
                dict(d,m_DoubleSidedGI="1"),dict(d,stringTagMap={"fixture":"x"}),{k:v for k,v in d.items() if k!="stringTagMap"}):
        try:
            verify_metadata(bad,x)
        except (ValueError,KeyError):
            pass
        else:
            raise AssertionError("metadata mutation accepted")
    print("GT_P05_RANK17_METADATA_PERSISTENCE_CONTROLS_PASS")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id")
    a = p.parse_args()
    if a.mode == "selftest":
        selftest()
        return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent / ("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q = stage(a) if a.mode == "stage" else verify(a)
        dump(a.out,q)
        print("GT_P05_RANK17_METADATA_PERSISTENCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"metadata_receipt","metadata_scope","saved_receipt","source_metadata_replay","source_metadata_shape","source_flags","capture_order","metadata_same_material","saved_stage_replay","yaml_queue","yaml_flags","yaml_boolean","yaml_override_tags","metadata_input_drift","metadata_input_identity","saved_result_replay","editor_metadata_receipt","editor_metadata_row","paths"}
        print("GT_P05_RANK17_METADATA_PERSISTENCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__ == "__main__":
    main()
