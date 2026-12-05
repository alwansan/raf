"""Actual source-traced Android scene raster A/B/A; raw data stays runner-private."""
import argparse,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_scene_bundle as bundles
from tools.white_mesh_batch import wm01_traced_scene_runtime as base
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import d_android_mesh_raster_contract as raster
need=bundles.need;load=bundles.load;sha=bundles.sha
NAMES=("A","B","A_rollback");FILES=("bundle","integrated-bundle","mesh-bundle")
LABELS=("empty0","draw","repeat","empty1");SIZE=128;FRAME=SIZE*SIZE*4;TOTAL=24*FRAME
ROOT=Path("tools/white_mesh_batch")

def history():
    # Earlier real importer receipt is sufficient to test authored harness.
    # Actual guest preparation additionally requires a complete same-run
    # four-case binary bundle receipt; never substitute this history for it.
    bundles.history()
    base.history()

def stage_runtime(out):
    history();base.stage_runtime(out)
    path=ROOT/"Wm01SampleSceneRuntime.cs"
    raw=path.read_bytes()
    need(len(raw)>0 and len(raw)<=128*1024)
    (out/prior.PLAYER).write_bytes(raw)
    print("WM01_SAMPLE_RUNTIME_STAGE=PASS source_free=true one_case_per_guest=true mt_off=true")

def case_gate(v,i):
    need(type(i) is int and 0<=i<4)
    need(v["status"]=="OBSERVED_FOUR_TRACED_ANDROID_SCENE_BUNDLES_ABA" and v["verified_binary_cases"]==4 and v["editor_scene_bundles_built"]==12 and v["total_exact_candidate_pairs_across_cases"]==2096)
    need(len(v["cases"])==4 and [x["case_index"] for x in v["cases"]]==list(range(4)))
    c=v["cases"][i]
    need(c["admitted"] is True and c["candidate_scene_pair_hashes_exact"]==c["candidate_scene_decoded_pairs"]==524 and c["candidate_scene_keys_missing"]==c["candidate_scene_keys_extra"]==0)
    need(all(c[k] is True for k in ("rollback_binary_graph_exact","mesh_geometry_fields_exact_across_arms","texture_payloads_exact_across_arms","numeric_materials_exact_across_arms","hierarchy_exact_across_arms")))
    need([x["name"] for x in c["arms"]]==list(NAMES) and all(x["binary_slot_gate"] is True for x in c["arms"]))
    return c

def build_gate(build,thread,run,apk=None):
    b=load(build);r=load(thread);q=b["build"]
    need(b["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and b["run_id"]==run and b["child_exit"]==0 and q["graphics_api"]=="Vulkan" and q["probe_mode"]=="bundle" and q["android_vulkan_only"] is True and q["linear"] is True and q["x86_64_enum"] is True)
    need(r["run_id"]==run and r["requested"] is r["after"] is r["graphics_jobs"] is False)
    if apk is not None:need(apk.stat().st_size==q["apk_bytes"] and sha(apk.read_bytes())==q["apk_sha256"])
    return q
def prepare(a):
    history();v=load(a.bundle_verify);case_gate(v,a.case_index)
    packet=load(stage.ROOT/"input.json");b=load(stage.ROOT/"scene-bundle-build.json")
    need(packet["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==sha((stage.ROOT/"input.json").read_bytes()) and b["complete"] is True and len(packet["cases"])==4 and len(b["arms"])==12)
    q=packet["cases"][a.case_index];rows=b["arms"][a.case_index*3:a.case_index*3+3]
    need(q["case_index"]==a.case_index and [x["name"] for x in rows]==list(NAMES) and all(x["case_index"]==a.case_index for x in rows))
    need(len(q["materials"])==1 and 1<=len(q["textures"])<=8 and len(q["chain"]) in (7,9,10))
    build_gate(a.build,a.thread,a.run_id,a.apk)
    # Binary-observed texture format/dimensions/mips, never assumed PNG.
    folder=stage.ROOT/"scene-bundles"/("case"+str(a.case_index))
    z,_=bundles.read_arm(folder/"A"/"wm01-traced-scene",q,rows[0],0,{})
    texkeys=[(x["guid"],x["file_id"]) for x in q["textures"]]
    need(len(set(texkeys))==len(texkeys) and set(texkeys)==set(z["textures"]))
    tex=[]
    for k in texkeys:
        w,h,m,f,_,_=z["textures"][k];tex.append(dict(width=w,height=h,mips=m,format=f))
    mats=[]
    for x in q["materials"]:
        slots=[]
        for s in x["slots"]:
            slots.append(dict(name=s["name"],texture=texkeys.index((s["guid"],s["file_id"])) if s["file_id"] else -1,scale=s["scale"],offset=s["offset"]))
        mats.append(dict(ordinal=x["ordinal"],keywords=x["keywords"],slots=slots))
    need(len(mats[0]["slots"])==9)
    need(not a.guest.exists());a.guest.mkdir(mode=0o700)
    arms=[]
    for n,f,info in zip(NAMES,FILES,rows,strict=True):
        src=folder/n/"wm01-traced-scene";p=a.guest/f
        need(src.stat().st_size==info["bytes"] and sha(src.read_bytes())==info["sha256"])
        shutil.copyfile(src,p);need(sha(p.read_bytes())==info["sha256"])
        arms.append(dict(name=n,file=f,sha256=info["sha256"],shaders=info["shader_names"]))
    need(all(len(x["shaders"])==1 for x in arms) and arms[0]["shaders"]==arms[2]["shaders"] and arms[0]["shaders"]!=arms[1]["shaders"]==["Hidden/WM01/IntegratedOriginalRoutes"])
    packet=dict(run_id=a.run_id,case_index=a.case_index,scene=q["scene"],layer=q["layer"],world=q["world"],depth=len(q["chain"]),vertex_count=q["vertex_count"],index_count=q["index_count"],arms=arms,materials=mats,textures=tex)
    (a.guest/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    print("WM01_SAMPLE_GUEST_STAGE=PASS case="+str(a.case_index)+" bundles=3 materials=1 slots=9")
ARM_FLAGS=("bundle_sha_exact","scene_path_exact","scene_loaded","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","bounds_exact","material_partition_exact","shader_partition_exact","bindings_stable","scene_unloaded")
ARM_COUNTS=("hierarchy_depth","shader_names_exact","shader_supported_rows","keyword_rows_exact","exposed_slot_rows","uv_exact","nonnull_exact","null_exact","texture_partition","texture_shapes_exact")
def safe_arm(x):
    return dict(name=x.get("name") if x.get("name") in NAMES else "unknown",**{k:x.get(k) is True for k in ARM_FLAGS},**{k:x.get(k) if type(x.get(k)) is int and 0<=x[k]<=27 else None for k in ARM_COUNTS},captured_frames=sum(len(v.get("frames",[])) for v in x.get("views",[])[:2]))
def measure(arms,raw):
    need([x["name"] for x in arms]==list(NAMES) and len(raw)==TOTAL)
    clear=bytes((0,0,0,255))*(SIZE*SIZE);offset=0;frames={}
    for a in arms:
        need([v["view"] for v in a["views"]]==[0,1])
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==list(LABELS))
            seq=[]
            for f in v["frames"]:
                b=raw[offset:offset+FRAME];offset+=FRAME;need(f["bytes"]==len(b)==FRAME and f["sha256"]==sha(b));seq.append(b)
            need(seq[0]==seq[3]==clear and seq[1]==seq[2])
            frames[(a["name"],v["view"])]=seq[1]
    need(offset==TOTAL)
    rows=[]
    for v in range(2):
        a,b,c=[frames[(n,v)] for n in NAMES]
        need(a==c)
        aa=raster.measure(clear,a);bb=raster.measure(clear,b)
        rows.append(dict(view=v,baseline=aa,candidate=bb,changed_pixels=sum(a[i:i+4]!=b[i:i+4] for i in range(0,FRAME,4)),repeat_and_rollback_exact=True,
                         near_white_pixel_delta=bb["near_white"]-aa["near_white"],chromatic_pixel_delta=bb["chromatic"]-aa["chromatic"],exact_white_pixel_delta=bb["exact_white"]-aa["exact_white"],visibility_mask_equal=all((a[i:i+3]!=clear[i:i+3])==(b[i:i+3]!=clear[i:i+3]) for i in range(0,FRAME,4))))
    return rows
def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,full_original_scene_import_verified=False,original_payload_exported=False,original_lighting_verified=False,XAPK=False,android_runtime_draw_verified=False)
    try:
        history();build=build_gate(a.build,a.thread,a.run_id,a.apk)
        v=load(a.bundle_verify);case_gate(v,a.case_index);o["case_index"]=a.case_index
        q=load(a.guest/"input.json");need(q["case_index"]==a.case_index)
        r=load(a.guest/"receipt.json");o["phase"]="actual_guest_receipt";need(r["case_index"]==a.case_index)
        o.update(actual_receipt_status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",
            actual_backend=r.get("backend") if r.get("backend") in ("Vulkan","OpenGLES3","Null") else "unknown",device_family=r.get("device_family") if r.get("device_family") in ("lavapipe","other_or_unknown") else "unknown",
            guest_api=r.get("guest_api") if r.get("guest_api") in (30,35) else None,graphics_multi_threaded=r.get("graphics_multi_threaded"),
            guest_phase=r.get("phase") if r.get("phase") in ("start","environment","input","complete",*["load_"+n for n in NAMES],*["draw_"+n for n in NAMES],*["unload_"+n for n in NAMES]) else "unknown",
            guest_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException") else None,
            arms=[safe_arm(x) for x in r.get("arms",[])[:3]])
        g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
        o.update(clean_exit=g["clean_exit"] is True,four_input_byte_comparisons=g["four_input_byte_comparisons"] is True,layer_disabled_exact=g["layer_disabled_exact"] is True)
        need(g["run_id"]==q["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["requested_gpu"]=="lavapipe" and g["android_api"]==30 and g["process_exit_observed"] is True and g["clean_exit"] is True and g["four_input_byte_comparisons"] is True and g["layer_disabled_exact"] is True)
        need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
        need(r["width"]==r["height"]==SIZE and [x["name"] for x in r["arms"]]==list(NAMES))
        for x in r["arms"]:need(all(x[k] is True for k in ARM_FLAGS) and x["shader_names_exact"]==1 and x["hierarchy_depth"]==q["depth"])
        need(g["raster_pulled"] is True)
        o["phase"]="private_raster"
        rows=measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes());o["views"]=rows
        slots=q["materials"][0]["slots"];non=sum(s["texture"]>=0 for s in slots);null=len(slots)-non
        runtime_bindings=[x["exposed_slot_rows"]==x["uv_exact"]==len(slots) and x["nonnull_exact"]==non and x["null_exact"]==null and x["texture_partition"]==x["texture_shapes_exact"]==len(q["textures"]) and x["keyword_rows_exact"]==1 for x in r["arms"]]
        o.update(status="OBSERVED_SINGLE_NEW_SAMPLE_ANDROID_RASTER_ABA",phase="complete",actual_scene_subset_loaded=True,private_raster_frames_exact=24,repeat_rollback_exact=True,
                 actual_exposed_material_bindings_exact=all(runtime_bindings),actual_candidate_exposed_material_bindings_exact=runtime_bindings[1],shader_supported_rows_all_arms=all(x["shader_supported_rows"]==1 for x in r["arms"]),
                 baseline_visible_views=sum(x["baseline"]["contribution"]>0 for x in rows),candidate_visible_views=sum(x["candidate"]["contribution"]>0 for x in rows),
                 candidate_chromatic_views=sum(x["candidate"]["chromatic"]>0 for x in rows),candidate_changed_views=sum(x["changed_pixels"]>0 for x in rows),
                 candidate_no_magenta=all(x["candidate"]["magenta_like"]==0 for x in rows),android_runtime_draw_verified=all(x["candidate"]["contribution"]>0 for x in rows),actual_engine_selected_module_pairs_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAMPLE_SCENE_RUNTIME_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SINGLE_NEW_SAMPLE_ANDROID_RASTER_ABA" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out";stage_runtime(p)
            self.assertEqual(subprocess.run(["bash","-n",str(p/prior.TRANSPORT)]).returncode,0)
    def fixture(self):
        c=bytes((0,0,0,255))*(SIZE*SIZE);x=bytes((255,255,255,255))+c[4:];y=bytes((20,100,60,255))+c[4:]
        arms=[];raw=[]
        for n,d in zip(NAMES,(x,y,x),strict=True):
            views=[]
            for v in range(2):
                fs=[]
                for l,b in zip(LABELS,(c,d,d,c),strict=True):raw.append(b);fs.append(dict(label=l,bytes=len(b),sha256=sha(b)))
                views.append(dict(view=v,frames=fs))
            arms.append(dict(name=n,views=views))
        return arms,b"".join(raw)
    def test_measure(self):
        a,b=self.fixture();r=measure(a,b);self.assertEqual([x["near_white_pixel_delta"] for x in r],[-1,-1]);self.assertEqual([x["chromatic_pixel_delta"] for x in r],[1,1])
    def test_visibility_mask(self):
        a,b=self.fixture();self.assertTrue(all(x["visibility_mask_equal"] for x in measure(a,b)))
    def test_tamper(self):
        a,b=self.fixture()
        with self.assertRaises(ValueError):measure(a,b[:-1]+b"\0")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-runtime","prepare","verify"))
    for n in ("out","guest","bundle-verify","build","thread","apk"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="stage-runtime":stage_runtime(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
