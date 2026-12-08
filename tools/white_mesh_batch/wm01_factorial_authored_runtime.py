"""Run the seven-arm guest against authored-only synthetic streamed scenes.

Uses the exact generated player and transport, not the original game shader.
The synthetic colors intentionally separate shader and normal-map effects.
"""
import argparse,json,shutil,subprocess
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_shader_factorial_runtime as actual
from tools.white_mesh_batch import wm01_astc_shader_factorial_raster_contract as raster
from tools.white_mesh_batch import wm01_astc_normal_mip as astc
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
need=actual.need;load=actual.load;sha=actual.sha
BASE="Hidden/WM01/AuthoredFactorialWhite";CAND="Hidden/WM01/IntegratedOriginalRoutes"
SLOTS=["_BumpMap"]+["_S"+str(i) for i in range(8)]

def stage(a):
    actual.history();raster.stage(a.stage)
    builder=a.stage/prior.BUILDER;s=builder.read_text()
    old='r.apk_sha256=HashFile(apk);r.phase="complete";'
    need(s.count(old)==1)
    builder.write_text(s.replace(old,'r.apk_sha256=HashFile(apk);r.phase="authored_factorial";Wm01FactorialAuthoredFixture.Build(output,run);r.phase="complete";'))
    shutil.copyfile(Path("tools/white_mesh_batch/Wm01FactorialAuthoredFixture.cs"),a.stage/"Wm01FactorialAuthoredFixture.cs")

def make_astc(a):
    from PIL import Image
    root=a.private;need(root.is_dir())
    exe=shutil.which("astcenc");need(exe is not None)
    src=root/"authored-rgba.png";out=root/"authored.astc"
    need(not src.exists() and not out.exists())
    Image.new("RGBA",(4,4),(192,64,32,255)).save(src)
    subprocess.run([exe,"-cl",str(src),str(out),"4x4","-thorough","-j","1"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    raw=astc.parse_astc(out.read_bytes(),4,4,4);need(len(raw)==16)
    (root/"authored-astc.bin").write_bytes(raw)
    src.unlink();out.unlink()

def packet(a):
    import UnityPy
    need((a.fixture/"complete").read_text()==a.run_id)
    actual.runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    normal=(a.private/"authored-astc.bin").read_bytes()
    need(len(normal)==16)
    arms=[]
    for i,(name,n,c) in enumerate(actual.scene.ARMS):
        path=a.fixture/raster.FILES[i];raw=path.read_bytes()
        need(0<len(raw)<=16*1024**2)
        objects=list(UnityPy.load(raw).objects);r=binary.Resolver(objects)
        rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(rr)==len(ff)==1)
        links=rr[0].read_typetree()["m_Materials"];need(len(links)==1)
        mat=r.ptr(rr[0],links[0],"Material");t=mat.read_typetree()
        shader=r.ptr(mat,t["m_Shader"],"Shader",engine=True);need(not isinstance(shader,tuple) and binary.shader_name(shader)==(CAND if c else BASE))
        need(not binary.graph.keywords(t))
        slots=binary.bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);need(set(slots)==set(SLOTS))
        texrows=[];expected=[]
        for k in SLOTS:
            pp,uv=slots[k];need(binary.uv_bits(uv)==binary.uv_bits([1,1,0,0]))
            tex=r.ptr(mat,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
            if k!="_BumpMap":need(tex is None);expected.append(dict(name=k,texture=-1,scale=[1,1],offset=[0,0]));continue
            sig=binary.texture_sig(tex)
            payload=normal if n else bytes((64,32,128,255))*16
            need(sig==(4,4,1,48 if n else 4,len(payload),sha(payload)))
            row=dict(width=4,height=4,mips=1,format=48 if n else 4,native=n)
            if n:
                sampler=actual.scene.join.tx.native.base.source_sampler(tex.read_typetree(check_read=False))
                need(sampler==dict(filter_mode=1,aniso=1,mip_bias_bits=0,wrap_u=1,wrap_v=1,wrap_w=1))
                row.update(bytes=16,sha256=sha(payload),sampler=sampler)
            texrows.append(row);expected.append(dict(name=k,texture=0,scale=[1,1],offset=[0,0]))
        need(len(texrows)==1)
        arms.append(dict(name=name,file=raster.FILES[i],sha256=sha(raw),shaders=[CAND if c else BASE],materials=[dict(ordinal=0,keywords=[],slots=expected)],textures=texrows,normal_native=n,shader_candidate=c))
    return dict(run_id=a.run_id,case_index=0,scene="Assets/AuthoredFactorial/fixture.unity",layer=0,world=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],depth=7,vertex_count=4,index_count=6,arms=arms)

def prepare(a):
    p=packet(a);need(not a.guest.exists());a.guest.mkdir(mode=0o700)
    for arm in p["arms"]:
        f=arm["file"];shutil.copyfile(a.fixture/f,a.guest/f);need(sha((a.guest/f).read_bytes())==arm["sha256"])
    (a.guest/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    print("WM01_AUTHORED_FACTORIAL_PREPARE=PASS bundles=7 no_original_assets=true")

def verify(a,o):
    p=packet(a);need(load(a.guest/"input.json")==p)
    for x in p["arms"]:need(sha((a.guest/x["file"]).read_bytes())==x["sha256"])
    o["phase"]="guest_receipt";r=load(a.guest/"receipt.json");o["guest_progress"]=actual.safe_progress(r)
    g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
    b=actual.runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    need(g["run_id"]==p["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==b["apk_sha256"] and d["exit"]==0 and g["android_api"]==30 and g["requested_gpu"]=="lavapipe" and g["process_exit_observed"] is g["clean_exit"] is g["eight_input_byte_comparisons"] is g["layer_disabled_exact"] is g["raster_pulled"] is True)
    need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["case_index"]==0 and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is r["astc4_texture_supported"] is r["astc4_sample_supported"] is True)
    need(r["width"]==r["height"]==128 and len(r["arms"])==7)
    for x,z in zip(r["arms"],p["arms"],strict=True):actual.guest_arm(x,z,7)
    o["phase"]="authored_raster";rows=raster.measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes());o["views"]=rows
    for row in rows:
        metrics=row["metrics"];comparisons=row["comparisons"];need(len(comparisons)==4)
        need(all(m["contribution"]>0 and m["magenta_like"]==0 for m in metrics.values()))
        need(all(c["coverage"]["dual_background_union_mask_equal"] and c["coverage"]["union_intersection"]>0 for c in comparisons))
        need(comparisons[0]["common_covered_rgb_changed"]==0 and comparisons[1]["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"]>0 and comparisons[2]["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"]>0 and comparisons[3]["common_covered_rgb_changed"]>0)
        need(row["interaction"]["nonzero_interaction_positions"]>0)
    o.update(status="OBSERVED_AUTHORED_SEVEN_ARM_ANDROID_VULKAN_RASTER",phase="complete",actual_scene_loads=7,actual_exposed_slots_exact=63,native_bound_arms=2,private_frames=112,repeat_rollback_exact=True,eight_input_byte_comparisons=True,synthetic_interaction_verified=True,backend="Vulkan",device_family="lavapipe",guest_api=30)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","make-astc","prepare","verify"))
    for k in ("stage","private","fixture","build","thread","apk","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase=a.mode,original_game_assets=False,original_shader_restored=False,game_runtime=False,physical_phone=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a);return 0
        if a.mode=="make-astc":make_astc(a);return 0
        if a.mode=="prepare":prepare(a);return 0
        verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    if a.out:a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_AUTHORED_FACTORIAL_RUNTIME "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
