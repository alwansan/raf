"""Fifth real Android Vulkan layer-off/on transport and selected-route gate.

Only bounded aggregate counts leave the runner; no production changes.
"""
import argparse,json,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_fifth_shader_raster as raster
from tools.white_mesh_batch import wm01_fifth_shader_scene_transaction as aba
from tools.white_mesh_batch import wm01_fifth_route_evidence as routes
prior=raster.prior
need=raster.need;load=raster.load;sha=raster.sha

def history():
    contract.history()
    p=load(Path("clients/WHITE_MESH/actual-48020123174.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48020123174,147318885432,"49dfc3c10655e5aaa1d5f201dda1482eab0d9ab5","success",32))
    raster.bundle_gate(p["bundle_verify"],"48020123174-1")
    need(q["status"]=="OBSERVED_THREE_FIFTH_CASE_VULKAN_RASTER_CENSUS" and q["private_frames"]==144 and q["actual_scene_loads"]==9 and q["actual_exposed_slots_exact"]==81)
    need(q["candidate_visible_views"]==q["baseline_visible_views"]==6 and q["stable_contribution_mask_views"]==5 and q["conservative_color_evidence_views"]==4 and q["conservative_white_to_chromatic_positions"]==471 and q["white_to_chromatic_positions"]==566 and q["candidate_magenta_like_positions"]==0)
    need(q["exact_repeat_rollback"] and q["all_bindings_stable"] and q["actual_engine_selected_module_pairs_verified"] is q["game_runtime"] is False)
    need([c["case_index"] for c in q["cases"]]==[0,1,2])
    p=load(Path("clients/WHITE_MESH/actual-48023473975.json"));z=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48023473975,147330133505,"d490c57b87f8f9b90ae254ddd501ab81904d75b7","success",8))
    need(z["status"]=="AUTHORED_FIFTH_ISOLATED_DRAW_WINDOW_CONTROLS" and z["controls"]==8 and z["errors"]==z["failures"]==0 and z["actual_guest"] is False)
    return q

def stage(out):
    history();contract.stage(out)
    # Reuse exactly the previously executed normal-selected-route transport
    # transformation on the fifth raster transport (48 frames, not 64).
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'mode=actual;[[ "\x24{5:?mode}" == actual ]]',r'''mode=actual;[[ "\x24{5:?mode}" == actual ]]
arm="\x24{6:?arm}";[[ "$arm" == baseline || "$arm" == observed ]]
layer="$(realpath "\x24{7:?layer}")";test -f "$layer"
reset_layer(){
  adb shell settings put global enable_gpu_debug_layers 0 >/dev/null
  adb shell settings delete global gpu_debug_app >/dev/null
  adb shell settings delete global gpu_debug_layers >/dev/null
  adb shell settings delete global gpu_debug_layer_app >/dev/null
}'''.replace(r'\x24',chr(36)))
    t=prior.replace(t,'    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true','    reset_layer || true\n    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true\n    adb shell rm -f /data/local/tmp/libVkLayer_GT_fire34_draw.so >/dev/null 2>&1 || true')
    start=t.index("phase=layer_disabled\n");end=t.index("phase=launch\n",start)
    t=t[:start]+r'''phase=layer_config
reset_layer
[[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 0 ]]
if [[ "$arm" == observed ]];then
  adb push "$layer" /data/local/tmp/libVkLayer_GT_fire34_draw.so >"$priv/layer-push.log" 2>&1
  adb shell chmod 644 /data/local/tmp/libVkLayer_GT_fire34_draw.so
  adb shell run-as "$pkg" cp /data/local/tmp/libVkLayer_GT_fire34_draw.so libVkLayer_GT_fire34_draw.so
  adb exec-out run-as "$pkg" cat libVkLayer_GT_fire34_draw.so >"$priv/layer-readback.so"
  cmp -s "$layer" "$priv/layer-readback.so";rm -f "$priv/layer-readback.so"
  adb shell settings put global enable_gpu_debug_layers 1
  adb shell settings put global gpu_debug_app "$pkg"
  adb shell settings put global gpu_debug_layers VK_LAYER_GT_fire34_draw_observer
  [[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\r')" == 1 ]]
  [[ "$(adb shell settings get global gpu_debug_app | tr -d '\r')" == "$pkg" ]]
  [[ "$(adb shell settings get global gpu_debug_layers | tr -d '\r')" == VK_LAYER_GT_fire34_draw_observer ]]
  touch "$priv/layer-enabled-exact"
else
  touch "$priv/layer-disabled-exact"
fi
'''+t[end:]
    t=prior.replace(t,'phase=ack\npid=',r'''phase=private_trace_pull
timeout 90 adb shell -T "run-as $pkg tar -C files/wm01-layer-capture -cf - ." 2>"$priv/trace-pull.log" | head -c 67108865 >"$priv/trace.tar"
[[ "$(wc -c <"$priv/trace.tar")" -le 67108864 ]]
phase=ack
pid=''')
    t=prior.replace(t,'"$pkg" baseline "$priv/crash-matched"','"$pkg" "$arm" "$priv/crash-matched"')
    t=prior.replace(t,'python3 - "$priv" "$apk_sha" "$run" <<\'PY\'','python3 - "$priv" "$apk_sha" "$run" "$arm" <<\'PY\'')
    t=prior.replace(t,'layer_disabled_exact=(p/"layer-disabled-exact").is_file(),','layer_arm=sys.argv[4],layer_disabled_exact=(p/"layer-disabled-exact").is_file(),layer_enabled_exact=(p/"layer-enabled-exact").is_file(),')
    t=prior.replace(t,'assert q["clean_exit"] and q["four_input_byte_comparisons"] and q["layer_disabled_exact"]','assert q["clean_exit"] and q["four_input_byte_comparisons"] and ((q["layer_arm"]=="baseline" and q["layer_disabled_exact"] and not q["layer_enabled_exact"]) or (q["layer_arm"]=="observed" and q["layer_enabled_exact"] and not q["layer_disabled_exact"]))')
    t=prior.replace(t,'phase=complete\n','reset_layer\nphase=complete\n')
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)

    # Bind both configurations to the exact compiled layer on the host.
    t=p.read_text()
    t=prior.replace(t,'test -f "$layer"','test -f "$layer"\nlayer_sha="$(sha256sum "$layer" | cut -d\' \' -f1)"')
    t=prior.replace(t,'touch "$priv/layer-enabled-exact"','touch "$priv/layer-enabled-exact"')
    t=prior.replace(t,'"$run" "$arm" <<\'PY\'','"$run" "$arm" "$layer_sha" <<\'PY\'')
    t=prior.replace(t,'layer_arm=sys.argv[4],','layer_arm=sys.argv[4],layer_sha256=sys.argv[5],')
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_FIFTH_ROUTE_TRANSPORT_STAGE=PASS source_free=true marker_windows=24 frames=48")

def archive(path):
    need(path.is_file() and not path.is_symlink() and 1024<=path.stat().st_size<contract.MAX_TAR and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    return contract.read_tar(path)

def transport_gate(g,d,build,run,arm,layer_sha):
    need(g["run_id"]==run and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["layer_arm"]==arm and g["layer_sha256"]==layer_sha)
    need(g["android_api"]==30 and g["requested_gpu"]=="lavapipe" and g["layer_disabled_exact"] is (arm=="baseline") and g["layer_enabled_exact"] is (arm=="observed"))
    need(g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["raster_pulled"] is True and g["fatal_signal_count"]==g["java_fatal_count"]==g["matched_process_records"]==0)

def verify(a,o):
    historical=history()
    build=raster.runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    raster.bundle_gate(load(a.bundle_verify),a.run_id)
    need(a.layer.is_file() and not a.layer.is_symlink())
    layer_sha=sha(a.layer.read_bytes())
    o["phase"]="paired_transport"
    for root,arm in ((a.baseline,"baseline"),(a.observed,"observed")):
        transport_gate(load(root/"guest-safe.json"),load(root/"boot-diagnostic-safe.json"),build,a.run_id,arm,layer_sha)
    for n in ("input.json","bundle","integrated-bundle","mesh-bundle","receipt.json","traced-raster.rgba"):
        need((a.baseline/n).read_bytes()==(a.observed/n).read_bytes())
    # Re-run the actual guest admission on the layer-off arm, including
    # expected packet, bundle hashes, geometry/material/slot observations.
    q={};raster.verify(SimpleNamespace(**dict(vars(a),guest=a.baseline)),q)
    need(q["views"]==historical["cases"][a.case_index]["views"] and q["status"]=="OBSERVED_FIFTH_SHADER_ANDROID_RASTER_ABA")
    r=load(a.baseline/"receipt.json");p=load(a.baseline/"input.json")
    raw=(a.baseline/"traced-raster.rgba").read_bytes()
    rows=contract.parity(r,load(a.observed/"receipt.json"),raw,(a.observed/"traced-raster.rgba").read_bytes())
    need(rows==q["views"])
    o.update(layer_off_on_frames_exact=48,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True,historical_raster_metrics_exact=True)
    o["phase"]="trace";need(archive(a.baseline/"trace.tar")=={})
    files=archive(a.observed/"trace.tar");windows=contract.trace_windows(files)
    o.update(observed_draw_records=sum(map(len,windows.values())),marker_windows=len(windows))
    o["phase"]="catalog"
    packet,ref=aba.reference(a);scene_packet=load(aba.ROOT/"input.json");editor=load(aba.ROOT/"receipt.json")
    need(scene_packet["run_id"]==editor["run_id"]==p["run_id"]==a.run_id and scene_packet["candidate_lanes"]==packet["lanes"])
    arm=editor["arms"][1];i=a.case_index;need(arm["name"]=="B" and p["case_index"]==i)
    z=arm["scenes"][i]
    need(z["bundle_sha256"]==p["arms"][1]["sha256"])
    objects,res=aba.baseline.open_bundle(a.baseline/"integrated-bundle",z)
    rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
    refs=rr[0].read_typetree()["m_Materials"];need(len(refs)==1)
    obj=res.ptr(rr[0],refs[0],"Material")
    _,_,_,sh=aba.material(res,obj,objects,scene_packet,arm,packet,ref,a.decoder)
    actual=routes.actual_catalog(sh.read_typetree(),packet,a.decoder)
    specs,reverse=routes.compare_catalogs(packet,ref,actual)
    need(len(specs)==564)
    o.update(catalog_keys=len(specs),distinct_module_pairs=len(reverse),ambiguous_module_pairs=sum(len(x)>1 for x in reverse.values()))
    o["phase"]="attribution"
    views=contract.classify(windows,p["index_count"],specs,reverse,set(p["arms"][1]["materials"][0]["keywords"]))
    o.update(views=views,isolated_candidate_views=sum(v["candidate_pair_observed"] for v in views),catalog_matched_candidate_views=sum(v.get("candidate_route",{}).get("catalog_module_pair_matched",False) for v in views),unique_candidate_key_views=sum(v.get("candidate_route",{}).get("unique_candidate_key",False) for v in views),full_aba_pair_evidence_views=sum(v["full_aba_pair_evidence"] for v in views))
    # Inconclusive/ambiguous windows are valid observations, not a reason
    # to choose a convenient route. Only complete matched pairs earn admission.
    o.update(status="OBSERVED_FIFTH_ISOLATED_VULKAN_ROUTE_CENSUS",phase="complete",actual_engine_selected_module_pairs_verified=o["catalog_matched_candidate_views"]==o["full_aba_pair_evidence_views"]==2)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p)
            t=(p/prior.TRANSPORT).read_text()
            self.assertIn("layer-enabled-exact",t);self.assertIn("67108865",t);self.assertIn("3145728",t);self.assertIn("layer_sha256",t)
    def test_transport_gate(self):
        b=dict(apk_sha256="a");d=dict(apk_sha256="a",exit=0)
        g=dict(run_id="r",apk_sha256="a",layer_arm="baseline",layer_sha256="l",android_api=30,requested_gpu="lavapipe",layer_disabled_exact=True,layer_enabled_exact=False,clean_exit=True,process_exit_observed=True,four_input_byte_comparisons=True,raster_pulled=True,fatal_signal_count=0,java_fatal_count=0,matched_process_records=0)
        transport_gate(g,d,b,"r","baseline","l")
        for bad in (dict(g,layer_enabled_exact=True),dict(g,layer_sha256="wrong"),dict(g,four_input_byte_comparisons=False)):
            with self.assertRaises(ValueError):transport_gate(bad,d,b,"r","baseline","l")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","controls","verify"))
    for k in ("out","baseline","observed","bundle-verify","build","thread","apk","layer","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o=dict(status="AUTHORED_FIFTH_ROUTE_TRANSPORT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_player_build=False,actual_guest=False,actual_layer_capture=False,actual_engine_selected_module_pairs_verified=False,game_runtime=False,XAPK=False)
    else:
        o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,actual_engine_selected_module_pairs_verified=False,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
        try:verify(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_ROUTE_TRANSPORT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("OBSERVED_","AUTHORED_")) else 2
if __name__=="__main__":raise SystemExit(main())
