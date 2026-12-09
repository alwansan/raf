"""Connect the admitted WM02 private scene transaction to the established guest.
No staging of original files into the authored player, and no guest transport
unless all same-run serialized A/B/A gates have passed. Never publish private
frames, bundles, shaders or material identifiers.
"""
import argparse,contextlib,json,shutil,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_guest_raster_contract as bridge
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
from tools.white_mesh_batch import wm01_astc_normal_scene_contrast as scene_state

need=aba.need;load=aba.load;sha=aba.sha
STATUS="OBSERVED_WM02_ACTIVE_SCENE_ANDROID_RASTER_ABA"
ADMISSION_FLAGS=("rollback_serialized_shader_exact","mesh_geometry_exact_across_arms","hierarchy_exact_across_arms",
    "numeric_material_and_saved_keywords_exact_across_arms","texture_payload_sampler_and_slot_partition_exact_across_arms",
    "candidate_catalog_exact","checked_renderer_and_material_state_exact","shader_binding_changed_only_in_checked_scope")

def history():
    aba.history();aba.editor_pass_history()
    r=load(Path("clients/WHITE_MESH/actual-48331031221.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["successful_steps"],r["authored_controls"])==
         (48331031221,148399240599,"6e53f940e04f7b44933cd24b069a1d0e0507b852","success",7,5))
    need(r["cleanup_success"] and q["status"]=="AUTHORED_WM02_ACTIVE_GUEST_RASTER_CONTROLS" and q["errors"]==q["failures"]==0 and not q["actual_guest_draw"])
    b=load(Path("clients/WHITE_MESH/actual-48335382102.json"))
    need((b["run_id"],b["job_id"],b["head_sha"],b["conclusion"],b["successful_steps"],b["authored_controls"])==
         (48335382102,148414877827,"4f29ed16539d807d7f9236a33080748928ad74d7","success",24,17))
    need(b["cleanup_success"] and b["stage_observation"]["source_rehash_gate_passed"] and b["router_observation"]["wm02_router_totals"]["metadata_exact"]==93)
    admission(b["verify_observation"],"48335382102-1")
    t=load(Path("clients/WHITE_MESH/actual-48337330548.json"));z=t["observation"]
    need((t["run_id"],t["job_id"],t["head_sha"],t["conclusion"],t["successful_steps"],t["authored_controls"])==
         (48337330548,148421856086,"3acf5e24c4eed65144de01bb5765f37c914909dd","success",7,4))
    need(t["cleanup_success"] and z["status"]=="AUTHORED_WM02_GUEST_TRANSPORT_CONTROLS" and z["controls"]==4 and z["errors"]==z["failures"]==0 and not z["android_runtime_draw_verified"])

def admission(q,run):
    need(q["status"]==aba.OBSERVED and q["phase"]=="complete" and q["run_id"]==run and q["admitted"] is True)
    need(all(q[k] is True for k in ADMISSION_FLAGS))
    need(q["editor_aba_arms_built"]==3 and q["editor_aba_original_files_restored"] is True and q["editor_aba_phase"]=="complete")
    need(q["actual_guest_draw"] is q["game_runtime"] is q["white_mesh_repair_verified"] is False)
    return q

def expected_packet(a,*,case_index=0,camera_mode=None):
    history();admission(load(a.bundle_verify),a.run_id)
    private=aba.active.PRIVATE;ref=aba.ROUTER_PRIVATE
    prep=load(a.aba_prepare);need(prep["status"]=="PREPARED_WM02_ACTIVE_BUNDLE_ABA" and prep["run_id"]==a.run_id)
    plan=load(private/"aba-input.json");q=load(private/"aba-build.json")
    need(plan["run_id"]==q["run_id"]==a.run_id and sha((private/"aba-input.json").read_bytes())==q["input_sha256"]==prep["aba_input_sha256"])
    need(q["complete"] and q["restored"] and tuple(z["name"] for z in q["arms"])==contract.NAMES)
    oracle=contract.packet_oracle(private,plan["input_sha256"])
    rp=load(ref/"input.json");br=load(ref/"build.json")
    need(rp["run_id"]==br["run_id"]==a.run_id and rp["sha256"]==plan["candidate_sha256"]==sha((ref/"candidate.shader").read_bytes()))
    raw=(ref/"bundle/wm02-integrated-original").read_bytes();need(sha(raw)==br["bundle_sha256"])
    parsed,entries=aba.router.load_shader(raw,rp["name"]);catalog=routes.actual_catalog(rp,parsed,entries,a.decoder)
    arms=[];sources=[];digests=[]
    for z,folder in zip(q["arms"],("bundle","bundle-b","bundle-rollback"),strict=True):
        path=private/folder/"wm02-active"
        arms.append(contract.inspect_arm(path,z["sha256"],oracle,z["name"],route_packet=rp,reference_catalog=catalog,decoder=a.decoder))
        sources.append(path);digests.append(z["sha256"])
    packet=bridge.arm_plan(oracle,arms,digests,case_index=case_index)
    if camera_mode is not None:
        need(case_index in (3,7,8,10) and type(camera_mode) is int and camera_mode in (0,1))
        packet["diagnostic_camera_mode"]=camera_mode
    return packet,sources

def prepare(a,*,case_index=0,camera_mode=None):
    p,sources=expected_packet(a,case_index=case_index,camera_mode=camera_mode);coverage.build_gate(a.build,a.thread,a.run_id,a.apk)
    need(not a.guest.exists());a.guest.mkdir(mode=0o700)
    for x,src in zip(p["arms"],sources,strict=True):
        dst=a.guest/x["file"];shutil.copyfile(src,dst);need(sha(dst.read_bytes())==x["sha256"])
    (a.guest/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    print("WM02_ACTIVE_GUEST_PREPARED=true scene_bundles=3 saved_slots=15")

def check_arm(x,p,depth,*,batch=False):
    need(x["name"]==p["name"] and scene_state.admit_scene_state(x) and all(x[k] is True for k in coverage.ARM_FLAGS))
    need(x["hierarchy_depth"]==depth and x["shader_names_exact"]==x["shader_supported_rows"]==x["keyword_rows_exact"]==1)
    slots=p["materials"][0]["slots"];non=sum(s["texture"]>=0 for s in slots);n=len(p["textures"])
    need(len(slots)==x["exposed_slot_rows"]==x["uv_exact"]==5 and x["nonnull_exact"]==non and x["null_exact"]==5-non)
    need(n==x["texture_partition"]==x["texture_shapes_exact"] and (1<=n<=5 if batch else n==3))
    need(len({s["texture"] for s in slots if s["texture"]>=0})==n and not p["normal_native"])

def transport_gate(g,d,build,run):
    need(g["run_id"]==run and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0)
    need(g["android_api"]==30 and g["requested_gpu"]=="lavapipe")
    need(all(g[k] is True for k in ("process_exit_observed","clean_exit","four_input_byte_comparisons","layer_disabled_exact","raster_pulled")))

def verify(a,o,*,case_index=0,camera_mode=None):
    p,sources=expected_packet(a,case_index=case_index,camera_mode=camera_mode);build=coverage.build_gate(a.build,a.thread,a.run_id,a.apk)
    o["phase"]="same_run_private_input"
    need(p==load(a.guest/"input.json"))
    for x in p["arms"]:need(sha((a.guest/x["file"]).read_bytes())==x["sha256"])
    o["phase"]="guest_receipt"
    r=load(a.guest/"receipt.json")
    o["guest_progress"]=dict(status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",
        phase=r.get("phase") if r.get("phase") in ("start","environment","input","complete",*(k+n for k in ("load_","draw_","unload_") for n in contract.NAMES)) else "unknown",
        failure_line=r.get("failure_line") if type(r.get("failure_line")) is int and 0<r["failure_line"]<=1000 else None,
        arms=[coverage.safe_arm(x) for x in r.get("arms",[])[:3]])
    g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json");transport_gate(g,d,build,a.run_id)
    o["phase"]="runtime_bindings"
    need(r["run_id"]==a.run_id and r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["case_index"]==case_index)
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False)
    need(r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and r["width"]==r["height"]==coverage.SIZE and len(r["arms"])==3)
    for x,z in zip(r["arms"],p["arms"],strict=True):check_arm(x,z,p["depth"],batch=case_index!=0)
    if camera_mode is not None:
        need(r["diagnostic_camera_mode"]==camera_mode)
        need(all(x["camera_bounds_inside_frustum_views"]==2 and x["camera_pose_exact_views"]==2 for x in r["arms"]))
        o.update(diagnostic_camera_mode=camera_mode,camera_bounds_inside_frustum_views=6,camera_pose_exact_views=6)

    o["phase"]="private_raster"
    rows=raster.measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
    o.update(status=STATUS,phase="complete",backend="Vulkan",guest_api=30,device_family="lavapipe",actual_scene_loads=3,actual_exposed_slots_exact=15,
        private_frames=48,exact_repeat_rollback=True,all_bindings_stable=True,transport_clean_exit=True,transport_four_input_byte_comparisons=True,
        baseline_visible_views=sum(x["coverage"]["baseline_union"]>0 for x in rows),candidate_visible_views=sum(x["coverage"]["candidate_union"]>0 for x in rows),
        candidate_no_magenta=all(x["candidate"]["magenta_like"]==0 for x in rows),
        android_runtime_draw_verified=all(x["coverage"]["candidate_union"]>0 for x in rows),
        stable_white_to_chromatic_views=sum(x["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION" for x in rows),views=rows)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_admission_rejects_job_success_only(self):
        q=dict(status=aba.OBSERVED,phase="complete",run_id="1-1",admitted=True,editor_aba_arms_built=3,
            editor_aba_original_files_restored=True,editor_aba_phase="complete",actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False)
        q.update({k:True for k in ADMISSION_FLAGS});self.assertEqual(admission(q,"1-1"),q)
        for k in (*ADMISSION_FLAGS,"admitted"):
            with self.assertRaises(ValueError):admission(dict(q,**{k:False}),"1-1")
        with self.assertRaises(ValueError):admission(q,"2-1")
    def test_runtime_alias_and_null_slots(self):
        o,a,h=bridge.Controls().fixture();p=bridge.arm_plan(o,a,h)["arms"][1]
        x={k:True for k in coverage.ARM_FLAGS}|dict(name="B",scene_valid_before=True,scene_loaded_before=True,scene_active_exact=True,
            scene_already_active=True,scene_activation_attempted=False,scene_activation_returned_true=False,
            hierarchy_depth=9,shader_names_exact=1,shader_supported_rows=1,keyword_rows_exact=1,
            exposed_slot_rows=5,uv_exact=5,nonnull_exact=4,null_exact=1,texture_partition=3,texture_shapes_exact=3)
        check_arm(x,p,9)
        for k,v in (("texture_partition",4),("nonnull_exact",3),("null_exact",0),("uv_exact",4),("bindings_stable",False)):
            with self.assertRaises(ValueError):check_arm(dict(x,**{k:v}),p,9)
    def test_transport_identity(self):
        h="a"*64;g=dict(run_id="1-1",apk_sha256=h,android_api=30,requested_gpu="lavapipe",process_exit_observed=True,clean_exit=True,
            four_input_byte_comparisons=True,layer_disabled_exact=True,raster_pulled=True)
        d=dict(apk_sha256=h,exit=0);b=dict(apk_sha256=h);transport_gate(g,d,b,"1-1")
        with self.assertRaises(ValueError):transport_gate(dict(g,raster_pulled=False),d,b,"1-1")
        with self.assertRaises(ValueError):transport_gate(g,dict(d,apk_sha256="b"*64),b,"1-1")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-player","prepare","verify","controls"))
    for k in ("out","guest","bundle-verify","aba-prepare","build","thread","apk","decoder","player-stage"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage-player":history();bridge.stage_player(a.player_stage);return 0
    if a.mode=="prepare":prepare(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,android_runtime_draw_verified=False,original_payload_exported=False,XAPK=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_GUEST_TRANSPORT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with (a.guest/"host-verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
        except Exception as ex:o.update(failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_ACTIVE_GUEST_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_GUEST_TRANSPORT_CONTROLS",STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
