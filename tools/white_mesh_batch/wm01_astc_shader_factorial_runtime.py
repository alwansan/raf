"""Actual seven-arm Vulkan guest admission and independent raster verifier.

Source-free player generated separately; consume only private same-job scene
bundles that passed the full candidate / original material / ASTC gate.
No guest-side material reconstruction. Public output contains aggregates only.
"""
import argparse,json,shutil,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_shader_factorial_scene as scene
from tools.white_mesh_batch import wm01_astc_shader_factorial_raster_contract as raster
from tools.white_mesh_batch import wm01_sample_scene_runtime as runtime
from tools.white_mesh_batch import wm01_astc_normal_scene_contrast as prior_scene
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary

need=scene.need;load=scene.load;sha=scene.sha
NAMES=raster.NAMES;FILES=raster.FILES;ROOT=scene.ROOT
FLAGS=runtime.ARM_FLAGS+("bump_exposed","bump_texture_shape_exact")
PHASES=("start","environment","input","complete",*(p+n for p in ("load_","draw_","unload_") for n in NAMES))
SAMPLER_KEYS={"filter_mode","aniso","mip_bias_bits","wrap_u","wrap_v","wrap_w"}

def history():
    scene.history()
    a=load(Path("clients/WHITE_MESH/actual-47974023346.json"));q=a["observation"]
    need(a["run_id"]==47974023346 and a["job_id"]==147166869861 and a["head_sha"]=="f5c8d14510f40ce6d3e90a584b9fc9caf95304fa" and a["conclusion"]=="success" and a["authored_controls"]==3)
    need(q["status"]=="AUTHORED_SEVEN_ARM_RASTER_ORACLE_CONTROLS" and q["ordered_arms"]==7 and q["frames_per_case"]==112 and q["raster_bytes_per_case"]==raster.TOTAL and q["synthetic_factor_interaction_verified"] and q["corrupt_hash_and_rollback_rejected"] and q["guest_source_generated"] and q["transport_bash_syntax_verified"])
    need(q["actual_player_build"] is q["actual_android_guest"] is q["game_runtime"] is False)
    b=load(Path("clients/WHITE_MESH/actual-47976523120.json"));z=b["observation"]
    need(b["run_id"]==47976523120 and b["job_id"]==147175136050 and b["head_sha"]=="e5cd7ddad55efcaf275890af58c6a8089d7973d3" and b["conclusion"]=="success" and b["authored_controls"]==7)
    need(z["status"]=="OBSERVED_SOURCE_FREE_FACTORIAL_ANDROID_PLAYER_BUILD" and z["native_abis"]==["x86_64"] and z["required_elf_x86_64_exact"]==3 and z["il2cpp_metadata_present"] and z["linear"] and z["vulkan_only"] and z["mt_off"] and z["apk_bytes"]==12466934 and z["apk_sha256"]=="f2322c6f5901f4589d1ff5fb1edd976603d48e930facedf02d4bf5ec0a06ed6b")
    need(z["game_assets_acquired"] is z["android_guest"] is z["game_runtime"] is False)

def bundle_gate(v):
    need(v["status"]=="OBSERVED_SAME_SOURCE_FACTORIAL_SCENE_ANDROID_BUNDLES" and v["phase"]=="complete")
    need(v["actual_scene_imports"]==v["scene_bundles"]==v["completed_scene_bundles"]==28 and v["control_bundles"]==7 and v["scene_slots_exact"]==252 and v["candidate_scene_bundles"]==12 and v["candidate_scene_pairs_exact"]==12*524 and v["normal_native_scene_bindings"]==8)
    need(all(v[k] is True for k in ("all_texture_control_payloads_invariant","critical_geometry_layout_exact","mesh_hierarchy_invariant","exact_rollback","source_shader_identity_exact","observed_case3_normal_encoding_only")))
    need(v["critical_geometry_exact"] is v["upper_bits_semantics_verified"] is False and v["vertex_api_layout_observations"]==28 and v["raw_geometry_fields_exact_per_case"]==[10,10,10,9])
    need(v["game_runtime"] is v["physical_phone"] is v["production_modified"] is v["original_payload_exported"] is v["XAPK"] is False)
    scene.vertex.receipt_rows(v["geometry_cases"])

def texture_spec(sig,native=None):
    w,h,m,f,n,d=sig
    need(all(type(x) is int and x>0 for x in (w,h,m,f,n)) and len(d)==64 and all(x in "0123456789abcdef" for x in d))
    s=dict(width=w,height=h,mips=m,format=f,native=native is not None)
    if native is not None:
        need(sig==(native["width"],native["height"],native["mips"],48,native["bytes"],native["sha256"]) and set(native["sampler"])==SAMPLER_KEYS and all(type(x) is int for x in native["sampler"].values()))
        s.update(bytes=n,sha256=d,sampler=native["sampler"])
    return s

def runtime_slots(wanted,signatures,native):
    need(len(wanted)==9 and len({x["name"] for x in wanted})==9)
    keys=sorted({(x["guid"],x["file_id"]) for x in wanted if x["file_id"]})
    need(len(keys)==sum(x["file_id"]!=0 for x in wanted) and 1<=len(keys)<=8 and set(keys)==set(signatures))
    bump=next(x for x in wanted if x["name"]=="_BumpMap")
    need(bump["file_id"]==2800000)
    nkey=(native["guid"],native["file_id"])
    need((nkey in keys)==(bump["guid"]==nkey[0]))
    specs=[texture_spec(signatures[k],native if k==nkey else None) for k in keys]
    slots=[dict(name=x["name"],texture=keys.index((x["guid"],x["file_id"])) if x["file_id"] else -1,scale=x["scale"],offset=x["offset"]) for x in wanted]
    return specs,slots

def expected_packet(a):
    history();bundle_gate(load(a.bundle_verify))
    i=a.case_index;need(type(i) is int and 0<=i<4)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["rollback_bytes_exact"] is True and [x["name"] for x in r["arms"]]==list(NAMES))
    need(len(p["scenes"])==len(p["materials"])==4 and len(p["files"])==60)
    q,m=p["scenes"][i],p["materials"][i];need(q["case_index"]==m["case_index"]==i)
    need(q["layer"] in range(32) and len(q["chain"]) in (7,9,10) and len(q["world"])==16 and q["vertex_count"]>0 and q["index_count"]>0)
    runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    arms=[];sources=[];texture_rows=[]
    for k,(arm,(name,n,c)) in enumerate(zip(r["arms"],scene.ARMS,strict=True)):
        z=arm["scenes"][i];need(z["case_index"]==i and z["built"] and z["phase"]=="complete" and z["slots_exact"]==9)
        path=ROOT/"scene-bundles"/f"case{i}"/name/"wm01-astc-scene";objects,resolver=scene.open_bundle(path,z)
        rr=[x for x in objects if x.type.name=="MeshRenderer"];need(len(rr)==1)
        matref=rr[0].read_typetree()["m_Materials"];need(len(matref)==1)
        obj=resolver.ptr(rr[0],matref[0],"Material");tree=obj.read_typetree()
        sh=resolver.ptr(obj,tree["m_Shader"],"Shader",engine=True);need(sh is not None)
        names=[arm["shader_names"][i]]
        need((names==[p["candidate_name"]])==c)
        if c:need(not isinstance(sh,tuple) and binary.shader_name(sh)==p["candidate_name"])
        elif isinstance(sh,tuple):need(sh[2]==m["shader_file_id"])
        else:need(binary.shader_name(sh)==names[0])
        wanted=m["b_slots" if n else "a_slots"];actual=binary.bundle_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);need(set(actual)=={x["name"] for x in wanted})
        signatures={};oracle={};objectkeys=set()
        for x in wanted:
            pp,uv=actual[x["name"]];t=resolver.ptr(obj,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
            need(binary.uv_bits(uv)==binary.uv_bits(x["scale"]+x["offset"]))
            if not x["file_id"]:need(t is None);continue
            need(t is not None and binary.objkey(t) not in objectkeys);objectkeys.add(binary.objkey(t))
            sig=binary.texture_sig(t);key=(x["guid"],x["file_id"]);need(key not in signatures)
            signatures[key]=sig;oracle[x["guid"]]=sig
        scene.check_material(resolver,obj,m,i,n,c,oracle)
        textures,slots=runtime_slots(wanted,signatures,m["normal"])
        need(sum(x["native"] for x in textures)==int(n))
        arms.append(dict(name=name,file=FILES[k],sha256=z["bundle_sha256"],shaders=names,materials=[dict(ordinal=0,keywords=m["keywords"],slots=slots)],textures=textures,normal_native=n,shader_candidate=c))
        sources.append(path);texture_rows.append(signatures)
    for k,(name,n,c) in enumerate(scene.ARMS):
        want=texture_rows[1] if n else texture_rows[0];need(texture_rows[k]==want)
        need(arms[k]["materials"]==arms[1 if n else 0]["materials"] and arms[k]["textures"]==arms[1 if n else 0]["textures"])
        need(arms[k]["shaders"]==arms[3 if c else 0]["shaders"])
    return dict(run_id=a.run_id,case_index=i,scene=q["scene"],layer=q["layer"],world=q["world"],depth=len(q["chain"]),vertex_count=q["vertex_count"],index_count=q["index_count"],arms=arms),sources

def prepare(a):
    p,sources=expected_packet(a);need(not a.guest.exists());a.guest.mkdir(mode=0o700)
    for x,src in zip(p["arms"],sources,strict=True):
        dest=a.guest/x["file"];need(not dest.exists());shutil.copyfile(src,dest);need(sha(dest.read_bytes())==x["sha256"])
    (a.guest/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    print(f"WM01_FACTORIAL_GUEST_STAGE=PASS case={a.case_index} bundles=7 slots=63")

def safe_progress(r):
    allowed=("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException","ArgumentNullException","IndexOutOfRangeException","NotSupportedException")
    def phase(k):return r.get(k) if r.get(k) in PHASES else "unknown"
    out=dict(status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",phase=phase("phase"),failed_phase=phase("failed_phase"),failure_category=r.get("failure_category") if r.get("failure_category") in allowed else None,failure_line=r.get("failure_line") if type(r.get("failure_line")) is int and 0<r["failure_line"]<=1000 else None,arms=[])
    for arm in r.get("arms",[])[:7]:
        z=dict(name=arm.get("name") if arm.get("name") in NAMES else "unknown")
        for k in (*FLAGS,*prior_scene.SCENE_FLAGS,"native_bump_exact","bump_native_expected","bump_sampler_exact"):z[k]=arm.get(k) is True
        for k in runtime.ARM_COUNTS:z[k]=arm.get(k) if type(arm.get(k)) is int and 0<=arm[k]<=256 else None
        z["captured_frames"]=sum(min(8,len(v.get("frames",[]))) for v in arm.get("views",[])[:2])
        out["arms"].append(z)
    return out

def guest_arm(x,p,depth):
    need(x["name"]==p["name"] and prior_scene.admit_scene_state(x) and all(x[k] is True for k in FLAGS))
    need(x["hierarchy_depth"]==depth and x["shader_names_exact"]==x["shader_supported_rows"]==x["keyword_rows_exact"]==1)
    slots=p["materials"][0]["slots"];nonnull=sum(s["texture"]>=0 for s in slots)
    need(len(slots)==x["exposed_slot_rows"]==x["uv_exact"]==9 and x["nonnull_exact"]==x["texture_partition"]==x["texture_shapes_exact"]==nonnull==len(p["textures"]) and x["null_exact"]==9-nonnull)
    n=p["normal_native"]
    need(x["bump_native_expected"] is n and x["native_bump_exact"] is n and x["bump_sampler_exact"] is n)

def verify(a,o):
    history();bundle_gate(load(a.bundle_verify));build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    o["phase"]="guest_receipt"
    p=load(a.guest/"input.json");r=load(a.guest/"receipt.json");o["guest_progress"]=safe_progress(r)
    expected,_=expected_packet(a);need(p==expected)
    for x in p["arms"]:need(sha((a.guest/x["file"]).read_bytes())==x["sha256"])
    g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
    o.update(transport_clean_exit=g.get("clean_exit") is True,transport_eight_input_byte_comparisons=g.get("eight_input_byte_comparisons") is True,transport_raster_pulled=g.get("raster_pulled") is True)
    need(g["run_id"]==p["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["android_api"]==30 and g["requested_gpu"]=="lavapipe" and g["process_exit_observed"] is g["clean_exit"] is g["eight_input_byte_comparisons"] is g["layer_disabled_exact"] is g["raster_pulled"] is True)
    o["phase"]="actual_runtime_bindings"
    need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["case_index"]==p["case_index"]==a.case_index and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is r["astc4_texture_supported"] is r["astc4_sample_supported"] is True)
    need(r["width"]==r["height"]==raster.SIZE and len(r["arms"])==7)
    for x,z in zip(r["arms"],p["arms"],strict=True):guest_arm(x,z,p["depth"])
    o["phase"]="private_dual_background_raster"
    rows=raster.measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
    visible={n:sum(any(z["coverage"]["baseline_union"]>0 for z in v["comparisons"] if z["first"]==n) or any(z["coverage"]["candidate_union"]>0 for z in v["comparisons"] if z["second"]==n) for v in rows) for n in ("A","N","S","SN")}
    o.update(status="OBSERVED_SEVEN_ARM_ASTC_SHADER_ANDROID_VULKAN_RASTER",phase="complete",backend="Vulkan",device_family="lavapipe",guest_api=30,actual_scene_loads=7,actual_exposed_slots_exact=63,native_bound_arms=2,private_frames=112,exact_repeat_rollback=True,all_bindings_stable=True,visible_views=visible,candidate_no_magenta=all(v["metrics"][n]["magenta_like"]==0 for n in ("S","SN") for v in rows),android_runtime_draw_verified=all(x==2 for x in visible.values()),views=rows)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_bundle_gate(self):
        v=dict(status="OBSERVED_SAME_SOURCE_FACTORIAL_SCENE_ANDROID_BUNDLES",phase="complete",actual_scene_imports=28,scene_bundles=28,completed_scene_bundles=28,control_bundles=7,scene_slots_exact=252,candidate_scene_bundles=12,candidate_scene_pairs_exact=6288,normal_native_scene_bindings=8,geometry_cases=[scene.vertex.observe(*scene.vertex.Controls().fixture(i),i) for i in range(4)],vertex_api_layout_observations=28,raw_geometry_fields_exact_per_case=[10,10,10,9],observed_case3_normal_encoding_only=True,critical_geometry_exact=False,upper_bits_semantics_verified=False)
        v.update({k:True for k in ("all_texture_control_payloads_invariant","critical_geometry_layout_exact","mesh_hierarchy_invariant","exact_rollback","source_shader_identity_exact")});v.update({k:False for k in ("game_runtime","physical_phone","production_modified","original_payload_exported","XAPK")})
        bundle_gate(v)
        with self.assertRaises(ValueError):bundle_gate(dict(v,candidate_scene_pairs_exact=6287))
        v["geometry_cases"][3]["normal_dimension_raw_export"]=36
        with self.assertRaises(ValueError):bundle_gate(v)
    def test_slots_per_arm(self):
        p="1"*32;n="2"*32;q="3"*32;native=dict(guid=n,file_id=2800000,width=4,height=4,mips=1,bytes=16,sha256="a"*64,sampler={k:0 for k in SAMPLER_KEYS})
        rows=[dict(name="_BumpMap" if i==0 else f"slot{i}",guid=(p if i==0 else q if i==1 else "0"*32),file_id=2800000 if i<2 else 0,scale=[1,1],offset=[0,0]) for i in range(9)]
        png=(4,4,1,34,8,"b"*64);other=(4,4,1,4,64,"c"*64);astc=(4,4,1,48,16,"a"*64)
        a,s=runtime_slots(rows,{(p,2800000):png,(q,2800000):other},native)
        b,t=runtime_slots([dict(rows[0],guid=n)]+rows[1:],{(n,2800000):astc,(q,2800000):other},native)
        self.assertEqual(sum(x["native"] for x in a),0);self.assertEqual(sum(x["native"] for x in b),1);self.assertEqual(s,t);self.assertEqual(b[t[0]["texture"]]["sha256"],native["sha256"])
        with self.assertRaises(ValueError):runtime_slots([dict(rows[0],guid=n)]+rows[1:],{(n,2800000):png,(q,2800000):other},native)
    def test_guest_arm_native_observed(self):
        p=dict(name="SN",normal_native=True,materials=[dict(slots=[dict(texture=0)]+[dict(texture=-1) for _ in range(8)])],textures=[{}])
        x={k:True for k in FLAGS};x.update(name="SN",scene_valid_before=True,scene_loaded_before=True,scene_already_active=True,scene_activation_attempted=False,scene_activation_returned_true=False,scene_active_exact=True,shader_names_exact=1,shader_supported_rows=1,keyword_rows_exact=1,hierarchy_depth=7,exposed_slot_rows=9,uv_exact=9,nonnull_exact=1,texture_partition=1,texture_shapes_exact=1,null_exact=8,bump_native_expected=True,native_bump_exact=True,bump_sampler_exact=True)
        guest_arm(x,p,7)
        with self.assertRaises(ValueError):guest_arm(dict(x,native_bump_exact=False),p,7)
        with self.assertRaises(ValueError):guest_arm(dict(x,scene_active_exact=False),p,7)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"))
    for k in ("bundle-verify","build","thread","apk","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="stage":history();raster.stage(a.out);return 0
    o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_lighting_verified=False,actual_engine_selected_module_pairs_verified=False,original_payload_exported=False,production_modified=False,XAPK=False)
    try:
        if a.mode=="prepare":prepare(a);return 0
        verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    if a.out is not None:a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_FACTORIAL_VULKAN "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
