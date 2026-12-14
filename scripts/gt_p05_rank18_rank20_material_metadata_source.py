#!/usr/bin/env python3
"""Source-only metadata admission for the exact rank18 and rank20 Materials.

Authenticate the same typed tree used by each previous original property-stage
join. No inferred defaults, source identifiers, values, native install or Unity.
"""
import argparse, contextlib, json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_p05_eighteenth_weighted_residual_property_join as p18
from scripts import gt_p05_twentieth_weighted_residual_property_join_retry as p20
from scripts import gt_p05_rank19_material_metadata_source as metadata

BASE, need = p18.BASE, p18.need
PROOFS = {
    18: (p18, "p05-eighteenth-weighted-residual-property-join-actual-49220098803.json",
         49220098803, "0583090d98a9d1c2ca1c24d2bb0e81f69355a84f", (18,3,4,3,1,1)),
    20: (p20, "p05-twentieth-weighted-residual-property-join-actual-49223785165.json",
         49223785165, "b57acb509f7ad0e4f90da31502b9d238bc8add43", (23,3,1,1,0,4)),
}
EMPTY = (frozenset(), frozenset(), frozenset())

def previous():
    expected = {}
    for rank, (prop, name, run, head, (f,c,t,b,scene,owner)) in PROOFS.items():
        r = json.loads((BASE / name).read_text())
        need(r["run"] == run and r["head"] == head and r["conclusion"] == "success"
             and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"]
             and r["independent_aggregate_pass"] and r["cleanup_pass"]
             and not any(r[k] for k in ("production","game","device","XAPK")), "prior_receipt")
        q = r["observed"]; rows = q["anonymous_material_observations"]
        need(q["selected_source_materials"] == 1 and len(rows) == 1
             and q["source_scene_slots"] == scene and q["source_all_owner_slots"] == owner
             and q["exact_prior_candidate_replay"] and q["exact_repaired_candidate_replay"]
             and rows[0]["saved_family_counts"] == dict(color=c,float=f,int=0,texture=t,texture_bound=b)
             and rows[0]["declared_texture_saved_bound"] == b
             and rows[0]["declared_texture_saved_null"] == t-b, "prior_scope")
        k=rows[0]["serialized_keyword_scope"]
        need(k["state"] == "decoded_serialized_only" and
             k["valid_count"] == k["invalid_count"] == k["disabled_pass_count"] == 0, "prior_keywords")
        expected[rank] = q
    return expected

def capture(prop, sub, expected, rank, counts):
    f,c,t,b,scene,owner = counts
    cap = {}
    normalize = prop.families.normalize_private_saved_properties
    keyword = prop.keywords.normalize
    def saved(s):
        q = normalize(s)
        need("saved" not in cap, "duplicate_saved")
        cap["saved"] = s
        return q
    def kw(tree):
        q = keyword(tree)
        if tree.get("m_SavedProperties") is cap.get("saved"):
            need("tree" not in cap and q == EMPTY, "keyword_capture")
            cap["tree"] = tree
        return q
    with patch.object(prop.families,"normalize_private_saved_properties",side_effect=saved), \
         patch.object(prop.keywords,"normalize",side_effect=kw):
        result = prop.actual(sub)
    need(result == expected and set(cap) == {"saved","tree"}, "property_replay")
    tree = cap["tree"]; saved = cap["saved"]
    need(tree["m_SavedProperties"] is saved, "owner_rejoin")
    colors = prop.families.normalize_colors(saved["m_Colors"])
    scalars = prop.families.normalize_scalars(saved)
    tex = prop.normalize_texenvs(saved["m_TexEnvs"])
    need(len(colors)==c and len(scalars["m_Floats"])==f and not scalars["m_Ints"]
         and len(set(colors)|set(scalars["m_Floats"])|set(tex))==f+c+t
         and len(tex)==t and sum(ptr[1]!=0 for ptr,uv in tex.values())==b
         and prop.keywords.normalize(tree)==EMPTY, "saved_population")
    row = metadata.classify(tree)
    row.update(rank=rank, all_owner_slots=owner, scene_slots=scene,
               saved_numeric_entries=f+c, saved_binary32_lanes=f+4*c,
               texture_slots=t,bound_slots=b,null_slots=t-b)
    return row

def actual(a):
    expected = previous(); rows = []
    a.work.mkdir(); a.project.mkdir()
    for rank,(prop,name,run,head,counts) in PROOFS.items():
        sub=SimpleNamespace(checkout=a.checkout,work=a.work/str(rank),project=a.project/str(rank))
        rows.append(capture(prop,sub,expected[rank],rank,counts))
    counts=Counter(s for row in rows for s in row["field_states"].values())
    partition={s:counts[s] for s in metadata.STATES}
    need(sum(partition.values())==10,"metadata_partition")
    return dict(status="OBSERVED_P05_RANK18_RANK20_MATERIAL_METADATA_SOURCE",
                prior_property_runs=[49220098803,49223785165],exact_property_replay=True,
                exact_source_material_rejoin=True,source_materials=2,source_scene_slots=1,
                source_all_owner_slots=5,metadata_fields_per_material=len(metadata.FIELDS),
                metadata_field_partition=partition,all_target_metadata_fields_typed=partition["typed"]==10,
                source_rows=rows,source_only=True,source_identifiers_published=False,
                source_metadata_values_published=False,source_payloads_published=False,
                source_metadata_persistence_verified=False,original_export_guid_verified=False,
                source_variant_execution_verified=False,unity_executed=False,production=False,
                game=False,device=False,XAPK=False)

def selftest():
    previous()
    # Reuse the proven typed/absent/unsupported fixtures, including duplicate tag rejection.
    metadata.selftest()
    need(metadata.classify({})["queue_mode"] is None,"missing_default")
    need(metadata.classify({"m_CustomRenderQueue":-1})["field_states"]["render_queue"]=="typed","queue")
    need(metadata.classify({"m_CustomRenderQueue":True})["field_states"]["render_queue"]=="unsupported","queue_type")
    print("GT_P05_RANK18_RANK20_METADATA_SOURCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out))
             and not any(x.exists() for x in (a.work,a.project,a.out)), "paths")
        with (a.out.parent/"gt-p05-rank18-rank20-metadata-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_RANK20_METADATA_SOURCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"prior_receipt","prior_scope","prior_keywords","duplicate_saved","keyword_capture",
               "property_replay","owner_rejoin","saved_population","metadata_partition","paths"}
        print("GT_P05_RANK18_RANK20_METADATA_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
