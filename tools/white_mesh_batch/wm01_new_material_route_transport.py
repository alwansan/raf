"""New material Android Vulkan layer-off/on transport and selected-route gate.

Only bounded aggregate counts leave the runner; no production changes.
"""
import argparse,json,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
from tools.white_mesh_batch import wm01_fifth_route_transport as historical
from tools.white_mesh_batch import wm01_new_material_shader_transaction as aba
from tools.white_mesh_batch import wm01_fifth_route_evidence as routes
prior=raster.prior
need=raster.need;load=raster.load;sha=raster.sha

def history():
    raster.admitted_history();historical.history()

def stage(out):
    history()
    # The actual player and marker/transport programs are unchanged. Only
    # the host-side material/scene packet contract has new cardinalities.
    need(raster.player_source()==historical.raster.player_source())
    historical.stage(out)
    need((out/prior.PLAYER).read_text()==contract.player_source())
    print("WM01_NEW_MATERIAL_ROUTE_STAGE=PASS source_free=true marker_windows=24 frames=48")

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
    history()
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
    need(q["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA" and len(q["views"])==2)
    from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as normal
    if load(a.bundle_verify)["status"]==normal.STATUS:
        need(q["android_mesh_api_layout_exact"] is True and q["android_layout_observations"]==6)
        o.update(android_mesh_api_layout_exact=True,android_layout_observations_per_guest=6,strict_original_geometry_admitted=False,android_raw_vertex_buffer_observed=False)
    r=load(a.baseline/"receipt.json");p=load(a.baseline/"input.json")
    raw=(a.baseline/"traced-raster.rgba").read_bytes()
    rows=contract.parity(r,load(a.observed/"receipt.json"),raw,(a.observed/"traced-raster.rgba").read_bytes())
    need(rows==q["views"])
    o.update(layer_off_on_frames_exact=48,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True,new_material_layer_off_raster_verified=True,raster_views=rows)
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
    o.update(status="OBSERVED_NEW_MATERIAL_ISOLATED_VULKAN_ROUTE_CENSUS",phase="complete",actual_engine_selected_module_pairs_verified=o["catalog_matched_candidate_views"]==o["full_aba_pair_evidence_views"]==2)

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
        o=dict(status="AUTHORED_NEW_MATERIAL_ROUTE_TRANSPORT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_player_build=False,actual_guest=False,actual_layer_capture=False,actual_engine_selected_module_pairs_verified=False,game_runtime=False,XAPK=False)
    else:
        o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,actual_engine_selected_module_pairs_verified=False,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
        try:verify(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NEW_MATERIAL_ROUTE_TRANSPORT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("OBSERVED_","AUTHORED_")) else 2
if __name__=="__main__":raise SystemExit(main())
