"""Reconcile only the authenticated completed third-tranche bounded receipts.
No new source acquisition or raster replay. The terminal failed job stays failed.
"""
import argparse,json,copy,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_active_third_tranche as third
from tools.white_mesh_batch import wm02_active_second_tranche as second
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
need=third.need;load=third.load
RUN="48386735667-1";ROOT=Path("clients/WHITE_MESH")
def receipt():return load(ROOT/"actual-48386735667.json")
def reconcile(p):
    old=third.history()
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"],p["failed_step"])==
        (48386735667,148610101678,"c802a206f6174139a45a3da37d0a23ec26d777f6","failure",40,47,35))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16327324542 and p["artifact"]["sha256"]=="b01f24bbf5c7a7212290681c800ccc5b75b1fe48b8c0ffae6eb08fd0dc5cd246")
    s=p["stage_observation"];rows=ledger.compare_scope(old,s,third.HISTORY,RUN)
    q=p["observation"];need(q["run_id"]==RUN and q["status"]=="INCONCLUSIVE" and q["failure_type"]=="ValueError")
    r=p["router_observation"];need(r["run_id"]==RUN and r["wm02_exact_integrated_shader_admitted"] and r["wm02_router_totals"]["decoded"]==r["wm02_router_totals"]["calibrated_graph"]==31 and r["wm02_router_totals"]["metadata_exact"]==93)
    plan=p["plan_observation"];need(plan["run_id"]==RUN and plan["selected_ordinals"]==list(third.EXPECTED) and plan["prior_attempted_ordinals"]==sorted(third.EXCLUDED))
    audit=plan["same_acquisition_identity_audit"];need(audit["private_source_partition_verified"] and (audit["distinct_source_mesh_keys"],audit["distinct_source_renderer_keys"],audit["distinct_source_material_keys"])==(12,12,7))
    need(all(audit[k] is True for k in ("case5_case6_distinct_mesh_keys","case5_case6_distinct_renderer_keys","case5_case6_same_material_key","case5_case6_same_export_material_identity","case5_case6_export_geometry_equal_except_signed_zero","case5_case6_numeric_keywords_slots_exact","case5_case6_world_matrices_exact","case5_case6_local_chains_exact")))
    need(not audit["independent_cross_run_renderer_id_verified"] and audit["case5_case6_geometry_differing_fields_count"]==audit["case5_case6_geometry_signed_zero_differences"]==0)
    results=[];cases=p["case_observations"];need([c["ordinal"] for c in cases]==list(third.EXPECTED))
    need(len(p["transport_observations"])==3)
    for c,t in zip(cases,p["transport_observations"],strict=True):
        i=c["ordinal"];g=c["guest"]
        need(t["run_id"]==RUN and t["clean_exit"] and t["four_input_byte_comparisons"] and t["layer_disabled_exact"])
        ev=second.detailed_evidence(RUN,i,c["prepare"],c["verify"],g,allow_mixed=True)
        need(ev["frames"]==48 and c["verify"]["admitted"] and all(v["coverage"]["dual_background_union_mask_equal"] for v in g["views"]))
        ev.update(represented_renderers=rows[i]["represented_renderers"],residual_exact_white_positions=sum(v["candidate"]["exact_white"] for v in g["views"]),bundle_admitted=True)
        results.append(ev)
    need([x["state"] for x in results]==["mixed_chromatic_and_black","not_visible_both_views","stable_white_to_chromatic"])
    need([(x["baseline_white_positions"],x["white_to_chromatic_positions"],x["white_to_black_positions"],x["residual_exact_white_positions"]) for x in results]==[(810,35,405,0),(0,0,0,0),(3704,2159,0,1266)])
    need(results[0]["reported_color_label_views"]==1 and results[0]["strict_no_black_color_views"]==0)
    need(results[2]["strict_no_black_color_views"]==2)
    all_attempted=third.EXCLUDED|set(third.EXPECTED);nxt=ledger.next_selection(rows,all_attempted)
    need(nxt==[10,11])
    return dict(status="RECONCILED_WM02_THIRD_TRANCHE_TERMINAL_RECEIPTS",source_run_id=RUN,source_conclusion="failure",source_failed_step=35,
        cases=results,frames_verified=144,selected_ordinals=list(third.EXPECTED),all_attempted_ordinals=sorted(all_attempted),next_unattempted_ordinals=nxt,
        admitted_pairs=3,visible_both_views_pairs=2,outcome_counts=dict(Counter(x["state"] for x in results)),
        same_acquisition_identity_audit=audit,source_free_reconciliation=True,actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_actual_receipts(self):reconcile(receipt())
    def test_legacy_gate_rejects_mixed(self):
        c=receipt()["case_observations"][0]
        with self.assertRaises(ValueError):second.detailed_evidence(RUN,4,c["prepare"],c["verify"],c["guest"])
    def test_mixed_not_strict(self):
        c=receipt()["case_observations"][0];q=second.detailed_evidence(RUN,4,c["prepare"],c["verify"],c["guest"],allow_mixed=True)
        self.assertEqual(q["state"],"mixed_chromatic_and_black");self.assertEqual(q["strict_no_black_color_views"],0)
    def test_tampered_partition_rejected(self):
        p=receipt();p["plan_observation"]["same_acquisition_identity_audit"]["case5_case6_distinct_mesh_keys"]=False
        with self.assertRaises(ValueError):reconcile(p)
    def test_missing_frame_rejected(self):
        p=receipt();p["case_observations"][2]["guest"]["private_frames"]=0
        with self.assertRaises(ValueError):reconcile(p)
    def test_tampered_black_rejected(self):
        p=receipt();p["case_observations"][0]["guest"]["views"][1]["coverage"]["baseline_white_to_candidate_black_same_pixel"]=0
        with self.assertRaises(ValueError):reconcile(p)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=reconcile(receipt()) if r.wasSuccessful() else dict(status="INCONCLUSIVE",source_run_id=RUN,source_free_reconciliation=True,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    q.update(controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_THIRD_TRANCHE_RECONCILE "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
