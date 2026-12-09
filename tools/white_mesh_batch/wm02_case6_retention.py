"""Independently authenticate case6's actual default-policy rejection.
Reuse the case5 reversible compiler experiment, not its case identity or proof.
Only ordinal6 may be prepared, verified, or admitted to the Android guest.
"""
import argparse,contextlib,json,unittest,copy
from pathlib import Path
from tools.white_mesh_batch import wm02_case5_retention as retention
from tools.white_mesh_batch import wm02_active_second_tranche as second
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger

need=trial.need;load=trial.load
CASE=6;TRIAL=1;HISTORY="48364787318-1"
RECEIPTS=Path("clients/WHITE_MESH")

def validate_rejection(p):
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48364787318,148527772394,"202e67bd82e76cec615aedbbed61bf393fb20577","success",42,40))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16317601366 and
        p["artifact"]["sha256"]=="876824156f0ba45fe09a0769a6376c8def2887f87ebce626930369363d0e3fa0")
    plan=p["plan_observation"];q=p["observation"];s=p["stage_observation"]
    need(plan["run_id"]==q["run_id"]==s["wm02_active_batch_run_id"]==HISTORY)
    need(plan["selected_ordinals"]==q["selected_ordinals"]==[3,6,7] and q["frames_verified"]==96)
    need(q["status"]=="OBSERVED_WM02_SECOND_TRANCHE" and not q["game_runtime"] and not q["white_mesh_repair_verified"])
    need(q["all_attempted_ordinals"]==[1,2,3,5,6,7] and q["untouched_ready_pairs"]==5)
    need([x["ordinal"] for x in p["case_observations"]]==[3,6,7])
    c=p["case_observations"][1];v=c["verify"];pr=c["prepare"]
    need(c["ordinal"]==pr["case_index"]==v["case_index"]==CASE and pr["run_id"]==v["run_id"]==HISTORY)
    need(not c["guest"] and pr["material_pointer_only_patch"] and pr["reference_catalog_pairs"]==31)
    ev=second.detailed_evidence(HISTORY,CASE,pr,v,c["guest"])
    need(ev["state"]=="bundle_unproved" and ev["frames"]==0)
    agg=q["cases"][1];need(agg["ordinal"]==CASE and agg["state"]==ev["state"] and agg["frames"]==0 and not agg["bundle_admitted"])
    need(v["phase"]=="serialized_arm_discrepancy" and not v["admitted"] and v["editor_aba_arms_built"]==3 and v["editor_aba_original_files_restored"])
    checks=v["binary_checks"]
    need([x["name"] for x in checks]==["A","B","A_rollback"] and [x["check"] for x in checks]==["complete","binary_shader_catalog","complete"])
    need(checks[1]["candidate_pass_states_exact_except_program_id"]==4)
    rows=v["candidate_scene_compiler_callbacks"]
    need([x["pass_ordinal"] for x in rows]==[0,1,2,3])
    vertex=[x["rows"][0] for x in rows]
    need(all(x["stage"]=="Vertex" and not x["removed_original"] and not x["non_vulkan_rows"] and not x["unexpected_kept"] for x in vertex))
    need([x["kept_distinct"] for x in vertex]==[4,13,4,2] and [x["missing_original"] for x in vertex]==[4,0,4,0])
    safe=s["wm02_active_batch_cases"][CASE]
    need(safe==dict(depth=9,documents=20,files=14,material_rank=2,ordinal=6,represented_renderers=1,slots=5,source_top_pixels_exact=True,status="packet_ready",textures=3))
    return s

def history():
    second.actual_history()
    p=load(RECEIPTS/"actual-48364787318.json");s=validate_rejection(p)
    old,_=second.history()
    ledger.compare_scope(old,s,second.HISTORY,HISTORY)
    prior=load(RECEIPTS/"actual-48361224264.json");q=prior["observation"]
    need((prior["run_id"],prior["job_id"],prior["head_sha"],prior["conclusion"],prior["successful_steps"],prior["authored_controls"])==
        (48361224264,148518245904,"c2421cdef4f9d074751e1fd8b04eb2ca0a62755b","success",25,39))
    need(prior["cleanup_success"] and prior["artifact"]["log_api_match"] and q["case_index"]==5)
    need(q["actual_case5_retention_observed"] and q["instancing_axis_causal_discriminator"] and q["retention_effect_proven"] and q["admitted"])
    need(q["default_missing"]==q["restored_missing"]==[4,0,4,0] and q["keep_all_kept"]==[8,13,8,2])
    need(q["settings_restored"] and q["graphics_file_bytes_restored"] and not q["game_runtime"])
    return s

def choose(s,rows):
    old=history()
    safe=ledger.compare_scope(old,s,HISTORY,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    need(safe[CASE]["status"]=="packet_ready")
    return [CASE]

def scope_gate(a):
    s,i=trial.case_projection(a,selection=choose)
    need(i==CASE and a.trial==TRIAL)
    need((s["wm02_active_packet_depth"],s["wm02_active_packet_texture_count"],s["wm02_active_packet_files"],s["wm02_active_packet_retained_documents"])==(9,3,14,20))
    return s

def prepare(a,o):
    scope_gate(a)
    retention.prepare_scoped(a,o,CASE,selection=choose)

def verify(a,o):
    s=scope_gate(a)
    retention.verify_scoped(a,o,s,CASE)
    # Do not infer causality from the previous case: inspect this case's own material,
    # callback key axis, restored file hash and full actual serialized catalogs.
    o["actual_case6_retention_observed"]=True
    need(o["instancing_axis_causal_discriminator"] and o["retention_effect_proven"] and o["admitted"])
    need(o["original_saved_instancing_exact"] and o["settings_restored"] and o["graphics_file_bytes_restored"])
    need(o["recovered_keys_by_pass"]==[4,0,4,0] and o["keep_all_kept"]==[8,13,8,2])

def guest_gate(a):
    scope_gate(a)
    v=load(a.bundle_verify)
    need(v["case_index"]==CASE and v["run_id"]==a.run_id and v["actual_case6_retention_observed"])
    need(v["instancing_axis_causal_discriminator"] and v["retention_keep_all_catalog_exact"] and v["admitted"])

class Controls(unittest.TestCase):
    def test_actual_rejection_and_independent_reference(self):
        self.assertEqual(history()["wm02_active_batch_run_id"],HISTORY)
    def test_only_case6_selected(self):
        s=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[6])
    def test_scope_drift_rejected(self):
        s=copy.deepcopy(history());s["wm02_active_batch_cases"][CASE]["textures"]=4
        with self.assertRaises(ValueError):choose(s,s["wm02_active_batch_cases"])
    def test_historical_admission_or_guest_cannot_be_relabelled(self):
        p=load(RECEIPTS/"actual-48364787318.json")
        p["case_observations"][1]["verify"]["admitted"]=True
        with self.assertRaises(ValueError):validate_rejection(p)
        p=load(RECEIPTS/"actual-48364787318.json");p["case_observations"][1]["guest"]={"status":"OBSERVED"}
        with self.assertRaises(ValueError):validate_rejection(p)
    def test_missing_axis_must_be_observed(self):
        p=load(RECEIPTS/"actual-48364787318.json")
        p["case_observations"][1]["verify"]["candidate_scene_compiler_callbacks"][0]["rows"][0]["removed_original"]=4
        with self.assertRaises(ValueError):validate_rejection(p)
    def test_shared_editor_and_default_api_unchanged(self):
        self.assertEqual((retention.CASE,retention.TRIAL),(5,3))
        retention.Controls().test_editor_setting_only_and_restore()
        retention.Controls().test_exact_missing_axis_and_retention()
        retention.Controls().test_no_waiver_on_missing_or_removed()

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","select","prepare","verify","prepare-guest","verify-guest"))
    for k in ("out","stage","plan","router-verify","prepare","decoder","bundle-verify","aba-prepare","guest","build","thread","apk"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--trial",type=int,default=TRIAL);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=CASE,actual_case6_retention_observed=False,actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_CASE6_RETENTION_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                history()
                if a.mode=="select":
                    trial.select(a,o,selection=choose);need(o["selected_ordinals"]==[CASE])
                elif a.mode=="prepare":prepare(a,o)
                elif a.mode=="verify":verify(a,o)
                else:
                    guest_gate(a);trial.guest_case(a,o,a.mode=="prepare-guest",selection=choose)
        except Exception as ex:o.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_CASE6_RETENTION_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_CASE6_RETENTION_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,"PREPARED_WM02_BATCH_GUEST",trial.guest.STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
