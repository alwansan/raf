"""Complete only the missing dual-background observation, with cross-run provenance.
Do not treat three successful cases plus an unobserved case as a complete run.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
need=coverage.need;load=coverage.load
MISSING=2
def history():
    coverage.history()
    a=load(Path("clients/WHITE_MESH/actual-47553958146.json"));q=a["observation"];b=a["missing_case_boot"]
    need(a["run_id"]==47553958146 and a["job_id"]==145779754925 and a["head_sha"]=="e2310a82c43d887c4e2b2d9be00b5cf28af25bd7" and a["conclusion"]=="failure" and a["authored_controls"]==36)
    need(q["observed_cases"]==3 and q["private_raster_frames_exact"]==144 and q["dual_background_union_equal_views"]==6 and q["baseline_only_union_pixels"]==q["candidate_only_union_pixels"]==0 and q["candidate_black_on_black_recovered"]==3385 and q["baseline_white_to_candidate_chromatic_same_pixel"]==599)
    need([x["case_index"] for x in q["cases"]]==list(range(4)) and [x["observed"] for x in q["cases"]]==[True,True,False,True])
    need(q["cases"][2]["transport_exit"]==1 and q["cases"][2]["verification_exit"]==2)
    need(b["phase"]=="app_ready" and b["exit"]==1 and b["ready_pulled"] is False and b["input_published"] is False and b["original_assets_loaded"] is False)
    for i in (0,1,3):
        c=a["cases"][i];row=q["cases"][i]
        need(c["case_index"]==i and c["status"]=="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA" and c["clean_exit"] is True and c["repeat_rollback_exact"] is True and c["private_raster_frames_exact"]==48 and c["actual_candidate_exposed_material_bindings_exact"] is True and c["black_background_historical_counters_exact"] is True)
        need(row["views"]==c["views"] and all(v["coverage"]["dual_background_union_mask_equal"] is True for v in c["views"]))
    return a

def admit(r,e):
    need(e["case_index"]==MISSING and e["transport_exit"]==e["verification_exit"]==0)
    need(r["case_index"]==MISSING and r["status"]=="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA" and r["actual_backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False and r["private_raster_frames_exact"]==48 and r["repeat_rollback_exact"] is True and r["clean_exit"] is True and r["four_input_byte_comparisons"] is True and r["layer_disabled_exact"] is True and r["actual_candidate_exposed_material_bindings_exact"] is True and r["actual_exposed_material_bindings_exact"] is True)
    need([v["view"] for v in r["views"]]==[0,1] and all(v["repeat_and_rollback_exact"] is True for v in r["views"]))
    return r["views"]

def aggregate(folder,out,run):
    o=dict(status="INCONCLUSIVE",phase="history",current_run_id=run,prior_run_id=47553958146,case_index=MISSING,observed_cases=0,white_mesh_repair_verified=False,actual_fragment_coverage_verified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    try:
        a=history();o["phase"]="missing_case"
        p=folder/"case2";e=load(p/"exit-safe.json");o["transport_exit"]=e["transport_exit"];o["verification_exit"]=e["verification_exit"]
        r=load(p/"runtime-verify.json");rows=admit(r,e)
        combined=[]
        for i in range(4):
            c=r if i==MISSING else a["cases"][i]
            combined.append(dict(case_index=i,evidence_run_id=run if i==MISSING else "47553958146-1",black_background_historical_counters_exact=c["black_background_historical_counters_exact"],views=c["views"]))
        views=[v for c in combined for v in c["views"]]
        o.update(status="OBSERVED_FOUR_SAMPLE_DUAL_BACKGROUND_ACROSS_TWO_RUNS",phase="complete",observed_cases=4,current_run_frames=48,prior_run_frames=144,combined_frames=192,cases=combined,dual_background_union_equal_views=sum(v["coverage"]["dual_background_union_mask_equal"] for v in views),baseline_only_union_pixels=sum(v["coverage"]["baseline_only_union"] for v in views),candidate_only_union_pixels=sum(v["coverage"]["candidate_only_union"] for v in views),candidate_black_on_black_recovered=sum(v["coverage"]["candidate_black_on_black_recovered"] for v in views),baseline_white_to_candidate_chromatic_same_pixel=sum(v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in views),baseline_white_to_candidate_unobserved=sum(v["coverage"]["baseline_white_to_candidate_unobserved"] for v in views),black_background_historical_counters_exact_cases=sum(c["black_background_historical_counters_exact"] is True for c in combined))
    except Exception as ex:o.update(failure_type=type(ex).__name__,failure_reason="private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COVERAGE_MISSING_CASE_BATCH "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_reject_previous_failed_case(self):
        a=history()
        with self.assertRaises(ValueError):admit(a["cases"][2],a["observation"]["cases"][2])
    def test_reject_wrong_case(self):
        a=history()
        with self.assertRaises(ValueError):admit(a["cases"][0],a["observation"]["cases"][0])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("authorize","aggregate"));p.add_argument("--folder",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="authorize":history();print("WM01_COVERAGE_MISSING_CASE_HISTORY=PASS");return 0
    return aggregate(a.folder,a.out,a.run_id)
if __name__=="__main__":raise SystemExit(main())
