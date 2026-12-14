#!/usr/bin/env python3
"""Rank 21 original D3D11 translation and serialized route audit, source only.
Reuse pinned rank20 implementation with exact population-scoped parameters."""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twentieth_weighted_residual_translation_routes as old

need=old.need
RANK=21
PASSES=3
SLOTS=24
PROPERTY=old.BASE/"p05-twentieth-weighted-residual-property-join-actual-49223785165.json"
PAYLOAD=old.BASE/"p05-twentieth-texture-stream-payload-actual-49228974871.json"
IDENTITY=old.BASE/"p05-rank18-rank20-same-export-identity-actual-49225136474.json"
def receipt(path,run,head):
    r=json.loads(path.read_text())
    need(r["run"]==run and r["head"]==head and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"] and not any(r[k] for k in ("production","game","device","XAPK")),"prior_receipt")
    return r["observed"]
def previous():
    q=old.previous()
    p=receipt(PROPERTY,49223785165,"b57acb509f7ad0e4f90da31502b9d238bc8add43")
    need(p["exact_prior_candidate_replay"] and p["exact_repaired_candidate_replay"] and p["prior_native_run"]==49221474672 and p["selected_source_materials"]==1 and p["source_scene_slots"]==0 and p["source_all_owner_slots"]==4 and p["material_declared_partition"]["matched"]==p["declared_properties"]==9 and p["stage_records"]==22,"rank20_property")
    t=receipt(PAYLOAD,49228974871,"7313ec0fc74623a4d2d8f1e713336ef034fa5448")
    need(t["all_original_payloads_verified"] and t["exact_property_replay"] and t["prior_property_run"]==49223785165 and t["prior_same_export_run"]==49225136474 and t["source_bound_slots"]==t["verified_payload_slots"]==1 and t["verified_payload_bytes"]==349552 and not t["android_import_or_runtime_binding_verified"],"rank20_payload")
    i=receipt(IDENTITY,49225136474,"75caea6c1c64bec654fa3536777377dc840c196b")
    need(i["exact_full_raw_weighted_replay"] and i["distinct_original_shader_guid_count"]==i["source_material_documents"]==2 and i["all_export_assets_unchanged"] and not i["postrestorer_dummy_status_verified"],"rank20_identity")
    p=q["anonymous_priority"][RANK-1];before=q["anonymous_priority"][RANK-2];after=q["anonymous_priority"][RANK]
    need((p["scene_slots"],p["all_owner_slots"],p["source_material_documents"],p["source_passes"],p["source_stage_slots"],p["historical_material_documents"],p["used_source_material_documents"])==(0,4,1,PASSES,SLOTS,1,1) and p["state"]=="unique_name_weight_and_raw_shape_candidate" and p["original_name_candidates"]==p["anonymous_raw_shape_matches"]==1 and p["source_program_state"]=="all_serialized_slots_linked","rank21_scope")
    need((before["scene_slots"],before["all_owner_slots"],before["source_passes"],before["source_stage_slots"])==(0,4,2,22) and (after["scene_slots"],after["all_owner_slots"],after["source_passes"],after["source_stage_slots"])==(0,2,4,70),"rank_neighbors")
    return q

def actual(a):
    q=previous()
    need((old.RANK,old.PASSES,old.SLOTS)==(20,2,22),"helper_baseline")
    with patch.multiple(old,RANK=RANK,PASSES=PASSES,SLOTS=SLOTS,previous=lambda:q):
        r=old.actual(a)
    # Only normalize the historical helper's fixed output labels after the
    # exact source population and distinct target test actually ran.
    need((old.RANK,old.PASSES,old.SLOTS)==(20,2,22),"helper_restore")
    need(r["status"]=="OBSERVED_P05_TWENTIETH_WEIGHTED_RESIDUAL_TRANSLATION_ROUTES" and r["rank"]==RANK and r["distinct_from_first_nineteen_targets"] and r["source_candidate"]==q["anonymous_priority"][RANK-1] and r["source_passes"]==PASSES and r["source_stage_slots"]==SLOTS and r["exact_priority_replay"] and r["original_source_unchanged"],"source_scope")
    need(not any(r[k] for k in ("same_export_residual_guid_identity_verified","current_postrestorer_recount_verified","numeric_or_visual_equivalence","original_identifiers_published","original_payloads_published","unity_executed","production","game","device","XAPK")),"source_only")
    r.pop("distinct_from_first_nineteen_targets")
    r.update(status="OBSERVED_P05_TWENTY_FIRST_WEIGHTED_RESIDUAL_TRANSLATION_ROUTES",distinct_from_first_twenty_targets=True,rank20_property_payload_and_raw_identity_receipts_verified=True)
    return r

def selftest():
    old.selftest();q=previous()
    need((RANK,PASSES,SLOTS)==(21,3,24) and q["anonymous_priority"][20]["source_stage_slots"]==24,"rank21_scope")
    with patch.multiple(old,RANK=RANK,PASSES=PASSES,SLOTS=SLOTS):
        need(old.route_partition([dict(exact_pairs=10,orphan_stages={"0":4})],SLOTS)==(10,4),"partition_fixture")
        for bad in (23,25):
            try:old.route_partition([dict(exact_pairs=10,orphan_stages={"0":4})],bad)
            except ValueError:pass
            else:raise AssertionError("wrong stage partition accepted")
    need((old.RANK,old.PASSES,old.SLOTS)==(20,2,22),"helper_restore")
    print("GT_P05_TWENTY_FIRST_TRANSLATION_ROUTES_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-twenty-first-residual-translation-routes-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TWENTY_FIRST_TRANSLATION_ROUTES_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"prior_receipt","rank20_property","rank20_payload","rank20_identity","rank21_scope","rank_neighbors","helper_baseline","helper_restore","source_scope","source_only","exact_priority_replay","candidate_object","candidate_metadata","distinct_rank_target","selected_material_population","source_graph_replay","source_fanout_replay","source_mutation","source_linkage","source_topology","independent_dedup","translation_tools","translation_result","translation_order","paths"}
        print("GT_P05_TWENTY_FIRST_TRANSLATION_ROUTES_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
