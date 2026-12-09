"""Stage source-free WM02 route transport and verify exact same-run evidence.
Keep the independently admitted layer-off raster and layer-on raster separate.
No source names, keyword values, shader digests or raw traces are published.
"""
import argparse,contextlib,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_guest_route_windows as windows
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import wm01_integrated_route_capture as previous

need=guest.need;load=guest.load;sha=guest.sha
STATUS="OBSERVED_WM02_GUEST_ROUTE_WINDOWS"
def history():
    windows.history()
    p=load(Path("clients/WHITE_MESH/actual-48341618812.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48341618812,148437326903,"3968fcdd653771da18be73cf05fc11fec559b84e","success",7,5))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_GUEST_ROUTE_WINDOWS_CONTROLS" and q["controls"]==5 and q["errors"]==q["failures"]==0 and not q["actual_route_capture"])

def actual_raster_history():
    # This prior independent layer-off run proved a single original-derived
    # reduced scene. It did not retain raw frames or establish route identity.
    a=load(Path("clients/WHITE_MESH/actual-48339450856.json"))
    need((a["run_id"],a["job_id"],a["head_sha"],a["conclusion"],a["successful_steps"],a["authored_controls"])==
         (48339450856,148429506982,"221110c5640a3153f59ee8e57b3e259e2c16ff27","success",29,26))
    need(a["cleanup_success"] and a["stage_observation"]["source_rehash_gate_passed"])
    guest.admission(a["verify_observation"],"48339450856-1")
    q=a["observation"];t=a["transport_observation"];b=a["thread_observation"]
    need(q["status"]==guest.STATUS and q["run_id"]==t["run_id"]==b["run_id"]=="48339450856-1")
    need(t["clean_exit"] and t["four_input_byte_comparisons"] and t["layer_disabled_exact"] and t["raster_pulled"])
    need(b["requested"] is b["after"] is b["graphics_jobs"] is False)
    need(q["android_runtime_draw_verified"] and q["exact_repeat_rollback"] and q["all_bindings_stable"] and q["candidate_no_magenta"])
    need((q["actual_scene_loads"],q["actual_exposed_slots_exact"],q["private_frames"],q["stable_white_to_chromatic_views"])==(3,15,48,2))
    need(q["actual_route_capture"] is q["game_runtime"] is q["white_mesh_repair_verified"] is False)
    need([(x["baseline"]["exact_white"],x["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"]) for x in q["views"]]==[(54,51),(45,27)])
    need(all(x["coverage"]["dual_background_union_mask_equal"] and x["repeat_and_rollback_exact"] and not x["coverage"]["baseline_white_to_candidate_black_same_pixel"] and not x["coverage"]["baseline_white_to_candidate_unobserved"] for x in q["views"]))
    return q

def actual_history():
    history();actual_raster_history()
    t=load(Path("clients/WHITE_MESH/actual-48343725617.json"));q=t["observation"]
    need((t["run_id"],t["job_id"],t["head_sha"],t["conclusion"],t["successful_steps"],t["authored_controls"])==
         (48343725617,148444961746,"91db46216634be963db56661808e8c9cfabe5f7f","success",7,4))
    need(t["cleanup_success"] and q["status"]=="AUTHORED_WM02_GUEST_ROUTE_TRANSPORT_CONTROLS" and q["controls"]==4 and q["errors"]==q["failures"]==0 and not q["actual_route_capture"])

def registry(packet):
    rows=packet["original_keyword_registry"]
    need(type(rows) is list and len(rows)==27 and all(type(r) is dict and set(r)=={"name","flag"} and type(r["flag"]) is int and r["flag"]==0 for r in rows))
    names=routes.names([r["name"] for r in rows])
    need(len(names)==27 and all(v["declared"]<=names for v in routes.specs(packet).values()))
    return names

def transport_source(s):
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r('mode=actual;[[ "${5:?mode}" == actual ]]', '''mode=actual;[[ "${5:?mode}" == actual ]]
arm="${6:?arm}";[[ "$arm" == baseline || "$arm" == observed ]]
layer="$(realpath "${7:?layer}")";test -f "$layer"
layer_sha="$(sha256sum "$layer"|cut -d ' ' -f1)"
reset_layer(){
  adb shell settings put global enable_gpu_debug_layers 0 >/dev/null
  adb shell settings delete global gpu_debug_app >/dev/null
  adb shell settings delete global gpu_debug_layers >/dev/null
  adb shell settings delete global gpu_debug_layer_app >/dev/null
}''')
    r('    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true',
      '''    reset_layer >/dev/null 2>&1 || true
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true
    adb shell rm -f /data/local/tmp/libVkLayer_GT_fire34_draw.so >/dev/null 2>&1 || true''')
    a=s.index('phase=layer_disabled\n');b=s.index('phase=launch\n',a)
    s=s[:a]+r'''phase=layer_config
reset_layer
[[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 0 ]]
if [[ "$arm" == baseline ]];then
  touch "$priv/layer-disabled-exact"
else
  adb push "$layer" /data/local/tmp/libVkLayer_GT_fire34_draw.so >"$priv/layer-push.log" 2>&1
  adb shell chmod 644 /data/local/tmp/libVkLayer_GT_fire34_draw.so
  adb shell run-as "$pkg" cp /data/local/tmp/libVkLayer_GT_fire34_draw.so libVkLayer_GT_fire34_draw.so
  adb exec-out run-as "$pkg" cat libVkLayer_GT_fire34_draw.so >"$priv/layer-readback.so"
  cmp -s "$layer" "$priv/layer-readback.so"
  rm -f "$priv/layer-readback.so"
  adb shell settings put global enable_gpu_debug_layers 1
  adb shell settings put global gpu_debug_app "$pkg"
  adb shell settings put global gpu_debug_layers VK_LAYER_GT_fire34_draw_observer
  [[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 1 ]]
  [[ "$(adb shell settings get global gpu_debug_app | tr -d '\r')" == "$pkg" ]]
  [[ "$(adb shell settings get global gpu_debug_layers | tr -d '\r')" == VK_LAYER_GT_fire34_draw_observer ]]
  touch "$priv/layer-observed-exact"
fi
'''+s[b:]
    r('rm -f "$priv/traced-raster.tmp"\nphase=ack',r'''rm -f "$priv/traced-raster.tmp"
phase=trace_pull
# A failed trace pull is not a reason to abandon process teardown.
if timeout 90 adb shell -T "run-as $pkg tar -C files/wm01-layer-capture -cf - ." 2>"$priv/trace-pull-private.log" | head -c 67108865 >"$priv/trace.tmp";then
  if [[ "$(wc -c <"$priv/trace.tmp")" -le 67108864 ]];then mv "$priv/trace.tmp" "$priv/trace.tar";fi
fi
rm -f "$priv/trace.tmp"
phase=ack''')
    r('"$pid" "$pkg" baseline "$priv/crash-matched"','"$pid" "$pkg" "$arm" "$priv/crash-matched"')
    r('python3 - "$priv" "$apk_sha" "$run" <<\'PY\'','python3 - "$priv" "$apk_sha" "$run" "$arm" "$layer_sha" <<\'PY\'')
    r('       layer_disabled_exact=(p/"layer-disabled-exact").is_file(),','''       arm=sys.argv[4],layer_sha256=sys.argv[5],
       layer_disabled_exact=(p/"layer-disabled-exact").is_file(),
       layer_observed_exact=(p/"layer-observed-exact").is_file(),
       trace_pulled=(p/"trace.tar").is_file(),''')
    r('assert q["clean_exit"] and q["four_input_byte_comparisons"] and q["layer_disabled_exact"]',
      '''assert q["clean_exit"] and q["four_input_byte_comparisons"] and q["raster_pulled"] and q["trace_pulled"]
assert q["layer_disabled_exact"] is (q["arm"]=="baseline")
assert q["layer_observed_exact"] is (q["arm"]=="observed")''')
    return s

def stage(out,*,view_index=0):
    history();coverage.stage_runtime(out)
    (out/prior.PLAYER).write_text(windows.player_source(view_index=view_index))
    t=out/prior.TRANSPORT;t.write_text(transport_source(t.read_text()))
    subprocess.run(["bash","-n",str(t)],check=True)

def prepare(a,*,case_index=0,camera_mode=None):
    actual_history();need(camera_mode is None or (case_index==7 and type(camera_mode) is int and camera_mode==1));guest.prepare(a,case_index=case_index,camera_mode=camera_mode)
    need(not a.observed.exists());a.observed.mkdir(mode=0o700)
    for f in (*guest.bridge.FILES,"input.json"):
        shutil.copyfile(a.guest/f,a.observed/f)
        need(sha((a.guest/f).read_bytes())==sha((a.observed/f).read_bytes()))

def layer_gate(q,d,build,run,arm,digest):
    need(q["run_id"]==run and q["arm"]==arm and q["layer_sha256"]==digest)
    need(q["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0)
    need(q["android_api"]==30 and q["requested_gpu"]=="lavapipe")
    need(all(q[k] is True for k in ("process_exit_observed","clean_exit","four_input_byte_comparisons","raster_pulled","trace_pulled")))
    need(q["layer_disabled_exact"] is (arm=="baseline") and q["layer_observed_exact"] is (arm=="observed"))

def verify(a,o,*,case_index=0,view_index=0,historical=None,audit=None,camera_mode=None):
    actual_history();need((case_index==0 and view_index==0 and historical is None) or (1<=case_index<=11 and view_index in (0,1) and historical is not None))
    if historical is None:historical=actual_raster_history()
    need(camera_mode is None or (case_index==7 and type(camera_mode) is int and camera_mode==1 and historical["diagnostic_camera_mode"]==1))
    packet,sources=guest.expected_packet(a,case_index=case_index,camera_mode=camera_mode);build=coverage.build_gate(a.build,a.thread,a.run_id,a.apk)
    expected=load(a.guest/"input.json");need(expected==packet==load(a.observed/"input.json"))
    digest=sha(a.layer.read_bytes());o["phase"]="transport"
    for arm,folder in (("baseline",a.guest),("observed",a.observed)):
        for x in packet["arms"]:need(sha((folder/x["file"]).read_bytes())==x["sha256"])
        layer_gate(load(folder/"guest-safe.json"),load(folder/"boot-diagnostic-safe.json"),build,a.run_id,arm,digest)
    need((a.guest/"input.json").read_bytes()==(a.observed/"input.json").read_bytes())
    o["phase"]="layer_raster_comparison"
    ar=load(a.guest/"receipt.json");br=load(a.observed/"receipt.json")
    for r in (ar,br):need(r["android_player"] is r["linear"] is True and r["unity_version"]=="2021.3.45f2" and r["case_index"]==case_index and r["width"]==r["height"]==coverage.SIZE)
    if camera_mode is not None:
        for r in (ar,br):
            need(r["diagnostic_camera_mode"]==camera_mode and len(r["arms"])==3)
            need(all(x["camera_bounds_inside_frustum_views"]==x["camera_pose_exact_views"]==2 for x in r["arms"]))
        o.update(diagnostic_camera_mode=camera_mode,camera_pose_exact_views_per_run=6,camera_bounds_inside_frustum_views_per_run=6)
    ab=(a.guest/"traced-raster.rgba").read_bytes();bb=(a.observed/"traced-raster.rgba").read_bytes()
    o.update(windows.compare_raster(packet,ar,br,ab,bb,sha((a.guest/"input.json").read_bytes()),view_index=view_index))
    rows=guest.raster.measure(ar["arms"],ab)
    o["historical_count_level_raster_exact"]=rows==historical["views"];o["historical_raw_frames_exact_claimed"]=False
    need(o["historical_count_level_raster_exact"])
    if case_index:
        o.update(case_index=case_index,marked_view=view_index,baseline_white_positions=rows[view_index]["baseline"]["exact_white"],candidate_black_positions=rows[view_index]["coverage"]["baseline_white_to_candidate_black_same_pixel"],candidate_visible_both_views=all(x["coverage"]["candidate_union"]>0 for x in rows))
    o["actual_guest_draw"]=True
    o["phase"]="capture_archive"
    a_files=previous.archive(a.guest/"trace.tar");b_files=previous.archive(a.observed/"trace.tar");need(not a_files)
    rows,total=windows.collect(b_files,packet["index_count"])
    o["phase"]="actual_catalog"
    rp=load(aba.ROUTER_PRIVATE/"input.json");reg=registry(rp)
    raw=(aba.ROUTER_PRIVATE/"bundle/wm02-integrated-original").read_bytes()
    need(sha(raw)==load(aba.ROUTER_PRIVATE/"build.json")["bundle_sha256"])
    parsed,entries=aba.router.load_shader(raw,rp["name"]);ref=routes.actual_catalog(rp,parsed,entries,a.decoder)
    # expected_packet independently re-opened all three actual scene bundles,
    # requiring exact candidate catalog equality to this same-run reference.
    # Reopen B explicitly for capture attribution as well.
    import UnityPy
    objects=list(UnityPy.load(sources[1].read_bytes()).objects);res=contract.binary.Resolver(objects)
    mr,=[x for x in objects if x.type.name=="MeshRenderer"]
    mat=res.ptr(mr,mr.read_typetree()["m_Materials"][0],"Material")
    shader=res.ptr(mat,mat.read_typetree()["m_Shader"],"Shader")
    tree=shader.read_typetree();need(list(tree["platforms"])==[18])
    (platform,segment),=list(aba.router.decoded_platforms(tree));need(platform==18)
    actual_entries=aba.router.records(segment)
    actual=routes.actual_catalog(rp,tree["m_ParsedForm"],actual_entries,a.decoder)
    saved=set(packet["arms"][1]["materials"][0]["keywords"])
    o.update(windows.attribute(rows,total,rp,ref,actual,saved,reg))
    if audit is not None:
        need(case_index!=0 and callable(audit) and o["candidate_catalog_pair_matched"] and o["candidate_route"]["unique_projected_key"])
        o["phase"]="selected_route_private_audit"
        o["selected_route_audit"]=audit(packet,rp,actual,rows,b_files,tree["m_ParsedForm"],actual_entries,mat.read_typetree())
    o.update(status=STATUS,phase="complete",source_registry_count=len(reg),reference_catalog_pairs=len(ref),actual_scene_catalog_pairs=len(actual),
        clean_exit_both=True,layer_configuration_exact_both=True,actual_guest_draw=True)

class Controls(unittest.TestCase):
    def test_history(self):actual_history()
    def test_stage_and_shell_syntax(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"out";stage(p)
            s=(p/prior.TRANSPORT).read_text()
            self.assertIn("layer-observed-exact",s);self.assertIn('cmp -s "$layer" "$priv/layer-readback.so"',s)
            self.assertIn("head -c 67108865",s);self.assertIn("head -c 3145729",s)
            self.assertIn('publish mesh-bundle mesh',s)
    def test_registry_exact_not_inferred(self):
        p,_,reg=routes.Controls().fixture();p["original_keyword_registry"]=[dict(name=n,flag=0) for n in sorted(reg)]
        self.assertEqual(registry(p),reg)
        p["original_keyword_registry"].pop()
        with self.assertRaises(ValueError):registry(p)
    def test_layer_gate(self):
        h="a"*64;d=dict(apk_sha256=h,exit=0);b=dict(apk_sha256=h)
        q=dict(run_id="1-1",arm="observed",layer_sha256=h,apk_sha256=h,android_api=30,requested_gpu="lavapipe",
            process_exit_observed=True,clean_exit=True,four_input_byte_comparisons=True,raster_pulled=True,trace_pulled=True,
            layer_disabled_exact=False,layer_observed_exact=True)
        layer_gate(q,d,b,"1-1","observed",h)
        for k,v in (("layer_observed_exact",False),("trace_pulled",False),("layer_sha256","b"*64)):
            with self.assertRaises(ValueError):layer_gate(dict(q,**{k:v}),d,b,"1-1","observed",h)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage-player","prepare","verify"))
    for k in ("out","guest","observed","bundle-verify","aba-prepare","build","thread","apk","decoder","player-stage","layer"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage-player":actual_history();stage(a.player_stage);return 0
    if a.mode=="prepare":prepare(a);return 0
    q=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,actual_guest_draw=False,actual_route_capture=False,original_engine_selection_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False,original_payload_exported=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        q.update(status="AUTHORED_WM02_GUEST_ROUTE_TRANSPORT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with (a.guest/"route-verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,q)
            q["actual_route_capture"]=q["actual_candidate_pair_observed"]
        except Exception as ex:q.update(failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_GUEST_ROUTE_TRANSPORT_"+a.mode.upper()+" "+json.dumps(q,sort_keys=True))
    return 0 if q["status"] in ("AUTHORED_WM02_GUEST_ROUTE_TRANSPORT_CONTROLS",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
