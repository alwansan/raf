"""Source-free end-to-end orchestration controls for the fifth residual verifier.

The actual verify() is invoked on synthetic same-input files, real authored
SPIR-V, strict transport receipts, 96 raster frames and a complete 564-key
synthetic catalog. Only original Unity bundle decoding and historic raster
expected values are mocked. No real APK, Unity editor, Android or game evidence.
"""
import argparse,copy,io,json,subprocess,tarfile,tempfile,unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tools.white_mesh_batch import wm01_fifth_residual_light_route as route

light=route.light;raster=route.raster;aba=route.aba;catalog=route.routes
sha=route.sha;load=route.load

def write_json(path,value):
    path.write_text(json.dumps(value,sort_keys=True)+"\n")

def write_tar(path,files):
    with tarfile.open(path,"w",format=tarfile.USTAR_FORMAT) as t:
        for name,b in sorted(files.items()):
            ti=tarfile.TarInfo(name);ti.size=len(b);ti.mode=0o600
            t.addfile(ti,io.BytesIO(b))

def compile_modules(root):
    v=root/"fixture.vert";f=root/"fixture.frag"
    v.write_text("#version 450\nvoid main(){gl_Position=vec4(0,0,0,1);}\n")
    f.write_text("#version 450\nlayout(location=0) out vec4 color;void main(){color=vec4(.2,.4,.6,1);}\n")
    result=[]
    for p in (v,f):
        out=p.with_suffix(p.suffix+".spv")
        subprocess.run(["glslangValidator","-V","--target-env","vulkan1.1","-o",str(out),str(p)],check=True,stdout=subprocess.DEVNULL,timeout=30)
        result.append(out.read_bytes())
    return result

def synthetic_catalog(v,f):
    packet={"lanes":[]};ref={}
    for lane,(n,added) in enumerate(zip(catalog.COUNTS,catalog.ADDED,strict=True)):
        names=[f"KEY{j}" for j in range(n)]
        packet["lanes"].append(dict(ordinal=lane,source_pass=lane,pass_name=f"WM01_PASS_{lane}",fixed_names=[],
              keywords=[dict(name=k) for k in names],variants=[dict(keywords=[k],diagnostic_addition=j<added) for j,k in enumerate(names)]))
        for j,k in enumerate(names):
            ref[(lane,(k,))]=(sha(f"v:{lane}:{j}".encode()),sha(f"f:{lane}:{j}".encode()))
    assert catalog.ADDED[0]>0
    ref[(0,("KEY0",))]=(sha(v),sha(f))
    assert len(catalog.route_specs(packet))==len(ref)==564
    return packet,ref

def bundle_receipt(run):
    q=dict(run_id=run,status="OBSERVED_FIFTH_SHADER_TRANSACTION_ABA",phase="complete")
    q.update(dict(actual_unity_scene_imports=9,android_scene_bundles=9,material_control_bundles=3,candidate_scene_bundles=3,candidate_scene_module_pairs_exact=1692,candidate_control_module_pairs_exact=564,local_vectors_numeric_exact=207,mesh_geometry_fields_exact=90,material_slots_exact=81,texture_payload_matches=36))
    q.update({k:True for k in ("all_texture_signatures_invariant","mesh_hierarchy_invariant","exact_rollback","candidate_source_identity_exact","private_payload_unchanged")})
    q.update({k:False for k in ("actual_draw_capture_observed","actual_engine_selected_route_verified","game_runtime","physical_phone","production_modified","original_payload_exported","preserved_consumer_admitted_for_repair","XAPK")})
    return q

def guest_fixture(root,modules):
    run="fixture-only-1";off=root/"off";on=root/"on"
    off.mkdir();on.mkdir()
    apk=root/"fixture.apk";apk.write_bytes(b"synthetic_not_an_apk")
    layer=root/"fixture.so";layer.write_bytes(b"synthetic_not_a_layer")
    build=root/"build.json";thread=root/"thread.json";bundle=root/"bundle.json"
    write_json(build,dict(status="OBSERVED_AUTHORED_PLAYER_BUILD",run_id=run,child_exit=0,build=dict(graphics_api="Vulkan",probe_mode="bundle",android_vulkan_only=True,linear=True,x86_64_enum=True,apk_bytes=apk.stat().st_size,apk_sha256=sha(apk.read_bytes()))))
    write_json(thread,dict(run_id=run,requested=False,after=False,graphics_jobs=False))
    write_json(bundle,bundle_receipt(run))
    arms,raw=light.Controls().fixture();specs=[]
    for arm,name in zip(arms,raster.FILES,strict=True):
        data=("authored synthetic "+name).encode()
        specs.append(dict(name=arm["name"],file=name,sha256=sha(data),normal_native=False,materials=[dict(keywords=["KEY0"],slots=[dict(texture=j if j<4 else -1) for j in range(9)])],textures=[{}, {}, {}, {}]))
        for d in (off,on):(d/name).write_bytes(data)
        arm.update({k:True for k in raster.factor.FLAGS})
        arm.update(scene_valid_before=True,scene_loaded_before=True,scene_active_exact=True,scene_already_active=True,scene_activation_attempted=False,scene_activation_returned_true=False,hierarchy_depth=8,shader_names_exact=1,shader_supported_rows=1,keyword_rows_exact=1,exposed_slot_rows=9,uv_exact=9,nonnull_exact=4,texture_partition=4,texture_shapes_exact=4,null_exact=5,bump_native_expected=False,native_bump_exact=False,bump_sampler_exact=False)
        for view in arm["views"]:
            for j,fr in enumerate(view["frames"]):
                label=light.LABELS[j%8]
                fr["marker_renderer_enabled"]=label.endswith("_draw") or label.endswith("_repeat")
                fr["marker"]=f'{route.ARM_PREFIXES[arm["name"]][j//8]}v{view["view"]}{route.contract.FRAMES[label]}' if label in route.contract.FRAMES else None
    packet=dict(run_id=run,case_index=0,depth=8,index_count=12,arms=specs)
    for d in (off,on):write_json(d/"input.json",packet)
    receipt=dict(status="OBSERVED",phase="complete",run_id=run,input_sha256=sha((off/"input.json").read_bytes()),case_index=0,unity_version="2021.3.45f2",guest_api=30,backend="Vulkan",device_family="lavapipe",graphics_multi_threaded=False,android_player=True,linear=True,all_bundles_unloaded=True,width=light.SIZE,height=light.SIZE,arms=arms)
    for d,kind in ((off,"baseline"),(on,"observed")):
        write_json(d/"receipt.json",receipt);(d/"traced-raster.rgba").write_bytes(raw)
        write_json(d/"guest-safe.json",dict(run_id=run,apk_sha256=sha(apk.read_bytes()),layer_arm=kind,layer_sha256=sha(layer.read_bytes()),android_api=30,requested_gpu="lavapipe",layer_disabled_exact=kind=="baseline",layer_enabled_exact=kind=="observed",clean_exit=True,process_exit_observed=True,four_input_byte_comparisons=True,raster_pulled=True,fatal_signal_count=0,java_fatal_count=0,matched_process_records=0))
        write_json(d/"boot-diagnostic-safe.json",dict(apk_sha256=sha(apk.read_bytes()),exit=0))
    # History for this authored fixture is separately derived from the
    # original-intensity frames. Never overwrite real recorded history.
    _,base=light.frames_and_replay(arms,raw)
    synthetic_history={"cases":[{"views":base}]}
    files={};serial=0
    for m in route.MARKERS:
        if not m.endswith(("d","r")):continue
        stem=f"{m}-{serial}";serial+=1
        complete=m.startswith("b")
        r=dict(schema=1,marker=m,kind="draw_indexed",count=12,instances=1,complete=complete,dynamic_vertex=False,vertex_entry="main" if complete else "",fragment_entry="main" if complete else "",bindings=[],attributes=[],bound=[])
        files[stem+".json"]=json.dumps(r).encode()
        if complete:
            files[stem+".vert.spv"],files[stem+".frag.spv"]=modules
    write_tar(off/"trace.tar",{});write_tar(on/"trace.tar",files)
    shader=SimpleNamespace(read_typetree=lambda: {})
    renderer=SimpleNamespace(type=SimpleNamespace(name="MeshRenderer"),read_typetree=lambda:{"m_Materials":[{}]})
    resolver=SimpleNamespace(ptr=lambda *a:object())
    candidate,ref=synthetic_catalog(*modules)
    scene=root/"scene";scene.mkdir()
    write_json(scene/"input.json",dict(run_id=run,candidate_lanes=candidate["lanes"]))
    write_json(scene/"receipt.json",dict(run_id=run,arms=[{},dict(name="B",scenes=[dict(bundle_sha256=specs[1]["sha256"])])]))
    args=SimpleNamespace(run_id=run,case_index=0,baseline=off,observed=on,apk=apk,layer=layer,build=build,thread=thread,bundle_verify=bundle,decoder=root/"unused")
    return SimpleNamespace(args=args,history=synthetic_history,packet=packet,scene=scene,candidate=candidate,ref=ref,renderer=renderer,resolver=resolver,shader=shader,files=files)

def invoke(f,actual=None):
    # Real history admission outside patch; isolate only the synthetic baseline
    # comparison and Unity bundle parse boundary. All other verify gates execute.
    route.history();route.selected_admission()
    with ExitStack() as s:
        for obj,name,value in (
            (light,"history",f.history),(raster,"expected_packet",(f.packet,[])),
            (aba,"reference",(f.candidate,f.ref)),
            (aba.baseline,"open_bundle",([f.renderer],f.resolver)),
            (aba,"material",(None,None,None,f.shader)),
            (catalog,"actual_catalog",f.ref if actual is None else actual)):
            s.enter_context(patch.object(obj,name,return_value=value))
        s.enter_context(patch.object(aba,"ROOT",f.scene))
        o={"status":"INCONCLUSIVE","phase":"history"}
        route.verify(f.args,o)
        return o

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
        cls.modules=compile_modules(cls.root)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def fresh(self):
        p=Path(tempfile.mkdtemp(dir=self.root));return guest_fixture(p,self.modules)
    def test_positive_full_orchestration(self):
        q=invoke(self.fresh())
        self.assertEqual(q["status"],"OBSERVED_FIFTH_RESIDUAL_LIGHT_ROUTE_CENSUS")
        self.assertEqual(q["layer_off_on_frames_exact"],96)
        self.assertEqual(q["marker_windows"],48)
        self.assertEqual(q["observed_draw_records"],24)
        self.assertEqual(q["catalog_keys"],564)
        self.assertTrue(q["actual_selected_module_identity_verified"])
        self.assertFalse(q["full_aba_module_identity_verified"])
        self.assertEqual(q["half_conservative_white_to_chromatic"],2)
        self.assertEqual(q["quarter_conservative_white_to_chromatic"],0)
    def test_changed_observed_input(self):
        f=self.fresh();p=f.args.observed/"input.json";p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):invoke(f)
    def test_corrupt_guest_bindings(self):
        f=self.fresh()
        for root in (f.args.baseline,f.args.observed):
            p=root/"receipt.json";q=load(p);q["arms"][1]["uv_exact"]=8;write_json(p,q)
        with self.assertRaises(ValueError):invoke(f)
    def test_corrupt_paired_frame(self):
        f=self.fresh();p=f.args.observed/"traced-raster.rgba";b=bytearray(p.read_bytes());b[0]^=1;p.write_bytes(b)
        with self.assertRaises(ValueError):invoke(f)
    def test_catalog_mismatch(self):
        f=self.fresh();actual=dict(f.ref);k=next(iter(actual));actual[k]=("e"*64,"f"*64)
        with self.assertRaises(ValueError):invoke(f,actual)
    def test_capture_entry_mismatch(self):
        f=self.fresh();n=next(x for x in f.files if x.startswith("b") and x.endswith(".json"));q=json.loads(f.files[n]);q["fragment_entry"]="other";f.files[n]=json.dumps(q).encode();write_tar(f.args.observed/"trace.tar",f.files)
        with self.assertRaises(ValueError):invoke(f)
    def test_transport_failure(self):
        f=self.fresh();p=f.args.observed/"guest-safe.json";q=load(p);q["four_input_byte_comparisons"]=False;write_json(p,q)
        with self.assertRaises(ValueError):invoke(f)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    o=dict(status="AUTHORED_RESIDUAL_VERIFIER_ORCHESTRATION_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_guest=False,actual_unity_bundle_decode=False,original_assets_loaded=False,original_history_pixels_mocked=True,authored_spirv_validated_by_positive_control=r.wasSuccessful(),game_runtime=False,XAPK=False)
    write_json(a.out,o);print("WM01_RESIDUAL_VERIFIER_ORCHESTRATION "+json.dumps(o,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
