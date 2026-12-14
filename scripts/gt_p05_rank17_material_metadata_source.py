#!/usr/bin/env python3
"""Admit original Rank17 Material metadata and serialized invalid keyword buckets.
Source-only; never promote invalid keywords to active runtime variants.
Reuse exact prior source property and candidate replay; publish counts only.
"""
import argparse, contextlib, json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_seventeenth_weighted_residual_property_join as prop
BASE=prop.BASE
need=prop.need
PROPERTY=BASE/"p05-seventeenth-weighted-residual-property-join-actual-49203569357.json"
SAVED=BASE/"p05-rank17-complete-saved-material-actual-49395833897.json"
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

def previous():
    p=json.loads(PROPERTY.read_text());s=json.loads(SAVED.read_text())
    for r,run,head in ((p,49203569357,"b146eccf09d841226fab72afb8f633a17643da87"),(s,49395833897,"b3225f2d8c6e206bec8d088956b2d41d9830ccea")):
        need(r["run"]==run and r["head"]==head and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and not any(r[k] for k in ("production","game","device","XAPK")),"prior_receipt")
    q=p["observed"];v=s["observed"];rows=q["anonymous_material_observations"]
    need(q["selected_source_materials"]==2 and q["source_scene_slots"]==1 and q["source_all_owner_slots"]==18 and q["exact_prior_candidate_replay"] and len(rows)==2,"prior_scope")
    need(sorted((r["scene_slots"],r["all_owner_slots"],r["saved_family_counts"]["float"],r["saved_family_counts"]["texture_bound"]) for r in rows)==[(0,15,21,2),(1,3,34,5)],"prior_population")
    for r in rows:
        k=r["serialized_keyword_scope"]
        need(k["state"]=="decoded_serialized_only" and (k["valid_count"],k["invalid_count"],k["disabled_pass_count"])==(0,2,0) and len(k["pass_observations"])==4 and all(x["invalid_keywords_in_pass_universe"]==0 for x in k["pass_observations"]),"prior_keywords")
    need(s["strict_saved_material_gate_pass"] and v["all_source_saved_property_families_restored"] and v["all_source_texenv_candidate_bindings_exact"] and v["saved_numeric_entries"]==59 and v["saved_numeric_binary32_lanes"]==71 and v["texture_slots"]==12 and v["bound_slots"]==7 and v["source_invalid_keywords_not_restored"]==4 and not v["source_serialized_keywords_restored"],"prior_saved")
    return q

def actual(a):
    expected=previous();saved_objects=[];trees=[]
    old_saved=prop.families.normalize_private_saved_properties
    old_kw=prop.keywords.normalize
    def capture_saved(s):
        q=old_saved(s);saved_objects.append(s);return q
    def capture_kw(t):
        q=old_kw(t)
        if any(t.get("m_SavedProperties") is s for s in saved_objects):
            need(not any(t is x for x in trees),"duplicate_tree");trees.append(t)
        return q
    with patch.object(prop.families,"normalize_private_saved_properties",side_effect=capture_saved),patch.object(prop.keywords,"normalize",side_effect=capture_kw):
        result=prop.actual(a)
    need(result==expected and len(trees)==2,"property_replay")
    rows=[];sets=[]
    for t in trees:
        s=t["m_SavedProperties"];c=prop.families.normalize_colors(s["m_Colors"]);f=prop.families.normalize_scalars(s)
        tex=prop.normalize_texenvs(s["m_TexEnvs"])
        count=len(f["m_Floats"]);bound=sum(ptr[1]!=0 for ptr,uv in tex.values())
        need(len(c)==2 and count in (34,21) and not f["m_Ints"] and len(tex)==6 and bound=={34:5,21:2}[count],"source_population")
        v,i,d=old_kw(t)
        need((len(v),len(i),len(d))==(0,2,0),"source_keywords")
        # Compare the explicit serialized buckets, never a union of active and invalid.
        copy=dict(m_ValidKeywords=[],m_InvalidKeywords=sorted(i),disabledShaderPasses=[])
        need(prop.keywords.compare(t,copy)==dict(valid_keyword=0,invalid_keyword=2,disabled_pass=0),"bucket_replay")
        sets.append(i)
        row=classify(t)
        row.update(scene_slots={34:1,21:0}[count],all_owner_slots={34:3,21:15}[count],saved_numeric_entries=count+2,saved_binary32_lanes=count+8,texture_slots=6,bound_slots=bound,null_slots=6-bound,valid_keywords=0,invalid_keywords=2,disabled_passes=0,exact_serialized_bucket_replay=True)
        rows.append(row)
    rows.sort(key=lambda r:r["all_owner_slots"])
    need([r["all_owner_slots"] for r in rows]==[3,15],"material_weights")
    counts=Counter(x for r in rows for x in r["field_states"].values());partition={k:counts[k] for k in STATES}
    need(sum(partition.values())==10,"metadata_partition")
    return dict(status="OBSERVED_P05_RANK17_MATERIAL_METADATA_SOURCE",prior_property_run=49203569357,prior_complete_saved_run=49395833897,exact_property_replay=True,exact_source_material_rejoin=True,source_materials=2,source_scene_slots=1,source_all_owner_slots=18,metadata_fields_per_material=5,metadata_field_partition=partition,all_target_metadata_fields_typed=partition["typed"]==10,source_rows=rows,invalid_keyword_entries=4,distinct_invalid_keywords=len(sets[0]|sets[1]),shared_invalid_keywords=len(sets[0]&sets[1]),source_only=True,source_identifiers_published=False,source_metadata_values_published=False,source_payloads_published=False,source_metadata_persistence_verified=False,source_serialized_keywords_persisted=False,original_export_guid_verified=False,source_variant_execution_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    empty=classify({})
    need(set(empty["field_states"].values())=={"absent"} and empty["queue_mode"] is None,"fixture_absent")
    good=dict(m_CustomRenderQueue=-1,m_LightmapFlags=0,m_EnableInstancingVariants=True,m_DoubleSidedGI=0,stringTagMap=[("fixture","value")])
    need(set(classify(good)["field_states"].values())=={"typed"},"fixture_typed")
    need(classify(dict(good,m_CustomRenderQueue=True))["field_states"]["render_queue"]=="unsupported","fixture_queue")
    need(classify(dict(good,stringTagMap=[("fixture","x"),("fixture","y")]))["field_states"]["override_tags"]=="unsupported","fixture_tag")
    t=dict(m_ValidKeywords=[],m_InvalidKeywords=["FIXTURE_A","FIXTURE_B"],disabledShaderPasses=[])
    need(prop.keywords.compare(t,dict(t,m_InvalidKeywords=["FIXTURE_B","FIXTURE_A"]))["invalid_keyword"]==2,"fixture_buckets")
    try:prop.keywords.compare(t,dict(t,m_ValidKeywords=["FIXTURE_A"],m_InvalidKeywords=["FIXTURE_B"]))
    except prop.keywords.Mismatch:pass
    else:raise AssertionError("invalid keyword promoted")
    print("GT_P05_RANK17_METADATA_SOURCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not any(x.exists() for x in (a.work,a.project,a.out)),"paths")
        with (a.out.parent/"gt-p05-rank17-metadata-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK17_METADATA_SOURCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"prior_receipt","prior_scope","prior_population","prior_keywords","prior_saved","duplicate_tree","property_replay","source_population","source_keywords","bucket_replay","material_weights","metadata_partition","paths"}
        print("GT_P05_RANK17_METADATA_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
