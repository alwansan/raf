"""New pixel-exact material shader-only A/B/A Android raster gate.

Uses the proven factorial player fixes (active scene handling, exact exposed
texture bindings, stable pointers, explicit failure phase). No ASTC override,
no material reconstruction, no inference of a selected shader route from
pixels. All scene packets, bundles and frames stay private.
"""
import argparse,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_new_material_shader_transaction as aba
from tools.white_mesh_batch import wm01_fifth_shader_raster as historical
from tools.white_mesh_batch import wm01_astc_shader_factorial_runtime as factor
from tools.white_mesh_batch import wm01_astc_shader_factorial_raster_contract as raster
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_sample_scene_runtime as runtime
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior

need=aba.need;load=aba.load;sha=aba.sha
NAMES=runtime.NAMES;FILES=runtime.FILES;ROOT=aba.ROOT
CANDIDATE="Hidden/WM01/FifthFullDiagnostic"

def history():
    aba.history();factor.history();coverage.history()
    p=load(Path("clients/WHITE_MESH/actual-47981811057.json"));q=p["observation"]
    need(p["conclusion"]=="success" and q["status"]=="OBSERVED_FOUR_CASE_FACTORIAL_COLOR_CONTRIBUTION_CENSUS" and q["private_frames"]==448 and q["actual_scene_loads"]==28 and q["actual_exposed_slots_exact"]==252 and q["exact_repeat_rollback"])

def packet_cardinality(p):
    if "breadth_sample_index" in p:
        from tools.white_mesh_batch import wm01_two_material_breadth as breadth
        breadth.packet_shape(p,p["breadth_sample_index"],True);cases=1
    else:cases=3
    need(len(p["scenes"])==cases and 1<=len(p["textures"])<=8 and 0<len(p["files"])<=66)
    need([q["case_index"] for q in p["scenes"]]==list(range(cases)))
    for q in p["scenes"]:
        need(1<=len(q["chain"])<=256 and 0<q["vertex_count"]<=1000000 and 0<q["index_count"]<=6000000 and len(q["world"])==16 and q["layer"] in range(32))
    return len(p["textures"]),3*sum(len(q["chain"])*3 for q in p["scenes"])

def bundle_gate(q,run,p=None):
    if p is None:p=load(ROOT/"input.json")
    n,vectors=packet_cardinality(p)
    if p.get("expanded_692_trial") is True:
        from tools.white_mesh_batch import wm01_expanded_692_scene_trial as expanded
        expanded.history();expanded.gate(q,run,p);return
    from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as normal
    if "breadth_sample_index" in p:
        from tools.white_mesh_batch import wm01_two_material_breadth as breadth
        breadth.history();breadth.gate(q,run,p);return
    if q["status"]==normal.STATUS:
        need(p["run_id"]==run and n==3);normal.history();normal.gate(q,run);return
    need(q["run_id"]==p["run_id"]==run and q["status"]=="OBSERVED_NEW_MATERIAL_SHADER_TRANSACTION_ABA" and q["phase"]=="complete")
    for k,n0 in (("actual_unity_scene_imports",9),("android_scene_bundles",9),("material_control_bundles",3),("candidate_scene_bundles",3),("candidate_scene_module_pairs_exact",1692),("candidate_control_module_pairs_exact",564),("local_vectors_numeric_exact",vectors),("mesh_geometry_fields_exact",90),("material_slots_exact",81),("texture_payload_matches",9*n)):
        need(q[k]==n0)
    need(all(q[k] is True for k in ("all_texture_signatures_invariant","mesh_hierarchy_invariant","exact_rollback","candidate_source_identity_exact","private_payload_unchanged")))
    need(all(q[k] is False for k in ("actual_draw_capture_observed","actual_engine_selected_route_verified","game_runtime","physical_phone","production_modified","original_payload_exported","preserved_consumer_admitted_for_repair","XAPK")))

def admitted_history():
    history();historical.admitted_history()

def aggregate(a,o):
    admitted_history();bundle_gate(load(a.bundle_verify),a.run_id)
    build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    cases=[];views=[]
    for i in range(3):
        q=load(a.safe/f"fifth-vulkan-{i}.json");root=a.private/f"fifth-scene-{i}"
        r=load(root/"receipt.json");p=load(root/"input.json");g=load(root/"guest-safe.json")
        need(q["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA" and q["phase"]=="complete" and q["case_index"]==r["case_index"]==p["case_index"]==i)
        need(g["run_id"]==r["run_id"]==p["run_id"]==a.run_id and g["apk_sha256"]==build["apk_sha256"] and r["input_sha256"]==sha((root/"input.json").read_bytes()))
        need(q["backend"]=="Vulkan" and q["guest_api"]==30 and q["device_family"]=="lavapipe" and q["actual_scene_loads"]==3 and q["actual_exposed_slots_exact"]==27 and q["private_frames"]==48)
        need(all(q[k] is True for k in ("exact_repeat_rollback","all_bindings_stable","transport_clean_exit","transport_four_input_byte_comparisons","transport_raster_pulled")))
        need(q["actual_engine_selected_module_pairs_verified"] is q["game_runtime"] is q["physical_phone"] is q["XAPK"] is False)
        rr=measure(r["arms"],(root/"traced-raster.rgba").read_bytes());need(rr==q["views"] and len(rr)==2)
        need(q["android_runtime_draw_verified"]==all(x["coverage"]["candidate_union"]>0 for x in rr) and q["candidate_no_magenta"]==all(x["candidate"]["magenta_like"]==0 for x in rr))
        cases.append(dict(case_index=i,visible_candidate_views=q["candidate_visible_views"],candidate_no_magenta=q["candidate_no_magenta"],views=rr));views.extend(rr)
    need(len(views)==6)
    c=[v["coverage"] for v in views]
    good=[v for v in views if v["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"]
    o.update(status="OBSERVED_THREE_NEW_MATERIAL_CASE_VULKAN_RASTER_CENSUS",phase="complete",case_count=3,view_count=6,actual_scene_loads=9,actual_exposed_slots_exact=81,private_frames=144,exact_repeat_rollback=True,all_bindings_stable=True,baseline_visible_views=sum(z["baseline_union"]>0 for z in c),candidate_visible_views=sum(z["candidate_union"]>0 for z in c),stable_contribution_mask_views=sum(z["dual_background_union_mask_equal"] for z in c),common_contribution_positions=sum(z["union_intersection"] for z in c),common_rgb_changed=sum(v["common_covered_rgb_changed"] for v in views),white_to_chromatic_positions=sum(z["baseline_white_to_candidate_chromatic_same_pixel"] for z in c),conservative_white_to_chromatic_positions=sum(v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in good),conservative_color_evidence_views=len(good),white_to_black_positions=sum(z["baseline_white_to_candidate_black_same_pixel"] for z in c),white_to_unobserved_positions=sum(z["baseline_white_to_candidate_unobserved"] for z in c),candidate_magenta_like_positions=sum(v["candidate"]["magenta_like"] for v in views),candidate_no_magenta=all(v["candidate"]["magenta_like"]==0 for v in views),android_runtime_draw_verified=all(z["candidate_union"]>0 for z in c),cases=cases)

def player_source():
    s=raster.player_source()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r('Names={"A","N","A_normal_rollback","S","SN","S_normal_rollback","A_final_rollback"}','Names={"A","B","A_rollback"}')
    r('NativeOn={false,true,false,false,true,false,false}','NativeOn={false,false,false}')
    r('ShaderOn={false,false,false,true,true,true,false}','ShaderOn={false,true,false}')
    r('q.arms.Length==7&&q.arms.All','q.arms.Length==3&&q.arms.All')
    r('q.case_index<4','q.case_index<3')
    r('for(int i=0;i<7;i++){\n       gateLine=0;','for(int i=0;i<3;i++){\n       gateLine=0;')
    r('x.file=="arm"+i','x.file==new[]{"bundle","integrated-bundle","mesh-bundle"}[i]')
    r('x.shaders[0]=="Hidden/WM01/IntegratedOriginalRoutes"','x.shaders[0]=="Hidden/WM01/FifthFullDiagnostic"')
    r('r.arms.Count==7&&r.arms.All(x=>x.scene_unloaded)&&stream.Length==112L*Size*Size*4','r.arms.Count==3&&r.arms.All(x=>x.scene_unloaded)&&stream.Length==48L*Size*Size*4')
    r('Need(r.astc4_texture_supported&&r.astc4_sample_supported);','')
    return s

def stage(out):
    history();coverage.stage_runtime(out)
    (out/prior.PLAYER).write_text(player_source())
    subprocess.run(["bash","-n",str(out/prior.TRANSPORT)],check=True)
    print("WM01_NEW_MATERIAL_RASTER_STAGE=PASS source_free=true arms=3 dual_background=true")

def texture_slots(m,signatures,*,allow_null_bump=False):
    keys=sorted(signatures);need(1<=len(keys)<=8 and len(m["slots"])==9 and len({x["name"] for x in m["slots"]})==9)
    rows=[];non=[]
    for x in m["slots"]:
        key=x["guid"];fid=x["file_id"];need(fid in (0,2800000))
        if fid:need(key in signatures);non.append(key)
        else:need(key=="0"*32)
        rows.append(dict(name=x["name"],texture=keys.index(key) if fid else -1,scale=x["scale"],offset=x["offset"]))
    need(len(non)==len(set(non))==len(keys) and set(non)==set(keys))
    need(next(x for x in rows if x["name"]=="_BumpMap")["texture"]>=(-1 if allow_null_bump else 0))
    return [factor.texture_spec(signatures[k]) for k in keys],rows

def expected_packet(a):
    history();verification=load(a.bundle_verify);bundle_gate(verification,a.run_id)
    from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as normal
    from tools.white_mesh_batch import wm01_two_material_breadth as breadth
    distinct=verification["status"]==breadth.STATUS
    from tools.white_mesh_batch import wm01_expanded_692_scene_trial as expanded_trial
    expanded=verification["status"]==expanded_trial.STATUS
    semantic=verification["status"]==normal.STATUS or distinct or expanded
    runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["rollback_bytes_exact"] and r["tracked_exact"])
    packet_cardinality(p)
    name="Hidden/WM01/Expanded692Diagnostic" if expanded else CANDIDATE
    need(p["candidate_name"]==name and (p.get("expanded_692_trial") is True)==expanded and [x["name"] for x in r["arms"]]==list(NAMES))
    i=a.case_index;need(type(i) is int and 0<=i<len(p["scenes"]))
    if expanded:expanded_trial.gate(verification,a.run_id,p,case=i)
    q=p["scenes"][i];m=p["material"];need(q["case_index"]==i)
    arms=[];sources=[];signatures=[]
    for name,f,arm in zip(NAMES,FILES,r["arms"],strict=True):
        z=arm["scenes"][i];need(z["case_index"]==i and z["built"] and z["phase"]=="complete" and z["slots_exact"]==9)
        path=ROOT/"arms"/name/"scenes"/f"case{i}"/"wm01-fifth-scene"
        objects,res=aba.baseline.open_bundle(path,z)
        rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
        refs=rr[0].read_typetree()["m_Materials"];need(len(refs)==1)
        obj=res.ptr(rr[0],refs[0],"Material");tree=obj.read_typetree()
        sig,sk,_=aba.baseline.material_check(res,obj,p,shader_name=arm["shader_name"],expected_texture_count=len(p["textures"]))
        candidate=p["candidate_name"]
        if name=="B":need(sk==("packaged_shader",candidate))
        else:need(arm["shader_name"]!=candidate)
        tex,slots=texture_slots(m,sig,allow_null_bump=distinct or expanded)
        arms.append(dict(name=name,file=f,sha256=z["bundle_sha256"],shaders=[arm["shader_name"]],materials=[dict(ordinal=0,keywords=m["keywords"],slots=slots)],textures=tex,normal_native=False,shader_candidate=name=="B"))
        if semantic:
            projection,_=(breadth.private_layout if distinct or expanded else normal.private_scene)(p,q,z,arm)
            arms[-1]["vertex_layout"]=normal.guest_spec(projection)
        signatures.append(sig);sources.append(path)
    need(signatures[0]==signatures[1]==signatures[2] and arms[0]["textures"]==arms[1]["textures"]==arms[2]["textures"] and arms[0]["materials"]==arms[1]["materials"]==arms[2]["materials"])
    need(arms[0]["shaders"]==arms[2]["shaders"]!=arms[1]["shaders"])
    if semantic:need(arms[0]["vertex_layout"]==arms[1]["vertex_layout"]==arms[2]["vertex_layout"])
    result=dict(run_id=a.run_id,case_index=i,scene=q["scene"],layer=q["layer"],world=q["world"],depth=len(q["chain"]),vertex_count=q["vertex_count"],index_count=q["index_count"],arms=arms)
    if distinct:result["breadth_sample_index"]=p["breadth_sample_index"]
    if expanded:result["expanded_692_trial"]=True
    return result,sources

def prepare(a):
    p,sources=expected_packet(a);need(not a.guest.exists());a.guest.mkdir(mode=0o700)
    for x,src in zip(p["arms"],sources,strict=True):
        dst=a.guest/x["file"];shutil.copyfile(src,dst);need(sha(dst.read_bytes())==x["sha256"])
    (a.guest/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    print(f"WM01_NEW_MATERIAL_GUEST_STAGE=PASS case={a.case_index} bundles=3 slots=27")

def measure(arms,raw):
    # Independently check hashes, repeat/rollback, both exact clear frames.
    rows=coverage.measure(arms,raw);frames={};off=0
    for arm in arms:
        for view in arm["views"]:
            for f in view["frames"]:
                b=raw[off:off+coverage.FRAME];off+=coverage.FRAME
                if f["label"] in ("black_draw","white_draw"):frames[arm["name"],view["view"],f["label"].split("_")[0]]=b
    need(off==len(raw)==coverage.TOTAL)
    for i,row in enumerate(rows):
        z=raster.compare(*[frames[n,i,bg] for n in ("A","B") for bg in coverage.BACKGROUNDS]);need(z["coverage"]==row["coverage"])
        c=z["coverage"];a=row["baseline"];b=row["candidate"];changed=z["common_covered_rgb_changed"]
        if not c["baseline_union"] or not c["candidate_union"]:label="EMPTY_CONTRIBUTION_ARM"
        elif b["magenta_like"]:label="CANDIDATE_MAGENTA_LIKE_PRESENT"
        elif not c["dual_background_union_mask_equal"]:label="COLOR_CONTRIBUTION_MASK_CHANGED"
        elif c["baseline_background_dependent_union"] or c["candidate_background_dependent_union"]:label="BACKGROUND_DEPENDENT_COLOR_CONTRIBUTION"
        elif c["baseline_white_to_candidate_chromatic_same_pixel"]:label="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"
        elif changed:label="RGB_CHANGE_WITHOUT_WHITE_TO_CHROMATIC_EVIDENCE"
        else:label="NO_OBSERVED_RGB_CHANGE"
        row.update(classification=label,common_covered_rgb_changed=changed,common_covered_max_rgb_error_sum=z["common_covered_max_rgb_error_sum"],common_covered_max_rgb_error_gt32=z["common_covered_max_rgb_error_gt32"])
    return rows

def verify(a,o):
    history();bundle_gate(load(a.bundle_verify),a.run_id);build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    o["phase"]="guest_receipt"
    p=load(a.guest/"input.json");r=load(a.guest/"receipt.json")
    o["guest_progress"]=dict(status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",phase=r.get("phase") if r.get("phase") in ("start","environment","input","complete",*(k+n for k in ("load_","draw_","unload_") for n in NAMES)) else "unknown",failure_line=r.get("failure_line") if type(r.get("failure_line")) is int and 0<r["failure_line"]<=1000 else None,arms=[runtime.safe_arm(x) for x in r.get("arms",[])[:3]])
    expected,_=expected_packet(a);need(p==expected)
    for x in p["arms"]:need(sha((a.guest/x["file"]).read_bytes())==x["sha256"])
    g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
    need(g["run_id"]==p["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["android_api"]==30 and g["requested_gpu"]=="lavapipe" and g["process_exit_observed"] is g["clean_exit"] is g["four_input_byte_comparisons"] is g["layer_disabled_exact"] is g["raster_pulled"] is True)
    o["phase"]="runtime_bindings"
    need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["case_index"]==p["case_index"]==a.case_index and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
    need(r["width"]==r["height"]==coverage.SIZE and len(r["arms"])==3)
    from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as normal
    from tools.white_mesh_batch import wm01_two_material_breadth as breadth
    from tools.white_mesh_batch import wm01_expanded_692_scene_trial as expanded_trial
    v=load(a.bundle_verify);distinct=v["status"]==breadth.STATUS;expanded=v["status"]==expanded_trial.STATUS
    for x,z in zip(r["arms"],p["arms"],strict=True):(breadth.guest_arm if distinct or expanded else factor.guest_arm)(x,z,p["depth"])
    if v["status"]==normal.STATUS or distinct or expanded:
        for x,z in zip(r["arms"],p["arms"],strict=True):
            normal.check_guest(z["vertex_layout"],x["layout_before"]);normal.check_guest(z["vertex_layout"],x["layout_after"])
        o.update(android_mesh_api_layout_exact=True,android_layout_observations=6,strict_original_geometry_admitted=(a.case_index in v["strict_case_indices"]) if expanded else v["strict_original_geometry_admitted"] if distinct else False,android_raw_vertex_buffer_observed=False)
    if distinct:
        need(p["breadth_sample_index"]==v["sample_index"]);o.update(sample_index=v["sample_index"],bump_null_arms=sum(x["bump_null_exact"] is True for x in r["arms"]))
    if expanded:need(p.get("expanded_692_trial") is True);o.update(expanded_692_trial=True,candidate_keys=692)
    o["phase"]="private_raster"
    rows=measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
    o.update(status="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA",phase="complete",backend="Vulkan",guest_api=30,device_family="lavapipe",actual_scene_loads=3,actual_exposed_slots_exact=27,private_frames=48,exact_repeat_rollback=True,all_bindings_stable=True,transport_clean_exit=True,transport_four_input_byte_comparisons=True,transport_raster_pulled=True,baseline_visible_views=sum(x["coverage"]["baseline_union"]>0 for x in rows),candidate_visible_views=sum(x["coverage"]["candidate_union"]>0 for x in rows),candidate_no_magenta=all(x["candidate"]["magenta_like"]==0 for x in rows),android_runtime_draw_verified=all(x["coverage"]["candidate_union"]>0 for x in rows),views=rows)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out";stage(root);s=(root/prior.PLAYER).read_text()
            self.assertIn(CANDIDATE,s);self.assertIn("48L*Size*Size*4",s);self.assertNotIn("112L*Size*Size*4",s)
            self.assertIn('NativeOn={false,false,false}',s);self.assertIn('ShaderOn={false,true,false}',s)
    def test_texture_slots(self):
        keys=[str(i)*32 for i in range(1,5)];m=dict(slots=[dict(name="_BumpMap" if i==0 else f"slot{i}",guid=keys[i] if i<4 else "0"*32,file_id=2800000 if i<4 else 0,scale=[1,1],offset=[0,0]) for i in range(9)])
        sig={k:(4,4,1,34,8,"a"*64) for k in keys};tex,slots=texture_slots(m,sig)
        self.assertEqual(len(tex),4);self.assertTrue(all(not x["native"] for x in tex));self.assertEqual([s["texture"] for s in slots],[0,1,2,3,-1,-1,-1,-1,-1])
        with self.assertRaises(ValueError):texture_slots(m,{k:v for k,v in sig.items() if k!=keys[0]})
    def test_dynamic_packet_cardinality(self):
        q=dict(chain=[{}]*6,vertex_count=500,index_count=1200,world=[0]*16,layer=0)
        p=dict(scenes=[dict(q,case_index=i) for i in range(3)],textures=[{}, {}, {}],files=[{}]*16)
        self.assertEqual(packet_cardinality(p),(3,162))
        p["scenes"][0]["vertex_count"]=0
        with self.assertRaises(ValueError):packet_cardinality(p)
    def fixture(self,black=False):
        clears={bg:bytes(c)*(coverage.SIZE**2) for bg,c in (("black",(0,0,0,255)),("white",(255,255,255,255)))}
        arms=[];raw=[]
        for n in NAMES:
            views=[]
            for i in range(2):
                frames=[]
                for bg in coverage.BACKGROUNDS:
                    c=clears[bg];p=bytes((0,0,0,255) if black and n=="B" else (20,100,60,255) if n=="B" else (255,255,255,255))+c[4:]
                    for label,b in zip(("empty0","draw","repeat","empty1"),(c,p,p,c),strict=True):
                        raw.append(b);frames.append(dict(label=bg+"_"+label,bytes=len(b),sha256=sha(b)))
                views.append(dict(view=i,frames=frames))
            arms.append(dict(name=n,views=views))
        return arms,b"".join(raw)
    def test_white_color_and_black_not_improvement(self):
        arms,raw=self.fixture();rows=measure(arms,raw);self.assertTrue(all(x["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION" and x["common_covered_rgb_changed"]==1 for x in rows))
        arms,raw=self.fixture(black=True);rows=measure(arms,raw);self.assertTrue(all(x["coverage"]["baseline_white_to_candidate_black_same_pixel"]==1 and x["classification"]!="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION" for x in rows))
    def test_bad_frame(self):
        arms,raw=self.fixture()
        with self.assertRaises(ValueError):measure(arms,raw[:-1]+b"\0")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","controls","prepare","verify","aggregate"))
    for k in ("bundle-verify","build","thread","apk","guest","out","safe","private"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o=dict(status="AUTHORED_NEW_MATERIAL_RASTER_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_player_build=False,actual_guest=False,actual_engine_selected_module_pairs_verified=False,game_runtime=False,XAPK=False)
    else:
        o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=a.case_index,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_lighting_verified=False,actual_engine_selected_module_pairs_verified=False,original_payload_exported=False,production_modified=False,XAPK=False)
        try:
            if a.mode=="prepare":prepare(a);return 0
            if a.mode=="aggregate":aggregate(a,o)
            else:verify(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NEW_MATERIAL_RASTER "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("OBSERVED_","AUTHORED_")) else 2
if __name__=="__main__":raise SystemExit(main())
