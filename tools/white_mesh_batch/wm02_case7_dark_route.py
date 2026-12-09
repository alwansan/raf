"""Targeted route evidence for the neutral-dark case7, opposite camera only.

The historical camera contrast proves visibility, not missing material values.
The marked draw must reproduce the visible neutral-dark result byte-exactly
between layer-off/on runs; only unique selected module-pair attribution is
accepted. No shader/material/geometry edits or production repair claim.
"""
import argparse,contextlib,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_camera_direction_contrast as camera
from tools.white_mesh_batch import wm02_guest_route_transport as route
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import wm02_case2_binding_inventory as inventory

need=trial.need;load=trial.load
CASE=7;TRIAL=1;VIEW=0;MODE=1
RUN="48382608996-1"

def dark_gate(g):
    need(g["case_index"]==CASE and g["diagnostic_camera_mode"]==MODE and g["status"]==guest.STATUS and g["phase"]=="complete")
    need(g["private_frames"]==48 and g["camera_bounds_inside_frustum_views"]==g["camera_pose_exact_views"]==6)
    need(g["android_runtime_draw_verified"] and g["baseline_visible_views"]==g["candidate_visible_views"]==2 and g["stable_white_to_chromatic_views"]==0)
    need([x["view"] for x in g["views"]]==[0,1])
    for v in g["views"]:
        a,b,c=v["baseline"],v["candidate"],v["coverage"]
        need(a["exact_white"]==c["baseline_union"]==c["candidate_union"]==b["neutral_dark"]==83)
        need(b["exact_white"]==b["chromatic"]==b["magenta_like"]==0)
        need(c["baseline_white_to_candidate_other"]==83 and not c["baseline_white_to_candidate_black_same_pixel"] and not c["baseline_white_to_candidate_chromatic_same_pixel"] and not c["baseline_white_to_candidate_unobserved"])
        need(c["dual_background_union_mask_equal"] and v["repeat_and_rollback_exact"])
    return g

def history():
    old,h=camera.history()
    p=load(Path("clients/WHITE_MESH/actual-48382608996.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48382608996,148594701597,"1ec1bf8d0d8dadfa8d0ec9d8662a3247eb10d470","success",37,45))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16328462078 and p["artifact"]["sha256"]=="491a471db19f68aa1fa35722850d3a616d11f301bf2c28078532eb3d0400ec16")
    need(q["run_id"]==RUN and q["case_indices"]==[3,7] and q["private_frames"]==192 and not q["game_runtime"] and not q["white_mesh_repair_verified"])
    need(p["plan_observation"]["selected_ordinals"]==[3,7] and [x["ordinal"] for x in p["case_observations"]]==[3,7])
    case=p["case_observations"][1];guest.admission(case["verify"],RUN)
    g=dark_gate(case["opposite_guest"])
    v=camera.classify(CASE,h[CASE],case["original_guest"],g)
    need(all(case["contrast"][k]==x for k,x in v.items()) and case["contrast"]==q["results"][1] and v["both_visibility_recovered_views"]==2)
    ledger.compare_scope(old,p["stage_observation"],camera.HISTORY,RUN)
    return p["stage_observation"],g

def choose(s,rows):
    old,_=history();safe=ledger.compare_scope(old,s,RUN,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    need(safe[CASE]["status"]=="packet_ready" and safe[CASE]["textures"]==3 and safe[CASE]["depth"]==10 and safe[CASE]["represented_renderers"]==1)
    return [CASE]

def scope_gate(a):
    _,g=history();s,i=trial.case_projection(a,selection=choose)
    need(i==CASE and a.trial==TRIAL and s["wm02_active_packet_texture_count"]==3 and s["wm02_active_packet_depth"]==10)
    need(load(a.bundle_verify)["case_index"]==load(a.aba_prepare)["case_index"]==CASE)
    return g

def specialize(s):
    s=prior.replace(s,'q.case_index==0','q.case_index==7')
    return camera.specialize(s)

def stage_player(out):
    history();route.actual_history();route.stage(out,view_index=VIEW)
    p=out/prior.PLAYER;p.write_text(specialize(p.read_text()))
    subprocess.run(["bash","-n",str(out/prior.TRANSPORT)],check=True)

def audit(packet,rp,actual,rows,files,parsed,entries,material):
    history();need(packet["case_index"]==CASE and packet["diagnostic_camera_mode"]==MODE)
    need([len(rows[m]) for m in ("a0","b0","a1")]==[1,1,1])
    pair=rows["b0"][0];i,k,original=inventory.unique_route(rp,actual,pair)
    matches=[]
    for filename,raw in files.items():
        if not filename.startswith("b0-") or not filename.endswith(".json"):continue
        q=json.loads(raw);stem=filename[:-5]
        if q["kind"]=="draw_indexed" and q["count"]==packet["index_count"] and q["instances"]==1:
            v,f=files[stem+".vert.spv"],files[stem+".frag.spv"]
            need((inventory.sha(v),inventory.sha(f))==tuple(pair));matches.append((v,f))
    need(len(matches)==1)
    with tempfile.TemporaryDirectory(prefix="wm02-case7-private-reflect-") as d:
        sig=[];ref=[]
        for j,raw in enumerate(matches[0]):
            p=Path(d)/f"stage-{j}.spv";p.write_bytes(raw);ref.append(inventory.read_reflection(p));sig.append(inventory.router.isolated.signature(p))
    lane=rp["lanes"][i];pas=parsed["m_SubShaders"][0]["m_Passes"][i]
    tables=inventory.router.tables_by_key(pas,parsed["m_KeywordNames"],entries)
    selected=[t for key,ts in tables.items() if inventory.router.strip.projected(lane,key)==frozenset(k) for t in ts]
    need(bool(selected))
    vm=inventory.vertex_names(sig[0],original["0"]);fm=inventory.fragment_names(selected,sig[1],original["4"])
    slots=packet["arms"][1]["materials"][0]["slots"];need(len(slots)==5 and len({x["texture"] for x in slots if x["texture"]>=0})==3)
    numeric=inventory.contract.numeric_values(material,exported=False)
    stages=[]
    for j,m in enumerate((vm,fm)):
        stages.append(dict(stage="Vertex" if j==0 else "Fragment",images=inventory.image_census(m,slots),
            operations=inventory.access_census(sig[j],m,slots),uniforms=inventory.uniform_census(ref[j],numeric,slots)))
    return dict(status="OBSERVED_WM02_CASE7_DARK_STATIC_BINDING_INVENTORY",selected_pair_authenticated=True,
        fragment_metadata_tables=len(selected),fragment_exact_static_name_mapping=True,vertex_exact_static_name_mapping=True,
        saved_slots=5,saved_nonnull_slots=sum(x["texture"]>=0 for x in slots),saved_distinct_textures=3,stages=stages,
        actual_gpu_descriptor_values_verified=False,actual_uniform_values_verified=False,dark_root_cause_verified=False,original_runtime_parity_verified=False)

def verify(a,q):
    g=scope_gate(a)
    route.verify(a,q,case_index=CASE,view_index=VIEW,historical=g,audit=audit,camera_mode=MODE)
    need(q["status"]==route.STATUS and q["layer_off_on_frames_exact"] and q["exact_frames"]==48)
    need(q["candidate_catalog_pair_matched"] and q["candidate_route"]["unique_projected_key"] and q["all_markers_single_target_draw"])
    need(q["baseline_white_positions"]==83 and q["candidate_black_positions"]==0 and q["candidate_visible_both_views"] and q["historical_count_level_raster_exact"])
    v=q["selected_route_audit"];need(v["status"]=="OBSERVED_WM02_CASE7_DARK_STATIC_BINDING_INVENTORY" and v["selected_pair_authenticated"])
    q.update(historical_white_to_neutral_dark_reproduced=True,actual_route_capture=True,actual_selected_route_audited=True,
        marked_view_neutral_dark_positions=83,independent_cross_run_module_identity_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_scope_singleton(self):
        s,_=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[7])
    def test_black_or_chromatic_relabel_rejected(self):
        import copy
        _,g=history()
        for field in ("baseline_white_to_candidate_black_same_pixel","baseline_white_to_candidate_chromatic_same_pixel"):
            z=copy.deepcopy(g);z["views"][0]["coverage"][field]=83
            with self.assertRaises(ValueError):dark_gate(z)
    def test_camera_marker_source(self):
        s=specialize(route.windows.player_source(view_index=VIEW))
        self.assertIn("q.case_index==7",s)
        self.assertIn('if(v==0&&bg=="black")',s)
        self.assertIn("q.diagnostic_camera_mode==0?1f:-1f",s)
        self.assertIn("arm.camera_bounds_inside_frustum_views++",s)
        self.assertIn("arm.route_windows++",s)
    def test_incorrect_camera_receipt_rejected(self):
        _,g=history()
        with self.assertRaises(ValueError):dark_gate(dict(g,diagnostic_camera_mode=0))
        with self.assertRaises(ValueError):dark_gate(dict(g,camera_pose_exact_views=3))
    def test_source_free_transport(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"stage";stage_player(out)
            self.assertTrue((out/prior.PLAYER).is_file())
            self.assertTrue((out/prior.TRANSPORT).is_file())

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage-player","select","prepare-case","verify-case","prepare","verify"))
    for k in ("out","stage","plan","router-verify","prepare","guest","observed","bundle-verify","aba-prepare","build","thread","apk","decoder","player-stage","layer"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--trial",type=int,default=TRIAL);a=p.parse_args()
    q=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=CASE,actual_guest_draw=False,actual_route_capture=False,
        actual_selected_route_audited=False,original_engine_selection_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False,original_payload_exported=False)
    if a.mode=="stage-player":stage_player(a.player_stage);return 0
    if a.mode=="prepare":scope_gate(a);route.prepare(a,case_index=CASE,camera_mode=MODE);return 0
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        q.update(status="AUTHORED_WM02_CASE7_DARK_ROUTE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            history()
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                if a.mode=="select":trial.select(a,q,selection=choose)
                elif a.mode=="prepare-case":trial.prepare_case(a,q,selection=choose)
                elif a.mode=="verify-case":trial.verify_case(a,q,selection=choose)
                else:verify(a,q)
        except Exception as ex:q.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_CASE7_DARK_ROUTE_"+a.mode.upper().replace("-","_")+" "+json.dumps(q,sort_keys=True))
    return 0 if q["status"] in ("AUTHORED_WM02_CASE7_DARK_ROUTE_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,route.STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
