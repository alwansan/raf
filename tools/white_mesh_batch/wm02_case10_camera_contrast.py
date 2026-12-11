"""Camera-only counterfactual for final-tranche case10's two empty views.
Reconcile the actual historical receipts; keep geometry/material fixed;
same-run original mode must reproduce historical counts exactly. The
opposite mode may prove visibility only, not game or root-cause parity.
"""
import argparse,contextlib,copy,hashlib,json,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_camera_direction_contrast as camera
from tools.white_mesh_batch import wm02_case10_receipt_rejoin as receipt_rejoin
from tools.white_mesh_batch import wm02_active_final_tranche as final
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as stage
need=trial.need;load=trial.load
CASE=10;CASES=(10,);HISTORY="48398609229-1"
MODES=(0,1)

def empty_gate(g):
    need(g["case_index"]==CASE and g["run_id"]==HISTORY and g["status"]==guest.STATUS and g["phase"]=="complete")
    need(g["private_frames"]==48 and g["actual_exposed_slots_exact"]==15 and g["actual_scene_loads"]==3)
    need(g["baseline_visible_views"]==g["candidate_visible_views"]==g["stable_white_to_chromatic_views"]==0 and not g["android_runtime_draw_verified"])
    need([v["view"] for v in g["views"]]==[0,1])
    for v in g["views"]:
        c=v["coverage"];need(v["classification"]=="EMPTY_CONTRIBUTION_ARM" and c["baseline_union"]==c["candidate_union"]==0)
        need(c["dual_background_union_mask_equal"] and v["repeat_and_rollback_exact"])
        need(v["baseline"]["exact_white"]==v["candidate"]["chromatic"]==0)
    return g

def history():
    old,_=final.history()
    raw=Path("clients/WHITE_MESH/actual-48398609229.json").read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="e9f4fcca1a2de822cd9b099e7b9e3eb0aa091747")
    p=json.loads(raw);s=p["stage_observation"];q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(48398609229,148658520501,"cf2b2628d9b3dbb49d83d8705a2a44d2f99c53fe","success",37,58))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16336273403 and p["artifact"]["sha256"]=="920081e938829bb1690f35588a5e317a8d0d1b4b38665dc915df0800702a96e9")
    need(q["run_id"]==s["wm02_active_batch_run_id"]==HISTORY and q["status"]=="OBSERVED_WM02_FINAL_TRANCHE" and q["selected_ordinals"]==[10,11] and q["admitted_pairs"]==2 and q["frames_verified"]==96)
    need(q["all_attempted_ordinals"]==list(range(1,12)) and q["next_unattempted_ordinals"]==[] and q["untouched_ready_pairs"]==0 and not q["game_runtime"] and not q["all_original_renderers_repaired"])
    need([x["ordinal"] for x in p["case_observations"]]==[10,11])
    c=p["case_observations"][0]
    e=final.evidence(HISTORY,CASE,c["prepare"],c["verify"],c["guest"])
    need(e=={k:v for k,v in q["cases"][0].items() if k!="represented_renderers"} and e["state"]=="not_visible_both_views" and e["frames"]==48)
    guest.admission(c["verify"],HISTORY)
    ledger.compare_scope(old,s,final.HISTORY,HISTORY)
    return s,empty_gate(c["guest"])

def choose(s,rows):
    old,_=history();safe=ledger.compare_scope(old,s,HISTORY,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    r=safe[CASE];need(r["status"]=="packet_ready" and (r["depth"],r["documents"],r["files"],r["textures"],r["slots"],r["represented_renderers"],r["material_rank"])==(10,22,14,3,5,1,5))
    return [CASE]

def specialize(s):
    s=camera.specialize(s)
    return stage.replace(s,"(q.case_index==3||q.case_index==7)&&(q.diagnostic_camera_mode==0||q.diagnostic_camera_mode==1)","q.case_index==10&&(q.diagnostic_camera_mode==0||q.diagnostic_camera_mode==1)")

def stage_player(out):
    history();trial.stage_player(out)
    p=out/stage.PLAYER;p.write_text(specialize(p.read_text()))

def case_gate(a):
    _,i=trial.case_projection(a,selection=choose)
    need(i==CASE and a.trial==1)
    return i

def aggregate(a,o):
    i=case_gate(a);_,old=history()
    p=load(a.original_guest/"input.json");q=load(a.opposite_guest/"input.json")
    camera.compare_packets(p,q,i,a.run_id,allowed_cases=CASES)
    v=load(a.original_verify);w=load(a.opposite_verify)
    need(v["run_id"]==w["run_id"]==a.run_id)
    # Rejoin the actual private inputs, transport and frame hashes, not only
    # two safe summaries that happen to have the same run ID.
    o["phase"]="case10_private_receipt_rejoin"
    apk0=receipt_rejoin.rejoin(a.original_guest,p,v,a.run_id,0,
        measure=guest.raster.measure,check_arm=guest.check_arm)
    apk1=receipt_rejoin.rejoin(a.opposite_guest,q,w,a.run_id,1,
        measure=guest.raster.measure,check_arm=guest.check_arm)
    receipt_rejoin.same_apk(apk0,apk1)
    o.update(camera.classify(i,old,v,w,allowed_cases=CASES))
    o.update(historical_final_tranche_authenticated=True,
        cross_mode_apk_receipt_digest_exact=True,private_raster_summaries_recomputed=True)

class Controls(unittest.TestCase):
    def test_history_and_singleton(self):
        s,g=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[10]);self.assertEqual(g["baseline_visible_views"],0)
    def test_no_relabel_empty(self):
        _,g=history();z=copy.deepcopy(g);z["views"][0]["coverage"]["candidate_union"]=1
        with self.assertRaises(ValueError):empty_gate(z)
    def test_specialized_player(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/"stage";stage_player(d);s=(d/stage.PLAYER).read_text()
            self.assertIn("q.case_index==10&&(q.diagnostic_camera_mode==0||q.diagnostic_camera_mode==1)",s)
            self.assertIn("arm.camera_bounds_inside_frustum_views++",s)
            self.assertIn("stream.Length==48L*Size*Size*4",s)
    def test_same_inputs_and_wrong_case_rejected(self):
        p=dict(run_id="1-1",case_index=CASE,diagnostic_camera_mode=0,arms=[dict(file=x,sha256="a") for x in ("a","b","c")])
        q=copy.deepcopy(p);q["diagnostic_camera_mode"]=1
        camera.compare_packets(p,q,CASE,"1-1",allowed_cases=CASES)
        with self.assertRaises(ValueError):camera.compare_packets(p,q,CASE,"1-1")
        q["arms"][0]["sha256"]="b"
        with self.assertRaises(ValueError):camera.compare_packets(p,q,CASE,"1-1",allowed_cases=CASES)
    def test_no_false_recovery(self):
        _,old=history();a=copy.deepcopy(old);b=copy.deepcopy(old)
        for x,m in ((a,0),(b,1)):
            x.update(diagnostic_camera_mode=m,camera_bounds_inside_frustum_views=6,camera_pose_exact_views=6)
        z=camera.classify(CASE,old,a,b,allowed_cases=CASES)
        self.assertEqual(z["both_visibility_recovered_views"],0);self.assertFalse(z["white_mesh_repair_verified"])
        b["camera_pose_exact_views"]=5
        with self.assertRaises(ValueError):camera.classify(CASE,old,a,b,allowed_cases=CASES)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage-player","select","prepare-case","verify-case","prepare-guest","verify-guest","aggregate"))
    for k in ("out","stage","plan","router-verify","prepare","guest","bundle-verify","aba-prepare","build","thread","apk","decoder","player-stage","original-guest","opposite-guest","original-verify","opposite-verify"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--trial",type=int,default=1);p.add_argument("--camera-mode",type=int,choices=MODES);a=p.parse_args()
    if a.mode=="stage-player":stage_player(a.player_stage);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=CASE,actual_guest_draw=False,android_runtime_draw_verified=False,
        game_runtime=False,white_mesh_repair_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_CASE10_CAMERA_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                history()
                if a.mode=="select":trial.select(a,o,selection=choose)
                elif a.mode=="prepare-case":trial.prepare_case(a,o,selection=choose)
                elif a.mode=="verify-case":trial.verify_case(a,o,selection=choose)
                elif a.mode=="aggregate":aggregate(a,o)
                else:
                    i=case_gate(a);need(a.camera_mode in MODES)
                    need(load(a.bundle_verify)["case_index"]==load(a.aba_prepare)["case_index"]==i)
                    if a.mode=="prepare-guest":
                        guest.prepare(a,case_index=i,camera_mode=a.camera_mode)
                        o.update(status="PREPARED_WM02_CAMERA_GUEST",phase="complete",diagnostic_camera_mode=a.camera_mode)
                    else:guest.verify(a,o,case_index=i,camera_mode=a.camera_mode)
        except Exception as ex:o.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_CASE10_CAMERA_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_CASE10_CAMERA_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,"PREPARED_WM02_CAMERA_GUEST",guest.STATUS,"OBSERVED_WM02_CAMERA_DIRECTION_CONTRAST") else 2
if __name__=="__main__":raise SystemExit(main())
