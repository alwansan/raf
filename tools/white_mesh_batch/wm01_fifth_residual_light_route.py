"""Fifth residual diagnostic illumination: isolated entry-verified Vulkan draw attribution.

No original lighting parity or production repair asserted. Reuse already
admitted private fifth scenes, a fresh marked diagnostic player, and exact
same-input layer-off/on evidence. Only bounded summaries leave the runner.
"""
import argparse,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_fifth_residual_light as light
from tools.white_mesh_batch import wm01_fifth_route_transport as route
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_fifth_shader_raster as raster
from tools.white_mesh_batch import wm01_fifth_shader_scene_transaction as aba
from tools.white_mesh_batch import wm01_fifth_route_evidence as routes
prior=raster.prior;need=raster.need;sha=raster.sha;load=raster.load
ARM_PREFIXES={"A":("a0",),"B":("b0","b1","b2","b3"),"A_rollback":("a1",)}
MARKERS=tuple(f"{p}v{v}{f}" for a in ARM_PREFIXES for v in range(2) for p in ARM_PREFIXES[a] for f in contract.FRAMES.values())

def history():
    q=light.history()
    p=load(Path("clients/WHITE_MESH/actual-48026679896.json"));z=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48026679896,147340982017,"43ec3e4106f6d6677f3f0dc681c0045f1ceb5e26","success",4))
    need(z["status"]=="AUTHORED_FIFTH_RESIDUAL_LIGHT_CONTROLS" and z["errors"]==z["failures"]==0 and z["target_cases"]==[0,2] and z["planned_frames_per_case"]==96 and z["historical_residual_white"]==600 and z["actual_guest"] is False)
    return q

def selected_admission():
    p=load(Path("clients/WHITE_MESH/actual-48025310191.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48025310191,147336353833,"7b00393f687ef968a4a7299ec78863edd6735677","success",35))
    need(q["status"]=="OBSERVED_THREE_FIFTH_CASE_SELECTED_ROUTE_CENSUS" and q["layer_off_on_frames_exact"]==144 and q["catalog_matched_candidate_views"]==q["unique_candidate_key_views"]==6 and q["full_aba_pair_evidence_views"]==0)
    need(q["actual_engine_selected_module_pairs_verified"] is p["baseline_rollback_module_identity_verified"] is False and p["raster_views_historical_exact"] is True)
    need([c["case_index"] for c in q["cases"]]==[0,1,2])
    for c in q["cases"]:
        need(c["both_clean_exit"] and c["receipt_pair_exact"] and c["historical_raster_metrics_exact"] and c["catalog_matched_candidate_views"]==c["unique_candidate_key_views"]==2)
        need(c["full_aba_pair_evidence_views"]==0 and c["actual_engine_selected_module_pairs_verified"] is False)
        for v in c["views"]:
            need(v["candidate"]["status"]=="ISOLATED_INDEXED_DRAW_PAIR" and v["baseline"]["status"]==v["rollback"]["status"]=="WINDOW_CONTAINS_UNRESOLVED_COMMANDS")
            need(v["candidate_route"]["unique_diagnostic_key"] and v["candidate_route"]["all_matching_keys_saved_projection_compatible"])
    return q

def player_source():
    s=light.player_source()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r('class Frame {public string label,sha256;public int bytes;}','class Frame {public string label,sha256,marker;public int bytes;public bool marker_renderer_enabled;}')
    r(' float[] boundsReference;',' float[] boundsReference;\n static string traceRoot;')
    r('static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){','static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,MeshRenderer mr,string marker=null){')
    r('     cam.Render();RenderTexture.active=rt;cpu.ReadPixels','     bool enabled=mr.enabled;string markerPath=marker==null?null:Path.Combine(traceRoot,"marker");\n     Need(enabled==(label.EndsWith("_draw",StringComparison.Ordinal)||label.EndsWith("_repeat",StringComparison.Ordinal)));\n     if(markerPath!=null){Need(!cam.enabled&&marker.Length<=16);Atomic(markerPath,marker);}\n     cam.Render();RenderTexture.active=rt;cpu.ReadPixels')
    r('return new Frame{label=label,bytes=raw.Length,sha256=Hash(raw)};','return new Frame{label=label,bytes=raw.Length,sha256=Hash(raw),marker=marker,marker_renderer_enabled=enabled};')
    r('}finally{RenderTexture.active=before;}','}finally{RenderTexture.active=before;if(marker!=null){string path=Path.Combine(traceRoot,"marker");if(File.Exists(path))File.Delete(path);}}')
    r('         foreach(var bg in new[]{"black","white"}){','         string mp=(arm.name=="A"?"a0":arm.name=="B"?"b"+k:"a1")+"v"+v;\n         foreach(var bg in new[]{"black","white"}){')
    for label,suffix in (("empty0","e0"),("draw","d"),("repeat","r"),("empty1","e1")):
        a='Capture(cam,rt,cpu,file,prefixes[k]+bg+"_'+label+'")'
        r(a,a[:-1]+',mr,bg=="black"?mp+"'+suffix+'":null)')
    r('Need(!Directory.Exists(root));Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready")','Need(!Directory.Exists(root));Directory.CreateDirectory(root);traceRoot=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");Need(!Directory.Exists(traceRoot));Directory.CreateDirectory(traceRoot);Atomic(Path.Combine(root,"ready")')
    return s

def stage(out):
    history();selected_admission();route.stage(out);(out/prior.PLAYER).write_text(player_source())
    p=out/prior.TRANSPORT;s=p.read_text()
    s=prior.replace(s,"head -c 3145729","head -c 6291457")
    s=prior.replace(s,"== 3145728","== 6291456")
    p.write_text(s);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_FIFTH_RESIDUAL_ROUTE_STAGE=PASS source_free=true marker_windows=48 frames=96")

def markers(receipt):
    need([a["name"] for a in receipt["arms"]]==list(ARM_PREFIXES))
    seen=[]
    for a in receipt["arms"]:
        need([v["view"] for v in a["views"]]==[0,1])
        prefixes=light.PREFIXES if a["name"]=="B" else ("",)
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==[p+l for p in prefixes for l in light.LABELS])
            for j,f in enumerate(v["frames"]):
                label=light.LABELS[j%8];on=label.endswith("_draw") or label.endswith("_repeat")
                need(f["marker_renderer_enabled"] is on)
                m=f.get("marker")
                if label in contract.FRAMES:
                    want=f'{ARM_PREFIXES[a["name"]][j//8]}v{v["view"]}{contract.FRAMES[label]}'
                    need(m==want);seen.append(m)
                else:need(m in ("",None))
    need(seen==list(MARKERS))
    return seen

def archive(path):
    need(path.is_file() and not path.is_symlink() and 1024<=path.stat().st_size<contract.MAX_TAR and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    return contract.read_tar(path,markers=MARKERS)

def classify(windows,index_count,specs,reverse,saved,light_rows):
    need(set(windows)==set(MARKERS) and [v["view"] for v in light_rows]==[0,1])
    rows=[]
    for v in range(2):
        a0=contract.isolate(windows,f"a0v{v}",index_count)
        a1=contract.isolate(windows,f"a1v{v}",index_count)
        b=[contract.isolate(windows,f"b{k}v{v}",index_count) for k in range(4)]
        br=b[0][1]
        all_same=br is not None and all(z[1]==br for z in b)
        catalog=routes.classify_pair(br,specs,reverse,saved) if br is not None else None
        exact_a=a0[1] is not None and a0[1]==a1[1]
        # Module match is not unique key identity. Preserve global ambiguity.
        # This intervention takes place only within B. The old A shader
        # remains unresolved; its pixel rollback is separately exact.
        # Do not turn a B-only result into full A/B/A module attribution.
        attributable=all_same and catalog["catalog_module_pair_matched"] and catalog["unique_diagnostic_key"] and catalog["all_matching_keys_saved_projection_compatible"]
        q=dict(view=v,baseline=a0[0],rollback=a1[0],baseline_rollback_pair_exact=exact_a,
               candidate_levels=[dict(level=level,**z[0]) for level,z in zip(light.LEVELS,b,strict=True)],
               all_four_candidate_pairs_exact=all_same,baseline_candidate_route=catalog,
               diagnostic_light_only_module_evidence=bool(attributable),full_aba_module_evidence=bool(exact_a and attributable))
        q["half_white_to_chromatic_with_stable_module_and_mask"]=light_rows[v]["half"]["white_to_chromatic"] if attributable and light_rows[v]["half"]["contribution_mask_exact"] and light_rows[v]["half"]["background_dependent"]==0 else 0
        q["quarter_white_to_chromatic_with_stable_module_and_mask"]=light_rows[v]["quarter"]["white_to_chromatic"] if attributable and light_rows[v]["quarter"]["contribution_mask_exact"] and light_rows[v]["quarter"]["background_dependent"]==0 else 0
        rows.append(q)
    return rows

def verify(a,o):
    history();selected_admission();need(a.case_index in light.TARGETS)
    build=raster.runtime.build_gate(a.build,a.thread,a.run_id,a.apk);raster.bundle_gate(load(a.bundle_verify),a.run_id)
    need(a.layer.is_file() and not a.layer.is_symlink())
    layer_sha=sha(a.layer.read_bytes());o["phase"]="paired_transport"
    for root,arm in ((a.baseline,"baseline"),(a.observed,"observed")):
        route.transport_gate(load(root/"guest-safe.json"),load(root/"boot-diagnostic-safe.json"),build,a.run_id,arm,layer_sha)
    for n in ("input.json","bundle","integrated-bundle","mesh-bundle","receipt.json","traced-raster.rgba"):
        need((a.baseline/n).read_bytes()==(a.observed/n).read_bytes())
    o["phase"]="guest_bindings"
    p=load(a.baseline/"input.json");r=load(a.baseline/"receipt.json")
    expected,_=raster.expected_packet(a);need(p==expected)
    for x in p["arms"]:need(sha((a.baseline/x["file"]).read_bytes())==x["sha256"])
    need(r["run_id"]==p["run_id"]==a.run_id and r["input_sha256"]==sha((a.baseline/"input.json").read_bytes()) and r["case_index"]==p["case_index"]==a.case_index)
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
    need(r["width"]==r["height"]==light.SIZE and len(r["arms"])==3)
    for x,z in zip(r["arms"],p["arms"],strict=True):raster.factor.guest_arm(x,z,p["depth"])
    o["phase"]="raster";markers(r)
    measured=light.measure(r["arms"],(a.baseline/"traced-raster.rgba").read_bytes(),a.case_index)
    o.update(measured,layer_off_on_frames_exact=96,receipt_pair_exact=True,both_clean_exit=True,four_inputs_exact=True)
    o["phase"]="trace";need(archive(a.baseline/"trace.tar")=={})
    windows=contract.trace_windows(archive(a.observed/"trace.tar"),markers=MARKERS)
    o.update(observed_draw_records=sum(map(len,windows.values())),marker_windows=len(windows))
    o["phase"]="catalog"
    packet,ref=aba.reference(a);scene_packet=load(aba.ROOT/"input.json");editor=load(aba.ROOT/"receipt.json")
    need(scene_packet["run_id"]==editor["run_id"]==p["run_id"]==a.run_id and scene_packet["candidate_lanes"]==packet["lanes"])
    arm=editor["arms"][1];i=a.case_index;need(arm["name"]=="B")
    z=arm["scenes"][i];need(z["bundle_sha256"]==p["arms"][1]["sha256"])
    objects,res=aba.baseline.open_bundle(a.baseline/"integrated-bundle",z)
    rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
    refs=rr[0].read_typetree()["m_Materials"];need(len(refs)==1)
    obj=res.ptr(rr[0],refs[0],"Material")
    _,_,_,sh=aba.material(res,obj,objects,scene_packet,arm,packet,ref,a.decoder)
    actual=routes.actual_catalog(sh.read_typetree(),packet,a.decoder)
    specs,reverse=routes.compare_catalogs(packet,ref,actual);need(len(specs)==564)
    o["phase"]="attribution"
    views=classify(windows,p["index_count"],specs,reverse,set(p["arms"][1]["materials"][0]["keywords"]),measured["views"])
    o.update(status="OBSERVED_FIFTH_RESIDUAL_LIGHT_ROUTE_CENSUS",phase="complete",catalog_keys=len(specs),route_views=views,
             actual_selected_module_identity_verified=all(v["diagnostic_light_only_module_evidence"] for v in views),full_aba_module_identity_verified=all(v["full_aba_module_evidence"] for v in views),intervention_scope="WITHIN_B_ONLY",
             half_conservative_white_to_chromatic=sum(v["half_white_to_chromatic_with_stable_module_and_mask"] for v in views),
             quarter_conservative_white_to_chromatic=sum(v["quarter_white_to_chromatic_with_stable_module_and_mask"] for v in views))

class Controls(unittest.TestCase):
    def test_history(self):history();selected_admission()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);s=(p/prior.PLAYER).read_text()
            self.assertIn('"b"+k',s);self.assertIn('mp+"e0"',s);self.assertIn('mp+"r"',s)
            self.assertIn("96L*Size*Size*4",s);self.assertIn("6291456",(p/prior.TRANSPORT).read_text())
    def test_markers(self):
        arms,_=light.Controls().fixture()
        for a in arms:
            for v in a["views"]:
                for j,f in enumerate(v["frames"]):
                    l=light.LABELS[j%8];f["marker_renderer_enabled"]=l.endswith("_draw") or l.endswith("_repeat")
                    f["marker"]=f'{ARM_PREFIXES[a["name"]][j//8]}v{v["view"]}{contract.FRAMES[l]}' if l in contract.FRAMES else None
        r=dict(arms=arms);self.assertEqual(len(markers(r)),48)
        r["arms"][1]["views"][0]["frames"][17]["marker"]="b0v0d"
        with self.assertRaises(ValueError):markers(r)
    def test_changed_module_and_ambiguity(self):
        w={k:[] for k in MARKERS};s=("draw_indexed",12,1,("v","f"),False,"[]")
        for k in w:
            if k.endswith(("d","r")):w[k]=[s]
        specs={(0,("x",)):dict(declared=set(),full_key=set(),diagnostic=False),(1,("y",)):dict(declared=set(),full_key=set(),diagnostic=True)}
        reverse={("v","f"):list(specs)}
        p=dict(white_to_chromatic=10,contribution_mask_exact=True,background_dependent=0)
        light_rows=[dict(view=v,half=p,quarter=p) for v in range(2)]
        rows=classify(w,12,specs,reverse,set(),light_rows)
        self.assertTrue(all(not v["diagnostic_light_only_module_evidence"] and not v["baseline_candidate_route"]["unique_candidate_key"] for v in rows))
        # An unresolved A cannot certify full A/B/A; a uniquely matched
        # candidate across B levels can still certify the within-B dose.
        for k in w:
            if k.startswith("a") and k.endswith(("d","r")):w[k]=[("draw_indexed",12,1,None,False,"[]")]
        reverse={("v","f"):[(1,("y",))]}
        rows=classify(w,12,specs,reverse,set(),light_rows)
        self.assertTrue(all(v["diagnostic_light_only_module_evidence"] and not v["full_aba_module_evidence"] for v in rows))
        for k in ("b2v0d","b2v0r"):w[k]=[("draw_indexed",12,1,("v","different"),False,"[]")]
        rows=classify(w,12,specs,reverse,set(),light_rows)
        self.assertFalse(rows[0]["diagnostic_light_only_module_evidence"]);self.assertEqual(rows[0]["quarter_white_to_chromatic_with_stable_module_and_mask"],0)
        self.assertTrue(rows[1]["diagnostic_light_only_module_evidence"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","controls","verify"))
    for k in ("out","baseline","observed","bundle-verify","build","thread","apk","layer","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o=dict(status="AUTHORED_FIFTH_RESIDUAL_LIGHT_ROUTE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),marker_windows=48,planned_frames=96,actual_guest=False,actual_layer_capture=False,actual_player_build=False,game_runtime=False,XAPK=False)
    else:
        o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,actual_selected_module_identity_verified=False,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
        try:verify(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_RESIDUAL_LIGHT_ROUTE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("OBSERVED_","AUTHORED_")) else 2
if __name__=="__main__":raise SystemExit(main())
