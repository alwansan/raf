"""Actual isolated high-use scene Vulkan: same admitted shader/mesh, five
normal-only arms ETC, lossless packed, packed ASTC4, unpacked ASTC4, rollback.
Private source, payloads and frames only. Not original full-game lighting.
"""
import argparse,json,subprocess,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_high_use_astc4_native_binding as bind
from tools.white_mesh_batch import wm01_astc_normal_scene_contrast as prior_scene
from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as layout

mip=bind.mip;cpu=bind.cpu;need=mip.need;load=mip.load;sha=mip.sha
coverage=raster.coverage;prior=raster.prior;ROOT=raster.ROOT
NAMES=("ETC","PACKED","ASTC4_PACKED","ASTC4_UNPACKED","ETC_rollback")
FRAME=coverage.FRAME;TOTAL=80*FRAME
STATUS="OBSERVED_WM01_HIGH_USE_ASTC4_ANDROID_NORMAL_CONTRAST"

def history():
    bind.history();prior_scene.history()
    r=load(Path("clients/WHITE_MESH/actual-48268262256.json"));q=r["observation"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48268262256,148179124701,"75d2dad4a431891370497d59e87002b11a2e4c62","success",152,24))
    need(r["cleanup_success"] and q["status"]==bind.STATUS and q["exact_rollback"] and q["only_bumpmap_pointer_changed_each_arm"])
    need((q["exact_compiled_mips"],q["native_payloads_exact"],q["source_sampler_exact_textures"],q["candidate_transactions_completed"],q["protected_packet_files"],q["packet_texenv_slots"])==(22,2,2,2,12,9))
    old=load(Path("clients/WHITE_MESH/actual-48209705866.json"))["observation"]
    need(old["status"]=="OBSERVED_WM01_HIGH_USE_HISTORICAL_RASTER_RECONCILIATION" and old["strict_original_geometry_admitted"] and old["conservative_white_to_chromatic_positions"]==38)
    return old["views"]

def player_source():
    s=Path("tools/white_mesh_batch/Wm01AstcNormalSceneContrast.cs").read_text()
    def rep(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    rep("normal_packed_sha,normal_astc4_sha;","normal_packed_sha,normal_astc4_sha,normal_astc4_unpacked_sha,normal_astc4_pair_sha;")
    rep("normal_packed_exact,normal_astc4_exact,normal_rollback_exact","normal_packed_exact,normal_astc4_exact,normal_astc4_unpacked_exact,normal_rollback_exact")
    rep("TextureFormat format){","TextureFormat format,int offset=0,int fullCount=0,string fullHash=null){")
    rep("string path=Path.Combine(root,file);Need(new FileInfo(path).Length==count&&HashFile(path)==expected);\n   var raw=File.ReadAllBytes(path);",
        "string path=Path.Combine(root,file);int whole=fullCount==0?count:fullCount;Need(new FileInfo(path).Length==whole&&HashFile(path)==(fullHash??expected)&&offset>=0&&count>0&&offset<=whole-count);\n   var raw=File.ReadAllBytes(path).Skip(offset).Take(count).ToArray();Need(raw.Length==count&&Hash(raw)==expected);")
    rep('q.case_index==2&&q.normal_slot','q.case_index==0&&q.normal_slot')
    rep('input.shaders[0]=="Hidden/WM01/IntegratedOriginalRoutes"','input.shaders[0]=="Hidden/WM01/FifthFullDiagnostic"')
    rep("Texture2D packed=null,astc4=null;","Texture2D packed=null,astc4=null,unpacked=null;")
    rep('astc4=Native(root,"mesh-bundle",q.normal_astc4_sha,spec,sampler,q.normal_astc4_bytes,TextureFormat.ASTC_4x4);r.normal_astc4_exact=true;',
        'astc4=Native(root,"mesh-bundle",q.normal_astc4_sha,spec,sampler,q.normal_astc4_bytes,TextureFormat.ASTC_4x4,0,2*q.normal_astc4_bytes,q.normal_astc4_pair_sha);r.normal_astc4_exact=true;\n         unpacked=Native(root,"mesh-bundle",q.normal_astc4_unpacked_sha,spec,sampler,q.normal_astc4_bytes,TextureFormat.ASTC_4x4,q.normal_astc4_bytes,2*q.normal_astc4_bytes,q.normal_astc4_pair_sha);r.normal_astc4_unpacked_exact=true;')
    rep('var names=new[]{"ETC","PACKED","ASTC4","ETC_rollback"};var texs=new Texture[]{old,packed,astc4,old};',
        'var names=new[]{"ETC","PACKED","ASTC4_PACKED","ASTC4_UNPACKED","ETC_rollback"};var texs=new Texture[]{old,packed,astc4,unpacked,old};')
    rep("for(int i=0;i<4&&r.failure_category==null;i++)","for(int i=0;i<5&&r.failure_category==null;i++)")
    rep("spec.format=i==1?4:i==2?(int)TextureFormat.ASTC_4x4:originalFormat;","spec.format=i==1?4:(i==2||i==3)?(int)TextureFormat.ASTC_4x4:originalFormat;")
    rep("if(astc4!=null)Destroy(astc4);","if(astc4!=null)Destroy(astc4);if(unpacked!=null)Destroy(unpacked);")
    rep("r.arms.Count==4&&stream.Length==64L*Size*Size*4","r.arms.Count==5&&stream.Length==80L*Size*Size*4")
    rep("Math.Min(64L,stream.Length","Math.Min(80L,stream.Length")
    rep("r.frames_written=64;","r.frames_written=80;")
    # The proven layout adapter has one differently indented anchor in this
    # template. Normalize the one exact line, then use the existing adapter.
    rep("     Need(arm.bindings_stable);","     Need(arm.bindings_stable);")
    s=layout.extend_player(s)
    return s

def stage_runtime(out):
    history();coverage.stage_runtime(out)
    (out/prior.PLAYER).write_text(player_source())
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'assert [a["name"] for a in r["arms"]]==["A","B","A_rollback"] and [a["file"] for a in r["arms"]]==["bundle","integrated-bundle","mesh-bundle"]',
        'assert r["normal_contrast"] is True and r["case_index"]==0 and len(r["arms"])==1 and r["arms"][0]["name"]=="B" and r["arms"][0]["file"]=="bundle"')
    t=prior.replace(t,"head -c 3145729","head -c 5242881");t=prior.replace(t,"== 3145728","== 5242880")
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)

def expected(a):
    history();v=load(a.bundle_verify);p=load(ROOT/"input.json")
    bind.mip.breadth.gate(v,a.run_id,p);need(v["strict_original_geometry_admitted"] and p["breadth_sample_index"]==1)
    st=load(a.native_stage);need(st["status"]=="PREPARED_WM01_HIGH_USE_ASTC4_NATIVE" and st["historical_cpu_metrics_exact"] and st["run_id"]==a.run_id)
    old,sources=raster.expected_packet(a);need(old["case_index"]==0 and len(old["arms"])==3)
    b=old["arms"][1];need(b["name"]=="B" and b["shaders"]==[raster.CANDIDATE] and len(b["textures"])==3)
    z=load(ROOT/mip.PRIVATE);need(z["binding"]==mip.identity(p))
    originals=[(g,v) for g,v in z["targets"].items() if (v["format"],v["color_space"],v["usage"])==(12,0,3)]
    need(len(originals)==1);g,q=originals[0];mip.check_snapshot(q)
    i=sorted(z["targets"]).index(g);slot=next(x for x in b["materials"][0]["slots"] if x["name"]=="_BumpMap")
    need(slot["texture"]==i and b["textures"][i]["format"]==34 and sum(x["texture"]==i for x in b["materials"][0]["slots"])==1)
    need((q["width"],q["height"],q["mips"])==cpu.SHAPE)
    packed,_=bind.native.native.payloads(bytes.fromhex(q["private_payload_hex"]),*cpu.SHAPE)
    raw=packed["packed"];need(len(raw)==5592404)
    n=load(bind.ROOT/"input.json");need(n["run_id"]==a.run_id and len(n["items"])==2)
    astcs=[]
    for j,x in enumerate(n["items"]):
        need(x["case_index"]==j and x["format"]==48 and x["block"]==4 and x["sampler"]==q["sampler"] and x["file"]==f"wm01_astc_{j}_4.astcbin")
        data=(bind.ROOT/x["file"]).read_bytes();need(len(data)==x["bytes"]==1398128 and sha(data)==x["sha256"])
        astcs.append(data)
    pair=b"".join(astcs)
    out={k:old[k] for k in ("run_id","case_index","scene","layer","world","depth","vertex_count","index_count")}
    out.update(normal_contrast=True,normal_slot="_BumpMap",normal_texture_index=i,normal_bytes=len(raw),normal_packed_sha=sha(raw),
               normal_astc4_bytes=len(astcs[0]),normal_astc4_sha=sha(astcs[0]),normal_astc4_unpacked_sha=sha(astcs[1]),normal_astc4_pair_sha=sha(pair),
               normal_sampler=q["sampler"],arms=[dict(name="B",file="bundle",sha256=b["sha256"],shaders=b["shaders"])],
               materials=b["materials"],textures=b["textures"],vertex_layout=b["vertex_layout"])
    scene=sources[1].read_bytes();need(sha(scene)==b["sha256"])
    return out,{"bundle":scene,"integrated-bundle":raw,"mesh-bundle":pair}

def prepare(a):
    p,files=expected(a);need(not a.guest.exists());a.guest.mkdir(mode=0o700)
    for name,data in files.items():(a.guest/name).write_bytes(data)
    (a.guest/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")

def measure(arms,raw):
    need([x["name"] for x in arms]==list(NAMES) and len(raw)==TOTAL)
    frames={};off=0
    for arm in arms:
        need([v["view"] for v in arm["views"]]==[0,1])
        for v in arm["views"]:
            need([f["label"] for f in v["frames"]]==list(coverage.LABELS))
            for f in v["frames"]:
                data=raw[off:off+FRAME];off+=FRAME;need(f["bytes"]==FRAME and f["sha256"]==sha(data))
                frames[(arm["name"],v["view"],f["label"])]=data
    need(off==TOTAL)
    result=[]
    for v in range(2):
        row=dict(view=v,arms={},comparisons=[])
        for name in NAMES:
            for bg,c in (("black",bytes((0,0,0,255))),("white",bytes((255,255,255,255)))):
                a,b,d,e=[frames[name,v,bg+"_"+k] for k in ("empty0","draw","repeat","empty1")]
                need(a==e==c*(coverage.SIZE**2) and b==d)
                need(frames["ETC",v,bg+"_draw"]==frames["ETC_rollback",v,bg+"_draw"])
            row["arms"][name]=coverage.raster.measure(bytes((0,0,0,255))*(coverage.SIZE**2),frames[name,v,"black_draw"])
        for a,b in (("PACKED","ETC"),("PACKED","ASTC4_PACKED"),("PACKED","ASTC4_UNPACKED"),("ETC","ASTC4_PACKED"),("ETC","ASTC4_UNPACKED")):
            aa,ab,ba,bb=[frames[n,v,bg+"_draw"] for n in (a,b) for bg in coverage.BACKGROUNDS]
            z=raster.raster.compare(aa,ab,ba,bb)
            row["comparisons"].append(dict(reference=a,candidate=b,coverage=z["coverage"],common_covered_rgb_changed=z["common_covered_rgb_changed"],
                         common_covered_max_rgb_error_sum=z["common_covered_max_rgb_error_sum"],common_covered_max_rgb_error_gt32=z["common_covered_max_rgb_error_gt32"]))
        result.append(row)
    return result

def verify(a,o):
    historical=history();p,files=expected(a);need(load(a.guest/"input.json")==p)
    for k,v in files.items():need((a.guest/k).read_bytes()==v)
    b=coverage.build_gate(a.build,a.thread,a.run_id,a.apk);r=load(a.guest/"receipt.json");g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
    o["phase"]="guest";o["guest_progress"]=dict(status=r.get("status"),phase=r.get("phase"),failure_line=r.get("failure_line"),frames_written=r.get("frames_written"))
    need(g["run_id"]==r["run_id"]==p["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==b["apk_sha256"] and d["exit"]==0
         and g["android_api"]==30 and g["requested_gpu"]=="lavapipe"
         and g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["layer_disabled_exact"] is g["raster_pulled"] is True)
    need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete"
         and r["case_index"]==0 and r["backend"]=="Vulkan" and r["guest_api"]==30 and r["device_family"]=="lavapipe" and r["unity_version"]=="2021.3.45f2"
         and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
    need(all(r[k] is True for k in ("normal_packed_exact","normal_astc4_exact","normal_astc4_unpacked_exact","normal_rollback_exact","only_normal_binding_changed","normal_source_sampler_exact","normal_slot_observed","normal_unique_slot_exact","normal_dimensions_exact","astc4_texture_supported","astc4_sample_supported")))
    need([x["name"] for x in r["arms"]]==list(NAMES))
    for arm in r["arms"]:
        need(prior_scene.admit_scene_state(arm) and all(arm[k] is True for k in coverage.ARM_FLAGS))
        need(arm["hierarchy_depth"]==p["depth"] and arm["shader_names_exact"]==arm["shader_supported_rows"]==arm["keyword_rows_exact"]==1)
        need(arm["texture_partition"]==arm["texture_shapes_exact"]==arm["nonnull_exact"]==3 and arm["uv_exact"]==arm["exposed_slot_rows"]==9 and arm["null_exact"]==6)
        layout.check_guest(p["vertex_layout"],arm["layout_before"]);layout.check_guest(p["vertex_layout"],arm["layout_after"])
    o["phase"]="raster";rows=measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
    # Report visual drift honestly; identical coverage is not forced in order
    # to manufacture an improvement.
    for row in rows:
        row["historical_etc_metrics_exact"]=row["arms"]["ETC"]==historical[row["view"]]["candidate"]
    o.update(status=STATUS,phase="complete",private_frames=80,actual_scene_loads=1,actual_exposed_slots_exact=45,android_layout_observations=10,
             repeat_rollback_exact=True,only_normal_binding_changed=True,source_sampler_exact=True,astc4_format_support=True,
             strict_original_geometry_admitted=True,views=rows,all_views_historical_etc_metrics_exact=all(x["historical_etc_metrics_exact"] for x in rows),
             original_lighting_verified=False,actual_engine_selected_module_pairs_verified=False,source_packed_reference_not_original_game_image=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"))
    for k in ("out","bundle-verify","native-stage","build","thread","apk","guest"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int,default=0);a=p.parse_args()
    if a.mode=="stage":stage_runtime(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,
           white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_HIGH_USE_ASTC4_ANDROID "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(len(history()),2)
    def test_player(self):
        s=player_source()
        for token in ("r.arms.Count==5","stream.Length==80L","normal_astc4_unpacked_exact=true","arm.layout_before=ObserveLayout(mesh)","arm.layout_after=ObserveLayout(mesh)"):
            self.assertIn(token,s)
    def test_transport(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage_runtime(p)
            self.assertIn("head -c 5242881",(p/prior.TRANSPORT).read_text())

if __name__=="__main__":raise SystemExit(main())
