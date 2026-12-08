"""Remaining fifth-cohort Android schema2 census; no raw hashes/values leave runner."""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_fifth_route_specialization_actual as actual
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_route_specialization_observer as spec
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as receipts
need=actual.need
CASE0_PIN="4780cd4a187aa80eb30931c02cfbc9a6b8ba2b62"
PRIOR_PIN="09d376490078bdf836f771ac46aaf65c75ec226f"
TARGETS=(1,2)

def history():
    prior_case0=actual.history()
    p=receipts.read(48088059007,CASE0_PIN);q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48088059007,147553893931,"6cf66af277c71b6f3c42e5dc730de67790f73514","success",35))
    need(p["artifact"]["log_and_api_metadata_agree"] is p["source_free_player_build_verified"] is p["android_schema2_compile_verified"] is True)
    need(q["status"]=="OBSERVED_FIFTH_SPECIALIZATION_PROGRAM_CENSUS" and q["phase"]=="complete" and q["case_index"]==0 and q["run_id"]=="48088059007-1")
    need((q["layer_off_on_frames_exact"],q["physical_frames"],q["marker_windows"],q["catalog_keys"],q["draw_records"],q["full_observed_program_aba_views"])==(48,96,24,564,12,2))
    need(q["actual_guest"] is q["full_observed_program_aba_verified"] is q["historical_raster_metrics_exact"] is q["both_clean_exit"] is True and q["reason_counts"]=={})
    need(q["game_runtime"] is q["original_module_identity_verified"] is q["original_specialized_machine_code_verified"] is q["full_pipeline_identity_verified"] is False)
    need(all(v["full_observed_program_aba"] and v["baseline_rollback_full_draw_signature_exact"] and v["baseline_raw_catalog_route"]["matching_keys"]==0 and v["candidate_unspecialized"] and v["candidate_route"]["unique_diagnostic_key"] for v in q["views"]))
    p=receipts.read(48025310191,PRIOR_PIN);q=p["observation"]
    need((p["run_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48025310191,"7b00393f687ef968a4a7299ec78863edd6735677","success",35))
    need(q["case_count"]==3 and q["view_count"]==6 and q["full_aba_pair_evidence_views"]==0 and q["unique_candidate_key_views"]==6)
    need([c["case_index"] for c in q["cases"]]==[0,1,2] and q["cases"][0]["views"]==prior_case0)
    for c in q["cases"]:
        need(c["layer_off_on_frames_exact"]==48 and c["catalog_keys"]==564 and c["historical_raster_metrics_exact"] and c["both_clean_exit"])
        need(len(c["views"])==2 and all(v["candidate_route"]["unique_diagnostic_key"] and v["baseline"]["status"]==v["rollback"]["status"]=="WINDOW_CONTAINS_UNRESOLVED_COMMANDS" for v in c["views"]))
    return {i:q["cases"][i]["views"] for i in TARGETS}

def stage_census(windows,index_count,specs,reverse):
    # A is the Unity engine redirect baseline, not the preserved source-PC shader.
    # Count membership in B's raw catalog; no hash or shader name is published.
    need(sum(len(v) for v in reverse.values())==len(specs))
    all_keys=[k for keys in reverse.values() for k in keys]
    need(len(all_keys)==len(set(all_keys)) and set(all_keys)==set(specs))
    pairs={a:[] for a in actual.ARMS};rows=[]
    for i in range(2):
        row=dict(view=i)
        for a in actual.ARMS:
            _,p=contract.isolate(windows,f"{a}v{i}",index_count)
            pairs[a].append(p)
            if p is None:
                row[a]=dict(observed=False);continue
            v,f=spec.raw_pair(p)
            nv=sum(len(keys) for pair,keys in reverse.items() if pair[0]==v)
            nf=sum(len(keys) for pair,keys in reverse.items() if pair[1]==f)
            np=len(reverse.get((v,f),[]))
            need(0<=np<=min(nv,nf)<=len(specs))
            row[a]=dict(observed=True,vertex_raw_matching_keys=nv,fragment_raw_matching_keys=nf,raw_pair_matching_keys=np,stage_membership_not_program_identity=True)
        rows.append(row)
    same={}
    for a,pp in pairs.items():
        same[a]=dict(both_views_observed=all(p is not None for p in pp),
            raw_pair_exact_across_views=all(p is not None for p in pp) and spec.raw_pair(pp[0])==spec.raw_pair(pp[1]),
            mapped_program_pair_exact_across_views=all(p is not None for p in pp) and pp[0]==pp[1])
    return dict(views=rows,cross_view=same,baseline_is_engine_redirect=True,raw_membership_only=True,private_hashes_exported=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage_membership(self):
        w,s,r,k,e=actual.Controls().fixture()
        # A vertex is present individually under a second catalog key; A pair is absent.
        s[(0,1)]=dict(declared={"X"},full_key={"X"},diagnostic=False)
        r[("ov","other")]=[(0,1)]
        q=stage_census(w,12,s,r)
        self.assertEqual(q["views"][0]["a0"]["vertex_raw_matching_keys"],1)
        self.assertEqual(q["views"][0]["a0"]["fragment_raw_matching_keys"],0)
        self.assertEqual(q["views"][0]["a0"]["raw_pair_matching_keys"],0)
        self.assertTrue(q["cross_view"]["a0"]["mapped_program_pair_exact_across_views"])
        self.assertNotIn("ov",json.dumps(q))
    def test_unresolved_and_changed_specialization(self):
        w,s,r,k,e=actual.Controls().fixture()
        for x in ("d","r"):
            z=w[f"a0v0{x}"][0];w[f"a0v0{x}"]=[(*z[:3],None,*z[4:6])]
            z=w[f"a1v0{x}"][0];w[f"a1v0{x}"]=[(*z[:3],(("ov",((7,"03000000"),)),z[3][1]),*z[4:])]
        q=stage_census(w,12,s,r)
        self.assertFalse(q["views"][0]["a0"]["observed"])
        self.assertFalse(q["cross_view"]["a0"]["raw_pair_exact_across_views"])
        self.assertTrue(q["cross_view"]["a1"]["raw_pair_exact_across_views"])
        self.assertFalse(q["cross_view"]["a1"]["mapped_program_pair_exact_across_views"])
    def test_duplicate_reverse_rejected(self):
        w,s,r,k,e=actual.Controls().fixture()
        r[("ov","of")]=[(0,0)]
        with self.assertRaises(ValueError):stage_census(w,12,s,r)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","verify"))
    for k in ("out","baseline","observed","bundle-verify","build","thread","apk","layer","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=a.case_index,actual_guest=False,original_specialization_capture_observed=False,full_observed_program_aba_verified=False,original_module_identity_verified=False,actual_engine_selected_module_pairs_verified=False,original_specialized_machine_code_verified=False,full_pipeline_identity_verified=False,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_REMAINING_SPECIALIZATION_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            h=history();need(a.case_index in TARGETS)
            actual.verify_case(a,o,h[a.case_index],extra_attribution=stage_census)
            o["status"]="OBSERVED_REMAINING_FIFTH_SPECIALIZATION_CENSUS"
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_REMAINING_SPECIALIZATION "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_REMAINING_SPECIALIZATION_CONTROLS","OBSERVED_REMAINING_FIFTH_SPECIALIZATION_CENSUS") else 2
if __name__=="__main__":raise SystemExit(main())
