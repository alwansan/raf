#!/usr/bin/env python3
"""Authenticate metadata of the same two rank19 original source Materials.

Read only the original owners already authenticated by the exact property
replay. Report schema/presence counts, not source values, keys or payloads.
An absent or unsupported field is never interpreted as a default.
This is source-only admission, not Unity persistence or runtime evidence.
"""
import argparse, contextlib, json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_nineteenth_weighted_residual_property_join as prop

BASE = prop.BASE
src = prop.nineteenth
dep = src.dep
need = prop.need
PROPERTY = BASE / "p05-nineteenth-weighted-residual-property-join-actual-49215276738.json"
SAVED = BASE / "p05-rank19-complete-saved-material-actual-49296068528.json"
FIELDS = {
    "render_queue": ("m_CustomRenderQueue",),
    "lightmap_flags": ("m_LightmapFlags",),
    "instancing": ("m_EnableInstancingVariants",),
    "double_sided_gi": ("m_DoubleSidedGI",),
    "override_tags": ("stringTagMap", "m_StringTagMap"),
}
PRESENCE_ONLY = {
    "parent": "m_Parent",
    "modified_properties": "m_ModifiedSerializedProperties",
    "locked_properties": "m_LockedProperties",
    "texture_stacks": "m_BuildTextureStacks",
}
STATES = ("typed", "absent", "unsupported")

def previous():
    p = json.loads(PROPERTY.read_text())
    s = json.loads(SAVED.read_text())
    for r, run, head in (
        (p, 49215276738, "f0be352a69464eadd0298ca8d229be0ab7012314"),
        (s, 49296068528, "8030afe7a05e8d54f2b6336e29200bc3f88dad4e"),
    ):
        need(r["run"] == run and r["head"] == head and r["conclusion"] == "success"
             and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"]
             and r["independent_aggregate_pass"] and r["cleanup_pass"]
             and not any(r[k] for k in ("production", "game", "device", "XAPK")),
             "prior_receipt")
    q = p["observed"]
    v = s["observed"]
    need(q["selected_source_materials"] == 2 and q["source_scene_slots"] == 0
         and q["source_all_owner_slots"] == 9 and q["stage_records"] == 74
         and sorted(r["all_owner_slots"] for r in q["anonymous_material_observations"]) == [1, 8]
         and v["all_source_saved_property_families_restored"]
         and v["all_source_texenv_candidate_bindings_exact"]
         and v["saved_numeric_entries"] == 58 and v["saved_numeric_binary32_lanes"] == 82
         and v["texture_slots"] == 18 and v["bound_slots"] == 16 and v["null_slots"] == 2
         and s["strict_material_gate_pass"] and not v["original_export_guid_verified"]
         and not v["source_variant_execution_verified"], "prior_scope")
    return q

def tags(value):
    if type(value) is dict:
        pairs = list(value.items())
    elif type(value) is list:
        pairs = []
        for item in value:
            if type(item) in (tuple, list) and len(item) == 2:
                pairs.append(tuple(item))
            elif type(item) is dict and set(item) == {"first", "second"}:
                pairs.append((item["first"], item["second"]))
            else:
                return None
    else:
        return None
    if len(pairs) > 4096:
        return None
    keys = set()
    for k, v in pairs:
        if type(k) is not str or type(v) is not str or k in keys or not k:
            return None
        keys.add(k)
    return len(pairs)

def classify(tree):
    need(type(tree) is dict, "metadata_tree")
    states = {}
    queue_mode = None
    tag_count = None
    for field, aliases in FIELDS.items():
        found = [key for key in aliases if key in tree]
        if not found:
            states[field] = "absent"
            continue
        if len(found) != 1:
            states[field] = "unsupported"
            continue
        value = tree[found[0]]
        if field == "render_queue":
            ok = type(value) is int and -(2**31) <= value < 2**31
            if ok:
                queue_mode = "default_sentinel" if value == -1 else (
                    "custom_range" if 0 <= value <= 5000 else "other_signed_value")
        elif field == "lightmap_flags":
            ok = type(value) is int and 0 <= value < 2**32
        elif field in ("instancing", "double_sided_gi"):
            ok = type(value) is bool or (type(value) is int and value in (0, 1))
        else:
            tag_count = tags(value)
            ok = tag_count is not None
        states[field] = "typed" if ok else "unsupported"
    return dict(field_states=states, queue_mode=queue_mode, override_tag_pair_count=tag_count,
                additional_field_presence={k: v in tree for k, v in PRESENCE_ONLY.items()})

def actual(a):
    import UnityPy
    expected = previous()
    cap = {}
    weight, select = src.source_weights, src.select_target
    wanted = src.previous()["anonymous_priority"][18]

    def weights(renderers, tables, materials, extra, shader_of, rows):
        q = weight(renderers, tables, materials, extra, shader_of, rows)
        cap.update(renderers=renderers, tables=tables, materials=materials,
                   extra=extra, shader_of=shader_of)
        return q

    def target(*args):
        k = select(*args)
        if args[0] == wanted:
            if "target" in cap:
                need(cap["target"] == k, "target_replay")
            cap["target"] = k
        return k

    with patch.object(src, "source_weights", side_effect=weights), patch.object(src, "select_target", side_effect=target):
        q = prop.actual(a)
    need(q == expected, "property_replay")
    selected = {k: [0, 0] for k, v in cap["shader_of"].items() if v == cap["target"]}
    for key, (_, slots, _) in cap["renderers"].items():
        if slots is None:
            continue
        for ptr in slots:
            m, state = src.fan.material_target(key[0], ptr, cap["tables"], cap["materials"], cap["extra"])
            if state == "original_material" and m in selected:
                selected[m][1] += 1
                if key[0] in src.SCENES:
                    selected[m][0] += 1
    need(sorted(selected.values()) == [[0, 1], [0, 8]], "material_weights")
    pins = dep.zip2.manifest(a.checkout)
    root = a.work / "owners/Raft/Raft_Data"
    rows = []
    for k, w in sorted(selected.items(), key=lambda row: row[1]):
        path = root / k[0]
        pin = pins["Raft_Data/" + k[0]][1:]
        need(dep.zip2.fingerprint(path) == pin, "owner_pin")
        env = UnityPy.load(str(path))
        obj = env.file.objects.get(k[1])
        need(obj is not None and obj.type.name == "Material", "material_class")
        m = obj.read_typetree(check_read=False)
        shader, _ = dep.resolve(k[0], dep.typed_pointer(m["m_Shader"]), cap["tables"])
        need(shader == cap["target"], "shader_rejoin")
        saved = m["m_SavedProperties"]
        slots = prop.normalize_texenvs(saved["m_TexEnvs"])
        need(slots == cap["materials"][k][1] and len(slots) == 9
             and sum(ptr[1] != 0 for ptr, uv in slots.values()) == 8, "slot_replay")
        colors = prop.families.normalize_colors(saved["m_Colors"])
        scalars = prop.families.normalize_scalars(saved)
        need(len(colors) == 4 and len(scalars["m_Floats"]) == 25 and not scalars["m_Ints"]
             and not set(colors).intersection(scalars["m_Floats"]), "saved_population")
        need(prop.keywords.normalize(m) == (frozenset(), frozenset(), frozenset()), "keyword_replay")
        row = classify(m)
        row.update(all_owner_slots=w[1], scene_slots=w[0], saved_numeric_entries=29,
                   saved_binary32_lanes=41, texture_slots=9, bound_slots=8, null_slots=1)
        rows.append(row)
        need(dep.zip2.fingerprint(path) == pin, "owner_unchanged")
    counts = Counter(s for row in rows for s in row["field_states"].values())
    partition = {state: counts[state] for state in STATES}
    need(sum(partition.values()) == 10, "metadata_partition")
    return dict(status="OBSERVED_P05_RANK19_MATERIAL_METADATA_SOURCE",
                prior_property_run=49215276738, prior_complete_saved_run=49296068528,
                exact_property_replay=True, exact_source_material_rejoin=True,
                source_materials=2, source_scene_slots=0, source_all_owner_slots=9,
                metadata_fields_per_material=len(FIELDS), metadata_field_partition=partition,
                all_target_metadata_fields_typed=partition["typed"] == 10,
                source_rows=rows, source_only=True, source_identifiers_published=False,
                source_metadata_values_published=False, source_payloads_published=False,
                source_metadata_persistence_verified=False, original_export_guid_verified=False,
                source_variant_execution_verified=False, unity_executed=False,
                production=False, game=False, device=False, XAPK=False)

def selftest():
    previous()
    empty = classify({})
    need(set(empty["field_states"].values()) == {"absent"} and empty["queue_mode"] is None
         and empty["override_tag_pair_count"] is None, "fixture_missing")
    good = dict(m_CustomRenderQueue=-1, m_LightmapFlags=0, m_EnableInstancingVariants=True,
                m_DoubleSidedGI=0, stringTagMap=[("fixture", "value")], m_Parent={})
    v = classify(good)
    need(set(v["field_states"].values()) == {"typed"} and v["queue_mode"] == "default_sentinel"
         and v["override_tag_pair_count"] == 1 and v["additional_field_presence"]["parent"], "fixture_typed")
    v = classify(dict(good, m_CustomRenderQueue=2450, stringTagMap=[]))
    need(v["queue_mode"] == "custom_range" and v["override_tag_pair_count"] == 0, "fixture_empty_map")
    bad = [
        (dict(good, m_CustomRenderQueue=True), "render_queue"),
        (dict(good, m_LightmapFlags=-1), "lightmap_flags"),
        (dict(good, m_EnableInstancingVariants=2), "instancing"),
        (dict(good, m_DoubleSidedGI="0"), "double_sided_gi"),
        (dict(good, stringTagMap=[("fixture", "x"), ("fixture", "y")]), "override_tags"),
        (dict(good, stringTagMap={"fixture": 1}), "override_tags"),
        (dict(good, m_StringTagMap=[]), "override_tags"),
    ]
    for m, field in bad:
        need(classify(m)["field_states"][field] == "unsupported", "fixture_reject")
    need(tags([{"first": "fixture", "second": "value"}]) == 1, "fixture_pair_map")
    print("GT_P05_RANK19_METADATA_SOURCE_CONTROLS_PASS")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--selftest", action="store_true")
    for k in ("checkout", "work", "project", "out"):
        p.add_argument("--" + k, type=Path)
    a = p.parse_args()
    if a.selftest:
        selftest()
        return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout, a.work, a.project, a.out))
             and not a.out.exists(), "paths")
        with (a.out.parent / "gt-p05-nineteenth-property-join-private.log").open("x") as f, contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
            q = actual(a)
        with a.out.open("x") as f:
            json.dump(q, f, sort_keys=True, indent=2)
            f.write("\n")
        print("GT_P05_RANK19_METADATA_SOURCE_SAFE " + json.dumps(q, sort_keys=True))
    except Exception as e:
        known = {"prior_receipt", "prior_scope", "target_replay", "property_replay", "material_weights",
                 "owner_pin", "material_class", "shader_rejoin", "slot_replay", "saved_population",
                 "keyword_replay", "owner_unchanged", "metadata_tree", "metadata_partition", "paths"}
        print("GT_P05_RANK19_METADATA_SOURCE_BLOCKED type=" + type(e).__name__ +
              " code=" + (str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)

if __name__ == "__main__":
    main()
