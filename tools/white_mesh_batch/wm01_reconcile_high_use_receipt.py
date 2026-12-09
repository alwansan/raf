"""Source-free reconciliation of one historical raster reporting failure.

Do not mutate the historical receipts or relabel the original Actions run.
The two legacy records lack a run_id field. Their provenance is the pinned
actual job log extraction; the CI workflow independently checks its blob.
No private source, APK, shader, editor, emulator or raw raster is acquired.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_high_use_restored_scene_raster as high
need=high.need
RECEIPT=Path("clients/WHITE_MESH/actual-48205468649.json")
RUN="48205468649-1"
STATUS="OBSERVED_WM01_HIGH_USE_HISTORICAL_RASTER_RECONCILIATION"

def reconcile(p):
    need((p["run_id"],p["attempt"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"],p["failed_steps"])==(48205468649,1,147968149851,"a9bd6211b33117d07b79c067029a07c9560c4bfc","failure",129,31,[26]))
    need(p["receipt_origin"]=="exact_run_job_log_markers" and p["legacy_missing_run_id_fields"]==["full_verify","raster"])
    need(p["artifact"]==dict(id=16239712257,bytes=11747,sha256="92068ad197079ef6a0bbda2fe13e78b2010fcc0409436d5919272d81decc2355",digest_evidence="upload_log_and_api_metadata",zip_independently_opened=False))
    steps={r["number"]:r["conclusion"] for r in p["job_steps"]}
    need(len(steps)==len(p["job_steps"]) and sum(v=="success" for v in steps.values())==31 and {k for k,v in steps.items() if v=="failure"}=={26})
    need(all(steps[n]=="success" for n in (17,18,19,20,21,22,23,24,25,27,28)))
    s,f,b,q=(p[k] for k in ("source","full_verify","bundle","raster"))
    need(s["run_id"]==b["run_id"]==p["prepare"]["run_id"]==p["aggregate_failure"]["run_id"]==RUN)
    need(p["aggregate_failure"]["status"]=="INCONCLUSIVE" and p["aggregate_failure"]["failure_type"]=="KeyError")
    need("run_id" not in f and "run_id" not in q)
    # Only these exact log-derived historical records may use the enclosing
    # job identity. Keep the original dictionaries unmodified.
    o={}
    high.validate_receipts(s,dict(f,run_id=RUN),b,dict(q,run_id=RUN),RUN,o)
    need(o["strict_original_geometry_admitted"] and o["stable_contribution_mask_views"]==2 and o["conservative_color_evidence_views"]==2)
    need(o["conservative_white_to_chromatic_positions"]==38 and o["white_to_black_positions"]==o["candidate_magenta_like_positions"]==0)
    need([v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in o["views"]]==[35,3])
    need(all(v["coverage"]["baseline_white_to_candidate_unobserved"]==0 for v in o["views"]))
    return dict(o,status=STATUS,historical_run_id=RUN,historical_job_id=p["job_id"],historical_workflow_conclusion="failure",historical_raster_step_success=True,reporting_failure="legacy_missing_run_id",legacy_run_id_binding="pinned_exact_job_log_extraction",historical_receipts_mutated=False,artifact_zip_independently_opened=False,new_android_run=False,private_source_acquired=False,game_runtime=False,physical_phone=False,production_modified=False,XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):self.p=json.loads(RECEIPT.read_text())
    def test_exact_historical_result(self):
        q=reconcile(self.p);self.assertEqual(q["conservative_white_to_chromatic_positions"],38)
        self.assertNotIn("run_id",self.p["full_verify"]);self.assertNotIn("run_id",self.p["raster"])
    def test_mismatched_or_fabricated_identity_rejected(self):
        for k,v in (("job_id",0),("head_sha","other"),("conclusion","success"),("failed_steps",[])):
            with self.subTest(k=k),self.assertRaises(ValueError):reconcile(dict(self.p,**{k:v}))
        for k in ("full_verify","raster"):
            with self.subTest(k=k),self.assertRaises(ValueError):reconcile(dict(self.p,**{k:dict(self.p[k],run_id=RUN)}))
    def test_raster_failure_not_reporting_failure(self):
        p=dict(self.p,job_steps=[dict(s,conclusion="failure") if s["number"]==24 else s for s in self.p["job_steps"]])
        with self.assertRaises(ValueError):reconcile(p)

def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);a.add_argument("--run-id",required=True);args=a.parse_args()
    result=reconcile(json.loads(RECEIPT.read_text()));result["reconciliation_run_id"]=args.run_id
    args.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_HISTORICAL_RASTER_RECONCILIATION "+json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":raise SystemExit(main())
