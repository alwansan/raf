"""Original-derived case2 renderer: ETC, lossless packed RGBA32, ASTC4, ETC rollback.
Preserve the admitted scene, original-route shader, bindings and diagnostic context.
Reproduce prior CPU mip metrics and verify actual guest support.
Measure visual differences, not original full-game equivalence.
"""
import argparse,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_normal_gpu as gpu
from tools.white_mesh_batch import wm01_astc_normal_bundle as astc
from tools.white_mesh_batch import wm01_astc_normal_mip as cpu
from tools.white_mesh_batch import wm01_normal_scene_contrast as normal
from tools.white_mesh_batch import wm01_normal_selected_route as selected
from tools.white_mesh_batch import wm01_native_normal_chain as native
from tools.white_mesh_batch import wm01_sample_mip_cross_codec as cross
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_sample_scene_runtime as runtime
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
need=runtime.need;load=runtime.load;sha=runtime.sha
ROOT=runtime.stage.ROOT
NAMES=("ETC","PACKED","ASTC4","ETC_rollback")
SIZE=coverage.SIZE;FRAME=coverage.FRAME;TOTAL=64*FRAME
def history():
    old=normal.history();selected.history();gpu.history()
    a=load(Path("clients/WHITE_MESH/actual-47944938275.json"));q=a["observation"];g=a["transport"]
    need(a["run_id"]==47944938275 and a["job_id"]==147067876397 and a["head_sha"]=="26b11745e2e656f13057023ee6a08a3b7269cae6" and a["conclusion"]=="success" and a["authored_controls"]==29)
    need(q["status"]=="OBSERVED_ASTC_NORMAL_EXPLICIT_GPU_LOAD" and q["android_astc_gpu_load_verified"] is True and q["observed_levels"]==82 and q["sample_points"]==3880 and q["mismatch_channels"]==q["calibration_mismatch_channels"]==0)
    need(all(q["reported_support"].values()) and g["clean_exit"] is g["two_input_byte_comparisons"] is True and a["bundle"]["levels_exact"]==82)
    b=load(Path("clients/WHITE_MESH/actual-47574459937.json"));v=b["observation"]
    need(b["conclusion"]=="success" and b["head_sha"]=="3d66eae85aad89e93dec817e7c34d2ef780714d0" and v["status"]=="OBSERVED_TARGETED_NORMAL_BINDING_CONTRAST" and v["private_frames"]==64)
    need([x["comparisons"][0]["changed_rgb_positions"] for x in v["views"]]==[240,237])
    return old
def stage_runtime(out):
    history();coverage.stage_runtime(out)
    shutil.copyfile(Path("tools/white_mesh_batch/Wm01AstcNormalSceneContrast.cs"),out/prior.PLAYER)
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'assert [a["name"] for a in r["arms"]]==["A","B","A_rollback"] and [a["file"] for a in r["arms"]]==["bundle","integrated-bundle","mesh-bundle"]','assert r["normal_contrast"] is True and r["case_index"]==2 and len(r["arms"])==1 and r["arms"][0]["file"]=="bundle"')
    t=prior.replace(t,'head -c 3145729','head -c 4194305');t=prior.replace(t,'== 3145728','== 4194304')
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_ASTC4_SCENE_CONTRAST_STAGE=PASS source_free=true")

def target(packet,source):
    q=packet["cases"][2];need(q["case_index"]==2 and len(q["textures"])==3)
    keys=[(x["guid"],x["file_id"]) for x in q["textures"]]
    lookup={(x["guid"],x["file_id"]):x["source"] for x in source["targets"]}
    targets=[(i,k,lookup[k]) for i,k in enumerate(keys) if (lookup[k]["format"],lookup[k]["color_space"],lookup[k]["usage"])==(12,0,3)]
    need(len(targets)==1);i,k,s=targets[0]
    rows=[x for x in q["materials"][0]["slots"] if (x["guid"],x["file_id"])==k]
    need(len(rows)==1 and rows[0]["name"]=="_BumpMap")
    need((s["width"],s["height"],s["mips"])==(1024,1024,11) and s["sampler"] is not None and s["chain_status"]=="OBSERVED_BC_CHAIN")
    return i,k,s

def prepare(a):
    history();need(a.case_index==2)
    normal.prepare(a)
    p=load(a.guest/"input.json");root=a.guest
    packed=(root/"integrated-bundle").read_bytes()
    need(len(packed)==p["normal_bytes"]==5592404 and sha(packed)==p["normal_packed_sha"])
    exe=Path(shutil.which("astcenc") or "");need(exe.is_absolute() and exe.is_file())
    need(subprocess.check_output(["dpkg-query","-W","-f=${Version}","astcenc"],text=True).strip()==cpu.VERSION)
    old=astc.history();expected=[x for x in old["cases"][2]["encoded"] if x["mode"]=="packed" and x["block"]==4];need(len(expected)==1)
    with tempfile.TemporaryDirectory(prefix="wm01-astc4-",dir=root) as d:
        work=Path(d);need(cpu.calibration(str(exe),work)==old["calibration"])
        raw,q=astc.capture_chain(packed,1024,1024,11,4,str(exe),work)
    need(dict(mode="packed",block=4,**q)==expected[0] and len(raw)==1398128)
    (root/"mesh-bundle").write_bytes(raw)
    del p["normal_unpacked_sha"]
    p.update(normal_astc4_sha=sha(raw),normal_astc4_bytes=len(raw))
    (root/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    print("WM01_ASTC4_SCENE_PREPARE=PASS historical_cpu_metrics_exact=true compressed_bytes=1398128")

def measure(arms,raw):
    need([x["name"] for x in arms]==list(NAMES) and len(raw)==TOTAL)
    clears={bg:bytes(color)*(SIZE*SIZE) for bg,color in (("black",(0,0,0,255)),("white",(255,255,255,255)))}
    frames={};off=0
    for a in arms:
        need([v["view"] for v in a["views"]]==[0,1])
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==list(coverage.LABELS))
            seq=[]
            for f in v["frames"]:
                p=raw[off:off+FRAME];off+=FRAME;need(f["bytes"]==len(p)==FRAME and f["sha256"]==sha(p));seq.append(p)
            for j,bg in enumerate(coverage.BACKGROUNDS):
                x=seq[j*4:j*4+4];need(x[0]==x[3]==clears[bg] and x[1]==x[2]);frames[(a["name"],v["view"],bg)]=x[1]
    need(off==TOTAL)
    rows=[]
    for v in range(2):
        for bg in coverage.BACKGROUNDS:need(frames[("ETC",v,bg)]==frames[("ETC_rollback",v,bg)])
        row=dict(view=v,baseline=coverage.raster.measure(clears["black"],frames[("ETC",v,"black")]),comparisons=[])
        for first,second in (("ETC","PACKED"),("ETC","ASTC4"),("PACKED","ASTC4")):
            aa,ab,ba,bb=[frames[(n,v,bg)] for n in (first,second) for bg in coverage.BACKGROUNDS]
            z=coverage.pixel_coverage(aa,ab,ba,bb);mask=[];err=0;count=0;gt=0
            for i in range(0,FRAME,4):
                a,b,c,d=(p[i:i+3] for p in (aa,ab,ba,bb))
                if a==b"\0\0\0" and b==b"\xff\xff\xff" and c==b"\0\0\0" and d==b"\xff\xff\xff":continue
                e=max(abs(x-y) for x,y in zip(a,c));err+=e;count+=e>0;gt+=e>32
            row["comparisons"].append(dict(first=first,second=second,changed_rgb_positions=count,max_rgb_error_sum=err,max_rgb_error_gt32_positions=gt,coverage=z,second_metrics=coverage.raster.measure(clears["black"],ba)))
        rows.append(row)
    return rows

SCENE_FLAGS=("scene_valid_before","scene_loaded_before","scene_already_active","scene_activation_attempted","scene_activation_returned_true","scene_active_exact")
def admit_scene_state(a):
    return all(a.get(k) is True for k in ("scene_valid_before","scene_loaded_before","scene_active_exact")) and ((a.get("scene_already_active") is True and a.get("scene_activation_attempted") is False and a.get("scene_activation_returned_true") is False) or (a.get("scene_already_active") is False and a.get("scene_activation_attempted") is True and a.get("scene_activation_returned_true") is True))

def safe_progress(r):
    phases=("start","environment","input","load","scene_identity","normal_slot","normal_dimensions","normal_unique_slot","normal_source_sampler","native_packed","native_astc4","binding_population","rollback","unload","complete",*("draw_"+x for x in NAMES))
    failures=("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException","InvalidCastException","ArgumentNullException","IndexOutOfRangeException","NotSupportedException")
    flags=("astc4_texture_supported","astc4_sample_supported","scene_load_observed","normal_slot_observed","normal_dimensions_exact","normal_unique_slot_exact","normal_source_sampler_exact","sampler_filter_exact","sampler_aniso_exact","sampler_bias_exact","sampler_wrap_u_exact","sampler_wrap_v_exact","sampler_wrap_w_exact","normal_packed_exact","normal_astc4_exact","normal_rollback_exact","only_normal_binding_changed","all_bundles_unloaded")
    out=dict(guest_status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",guest_phase=r.get("phase") if r.get("phase") in phases else "unknown",failed_phase=r.get("failed_phase") if r.get("failed_phase") in phases else None,guest_failure_category=r.get("failure_category") if r.get("failure_category") in failures else None,failure_line=r.get("failure_line") if type(r.get("failure_line")) is int and 1<=r["failure_line"]<=1000 else None,frames_written=r.get("frames_written") if type(r.get("frames_written")) is int and 0<=r["frames_written"]<=64 else None)
    out.update({k:r.get(k) is True for k in flags})
    out["partial_arms"]=[]
    if type(r.get("arms")) is list:
        for x in r["arms"][:4]:
            if type(x) is not dict:continue
            arm={k:x.get(k) is True for k in (*runtime.ARM_FLAGS,*SCENE_FLAGS)}
            arm.update({k:x.get(k) if type(x.get(k)) is int and 0<=x[k]<=256 else None for k in runtime.ARM_COUNTS})
            arm["name"]=x.get("name") if x.get("name") in NAMES else "unknown"
            arm["captured_frames"]=sum(min(8,len(v.get("frames",[]))) for v in x.get("views",[])[:2] if type(v) is dict and type(v.get("frames")) is list) if type(x.get("views")) is list else 0
            out["partial_arms"].append(arm)
    return out

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=2,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_lighting_verified=False,original_shader_sampling_semantics_verified=False,actual_engine_selected_module_pairs_verified=False,original_payload_exported=False,XAPK=False)
    try:
        old=history();build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk);runtime.case_gate(load(a.bundle_verify),2)
        p=load(a.guest/"input.json");o["phase"]="guest_receipt";r=load(a.guest/"receipt.json");o["guest_progress"]=safe_progress(r)
        g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
        o.update(transport_clean_exit=g.get("clean_exit") is True,transport_four_input_byte_comparisons=g.get("four_input_byte_comparisons") is True,transport_raster_pulled=g.get("raster_pulled") is True)
        o["phase"]="guest";need(g["run_id"]==p["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["clean_exit"] is g["four_input_byte_comparisons"] is g["layer_disabled_exact"] is g["raster_pulled"] is True)
        need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and r["unity_version"]=="2021.3.45f2")
        need(r["case_index"]==2 and r["astc4_texture_supported"] is r["astc4_sample_supported"] is r["normal_packed_exact"] is r["normal_astc4_exact"] is r["normal_rollback_exact"] is r["only_normal_binding_changed"] is True)
        need([x["name"] for x in r["arms"]]==list(NAMES))
        for x in r["arms"]:
            need(admit_scene_state(x))
            need(all(x[k] is True for k in runtime.ARM_FLAGS) and x["shader_supported_rows"]==x["shader_names_exact"]==x["keyword_rows_exact"]==1 and x["hierarchy_depth"]==p["depth"] and x["texture_partition"]==x["texture_shapes_exact"]==x["nonnull_exact"]==3 and x["uv_exact"]==x["exposed_slot_rows"]==9 and x["null_exact"]==6)
        o["phase"]="raster";rows=measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
        ref=load(Path("clients/WHITE_MESH/actual-47574459937.json"))["observation"]["views"]
        for v,z in enumerate(rows):
            need(z["baseline"]==old["views"][v]["candidate"]==ref[v]["baseline"])
            need(z["comparisons"][0]==ref[v]["comparisons"][0])
            need(all(c["coverage"]["dual_background_union_mask_equal"] for c in z["comparisons"]))
            need(all(c["second_metrics"]["magenta_like"]==0 for c in z["comparisons"]))
        o.update(status="OBSERVED_TARGETED_ASTC4_NORMAL_BINDING_CONTRAST",phase="complete",historical_native_contrast_exact=True,astc4_compressed_bytes=1398128,native_bytes=5592404,private_frames=64,repeat_rollback_exact=True,baseline_historical_counters_exact=True,only_normal_binding_changed=True,views=rows,clean_exit=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC4_SCENE_CONTRAST "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:stage_runtime(Path(d)/"stage")
    def test_scene_activation_admission(self):
        already=dict(scene_valid_before=True,scene_loaded_before=True,scene_already_active=True,scene_activation_attempted=False,scene_activation_returned_true=False,scene_active_exact=True)
        new=dict(already,scene_already_active=False,scene_activation_attempted=True,scene_activation_returned_true=True)
        self.assertTrue(admit_scene_state(already));self.assertTrue(admit_scene_state(new))
        for bad in (dict(already,scene_active_exact=False),dict(already,scene_loaded_before=False),dict(already,scene_activation_attempted=True),dict(new,scene_activation_returned_true=False),dict(new,scene_activation_attempted=False),dict(new,scene_valid_before=False)):
            self.assertFalse(admit_scene_state(bad))
    def test_failure_receipt_sanitized(self):
        r=dict(status="INCONCLUSIVE",phase="unload",failed_phase="normal_source_sampler",failure_category="InvalidOperationException",failure_line=217,frames_written=0,normal_slot_observed=True,sampler_bias_exact=False,arms=[dict(name="PACKED",views=[dict(view=0,frames=[dict(label="draw",sha256="private")])],private_payload="secret")])
        q=safe_progress(r);self.assertEqual(q["failed_phase"],"normal_source_sampler");self.assertEqual(q["failure_line"],217);self.assertFalse(q["sampler_bias_exact"]);self.assertEqual(q["partial_arms"][0]["captured_frames"],1);self.assertNotIn("private",json.dumps(q));self.assertNotIn("secret",json.dumps(q))
        self.assertIsNone(safe_progress(dict(failed_phase="private-path",failure_line=1001))["failed_phase"])
    def test_repeat_rollback(self):
        clears={bg:bytes(color)*(SIZE*SIZE) for bg,color in (("black",(0,0,0,255)),("white",(255,255,255,255)))}
        arms=[];raw=bytearray()
        for n in NAMES:
            views=[]
            for v in range(2):
                frames=[]
                for bg in coverage.BACKGROUNDS:
                    empty=clears[bg];draw=bytes((100 if n=="PACKED" else 50,20,30,255))+empty[4:]
                    for label,b in zip(coverage.LABELS[(0 if bg=="black" else 4):(4 if bg=="black" else 8)],(empty,draw,draw,empty)):
                        frames.append(dict(label=label,bytes=len(b),sha256=sha(b)));raw.extend(b)
                views.append(dict(view=v,frames=frames))
            arms.append(dict(name=n,views=views))
        rows=measure(arms,bytes(raw));self.assertEqual(rows[0]["comparisons"][0]["changed_rgb_positions"],1);self.assertEqual(rows[0]["comparisons"][1]["changed_rgb_positions"],0)
        raw[-1]^=1
        with self.assertRaises(ValueError):measure(arms,bytes(raw))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"))
    for n in ("out","bundle-verify","build","thread","apk","guest"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int,default=2);a=p.parse_args()
    if a.mode=="stage":stage_runtime(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
