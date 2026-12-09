"""Camera-only counterfactual for the admitted but empty-view cases 3 and 7.

Preserve the exact two-view, 48-frame protocol for each mode. Mode zero uses
the historic directions; mode one negates them. Same-run inputs may differ
only in this explicit selector. No shader/material edits or repair claim.
"""
import argparse,contextlib,copy,json,math,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_second_tranche as second
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior

need=trial.need;load=trial.load
CASES=(3,7);HISTORY="48364787318-1"
MODES=(0,1)
DIRECTIONS=((1,1,-2),(-2,1,1))

def history():
    second.actual_history()
    p=load(Path("clients/WHITE_MESH/actual-48364787318.json"))
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48364787318,148527772394,"202e67bd82e76cec615aedbbed61bf393fb20577","success",42,40))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16317601366)
    need(p["artifact"]["sha256"]=="876824156f0ba45fe09a0769a6376c8def2887f87ebce626930369363d0e3fa0")
    s=p["stage_observation"];q=p["observation"];plan=p["plan_observation"]
    need(s["wm02_active_batch_run_id"]==q["run_id"]==plan["run_id"]==HISTORY)
    need(plan["selected_ordinals"]==q["selected_ordinals"]==[3,6,7] and q["frames_verified"]==96)
    need(q["status"]=="OBSERVED_WM02_SECOND_TRANCHE" and not q["game_runtime"])
    need(q["outcome_counts"]=={"not_visible_both_views":2,"bundle_unproved":1})
    need([x["ordinal"] for x in p["case_observations"]]==[3,6,7])
    result={}
    for i in CASES:
        c=next(x for x in p["case_observations"] if x["ordinal"]==i);g=c["guest"]
        e=second.detailed_evidence(HISTORY,i,c["prepare"],c["verify"],g)
        need(e["state"]=="not_visible_both_views" and e["frames"]==48 and c["verify"]["admitted"])
        u=[(v["coverage"]["baseline_union"],v["coverage"]["candidate_union"]) for v in g["views"]]
        need(u==([(1453,1453),(0,0)] if i==3 else [(0,0),(0,0)]))
        need(not g["android_runtime_draw_verified"])
        result[i]=g
    old,_=second.history();ledger.compare_scope(old,s,second.HISTORY,HISTORY)
    return s,result

def choose(s,rows):
    old,_=history();safe=ledger.compare_scope(old,s,HISTORY,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    need(all(safe[i]["status"]=="packet_ready" for i in CASES))
    return list(CASES)

def specialize(s):
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r("public int layer,case_index,depth,vertex_count,index_count;","public int layer,case_index,depth,vertex_count,index_count,diagnostic_camera_mode;")
    r("public int case_index,guest_api,width=128,height=128,failure_line;","public int case_index,guest_api,width=128,height=128,failure_line,diagnostic_camera_mode;")
    r("public int hierarchy_depth,shader_names_exact,","public int camera_bounds_inside_frustum_views,camera_pose_exact_views,hierarchy_depth,shader_names_exact,")
    r("r.run_id=q.run_id;r.case_index=q.case_index;","r.run_id=q.run_id;r.case_index=q.case_index;r.diagnostic_camera_mode=q.diagnostic_camera_mode;Need((q.case_index==3||q.case_index==7)&&(q.diagnostic_camera_mode==0||q.diagnostic_camera_mode==1));")
    r("cam.transform.position=b.center+Directions[v].normalized*(rad*3+1);cam.transform.LookAt(b.center,Vector3.up);",
      """var direction=Directions[v].normalized*(q.diagnostic_camera_mode==0?1f:-1f);
        var expectedPosition=b.center+direction*(rad*3+1);
        cam.transform.position=expectedPosition;cam.transform.LookAt(b.center,Vector3.up);
        Need(Vector3.Distance(cam.transform.position,expectedPosition)<=Mathf.Max(1e-5f,rad*1e-6f)&&Vector3.Dot(cam.transform.forward,-direction)>.99999f);
        arm.camera_pose_exact_views++;
        for(int sx=-1;sx<=1;sx+=2)for(int sy=-1;sy<=1;sy+=2)for(int sz=-1;sz<=1;sz+=2){
          var corner=b.center+Vector3.Scale(b.extents,new Vector3(sx,sy,sz));var p=cam.WorldToViewportPoint(corner);
          Need(!Single.IsNaN(p.x)&&!Single.IsInfinity(p.x)&&!Single.IsNaN(p.y)&&!Single.IsInfinity(p.y)&&!Single.IsNaN(p.z)&&!Single.IsInfinity(p.z)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1&&p.z>=cam.nearClipPlane&&p.z<=cam.farClipPlane);
        }
        arm.camera_bounds_inside_frustum_views++;""")
    return s

def stage_player(out):
    history();trial.stage_player(out)
    p=out/prior.PLAYER;p.write_text(specialize(p.read_text()))

def case_gate(a):
    _,i=trial.case_projection(a,selection=choose);need(i in CASES)
    return i

def compare_packets(p,q,i,run,*,allowed_cases=CASES):
    need(allowed_cases in (CASES,(8,),(10,)))
    need(i in allowed_cases and p["run_id"]==q["run_id"]==run and p["case_index"]==q["case_index"]==i)
    need(type(p["diagnostic_camera_mode"]) is int and type(q["diagnostic_camera_mode"]) is int)
    need((p["diagnostic_camera_mode"],q["diagnostic_camera_mode"])==MODES)
    need({k:v for k,v in p.items() if k!="diagnostic_camera_mode"}=={k:v for k,v in q.items() if k!="diagnostic_camera_mode"})
    need(len(p["arms"])==3 and len({x["file"] for x in p["arms"]})==3)

def classify(i,old,a,b,*,allowed_cases=CASES):
    need(allowed_cases in (CASES,(8,),(10,)))
    need(i in allowed_cases and all(x["case_index"]==i and x["status"]==guest.STATUS and x["phase"]=="complete" for x in (a,b)))
    need(a["run_id"]==b["run_id"] and (a["diagnostic_camera_mode"],b["diagnostic_camera_mode"])==MODES)
    for x in (a,b):
        need(x["private_frames"]==48 and x["actual_scene_loads"]==3 and x["actual_exposed_slots_exact"]==15)
        need(x["camera_bounds_inside_frustum_views"]==x["camera_pose_exact_views"]==6)
        need(all(x[k] is True for k in ("all_bindings_stable","exact_repeat_rollback","transport_clean_exit","transport_four_input_byte_comparisons")))
        need(x["backend"]=="Vulkan" and x["guest_api"]==30 and x["device_family"]=="lavapipe")
        need(all(x[k] is False for k in ("game_runtime","white_mesh_repair_verified","XAPK")))
        need([v["view"] for v in x["views"]]==[0,1])
    need(a["views"]==old["views"])
    rows=[]
    for x,y in zip(a["views"],b["views"],strict=True):
        u=x["coverage"];v=y["coverage"];empty=u["baseline_union"]==u["candidate_union"]==0
        rows.append(dict(view=x["view"],original_empty_both=empty,opposite_baseline_union=v["baseline_union"],
            opposite_candidate_union=v["candidate_union"],opposite_white_to_chromatic=v["baseline_white_to_candidate_chromatic_same_pixel"],
            opposite_white_to_black=v["baseline_white_to_candidate_black_same_pixel"],
            opposite_white_to_unobserved=v["baseline_white_to_candidate_unobserved"],
            opposite_mask_equal=v["dual_background_union_mask_equal"],opposite_classification=y["classification"],
            baseline_visibility_recovered=empty and v["baseline_union"]>0,
            both_visibility_recovered=empty and v["baseline_union"]>0 and v["candidate_union"]>0))
    return dict(status="OBSERVED_WM02_CAMERA_DIRECTION_CONTRAST",case_index=i,run_id=a["run_id"],
        private_frames=96,original_view_counts_exact=True,geometry_and_material_inputs_exact=True,
        camera_only_selector_changed=True,all_12_bounds_checks=True,rows=rows,
        baseline_visibility_recovered_views=sum(x["baseline_visibility_recovered"] for x in rows),
        both_visibility_recovered_views=sum(x["both_visibility_recovered"] for x in rows),
        backface_culling_cause_verified=False,original_camera_parity_verified=False,
        game_runtime=False,white_mesh_repair_verified=False,XAPK=False)

def aggregate(a,o):
    i=case_gate(a);_,h=history()
    p=load(a.original_guest/"input.json");q=load(a.opposite_guest/"input.json")
    compare_packets(p,q,i,a.run_id)
    v=load(a.original_verify);w=load(a.opposite_verify)
    need(v["run_id"]==w["run_id"]==a.run_id)
    o.update(classify(i,h[i],v,w))

class Controls(unittest.TestCase):
    def test_history(self):
        s,h=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[3,7]);self.assertEqual(set(h),set(CASES))
    def test_player_changes_only_camera_context(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/"stage";trial.stage_player(d);old=(d/prior.PLAYER).read_text();new=specialize(old)
            self.assertIn("Directions[v].normalized*(q.diagnostic_camera_mode==0?1f:-1f)",new)
            self.assertIn("cam.WorldToViewportPoint(corner)",new)
            self.assertIn("camera_bounds_inside_frustum_views++",new)
            self.assertIn("cam.orthographicSize=rad*1.25f",new)
            self.assertEqual(old.count('view.frames.Add(Capture('),new.count('view.frames.Add(Capture('))
            self.assertIn("stream.Length==48L*Size*Size*4",new)
            self.assertNotIn("mr.sharedMaterials=",new)
    def test_packet_only_selector(self):
        p=dict(run_id="1-1",case_index=3,diagnostic_camera_mode=0,arms=[dict(file=f,sha256="a") for f in ("a","b","c")])
        q=copy.deepcopy(p);q["diagnostic_camera_mode"]=1
        compare_packets(p,q,3,"1-1")
        q["arms"][1]["sha256"]="b"
        with self.assertRaises(ValueError):compare_packets(p,q,3,"1-1")
    def test_no_false_visibility_on_empty_or_black(self):
        _,h=history();old=h[7];a=copy.deepcopy(old);b=copy.deepcopy(old)
        for x,m in ((a,0),(b,1)):
            x.update(diagnostic_camera_mode=m,camera_bounds_inside_frustum_views=6,camera_pose_exact_views=6)
        z=classify(7,old,a,b);self.assertEqual(z["both_visibility_recovered_views"],0)
        self.assertFalse(z["backface_culling_cause_verified"])
        row=b["views"][0];row["coverage"].update(baseline_union=4,candidate_union=4,baseline_white_to_candidate_black_same_pixel=4)
        z=classify(7,old,a,b);self.assertEqual(z["both_visibility_recovered_views"],1)
        self.assertEqual(z["rows"][0]["opposite_white_to_chromatic"],0)
        self.assertFalse(z["white_mesh_repair_verified"])
    def test_historical_mode_or_frustum_drift_rejected(self):
        _,h=history();a=copy.deepcopy(h[3]);b=copy.deepcopy(h[3])
        for x,m in ((a,0),(b,1)):
            x.update(diagnostic_camera_mode=m,camera_bounds_inside_frustum_views=6,camera_pose_exact_views=6)
        b["camera_bounds_inside_frustum_views"]=5
        with self.assertRaises(ValueError):classify(3,h[3],a,b)
        b["camera_bounds_inside_frustum_views"]=6;a["views"][0]["baseline"]["exact_white"]-=1
        with self.assertRaises(ValueError):classify(3,h[3],a,b)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage-player","select","prepare-case","verify-case","prepare-guest","verify-guest","aggregate"))
    for k in ("out","stage","plan","router-verify","prepare","decoder","bundle-verify","aba-prepare","guest","build","thread","apk","player-stage","original-guest","opposite-guest","original-verify","opposite-verify"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--trial",type=int);p.add_argument("--run-id");p.add_argument("--camera-mode",type=int,choices=MODES);a=p.parse_args()
    if a.mode=="stage-player":stage_player(a.player_stage);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,actual_guest_draw=False,android_runtime_draw_verified=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_CAMERA_CONTRAST_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                history()
                if a.mode=="select":trial.select(a,o,selection=choose)
                elif a.mode=="prepare-case":trial.prepare_case(a,o,selection=choose)
                elif a.mode=="verify-case":trial.verify_case(a,o,selection=choose)
                elif a.mode=="aggregate":aggregate(a,o)
                else:
                    i=case_gate(a);need(a.camera_mode in MODES);o["case_index"]=i
                    need(load(a.bundle_verify)["case_index"]==load(a.aba_prepare)["case_index"]==i)
                    if a.mode=="prepare-guest":
                        guest.prepare(a,case_index=i,camera_mode=a.camera_mode)
                        o.update(status="PREPARED_WM02_CAMERA_GUEST",phase="complete",diagnostic_camera_mode=a.camera_mode)
                    else:guest.verify(a,o,case_index=i,camera_mode=a.camera_mode)
        except Exception as ex:o.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_CAMERA_CONTRAST_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_CAMERA_CONTRAST_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,"PREPARED_WM02_CAMERA_GUEST",guest.STATUS,"OBSERVED_WM02_CAMERA_DIRECTION_CONTRAST") else 2
if __name__=="__main__":raise SystemExit(main())
