"""Diagnose residual white on the actual exported renderer via all material subsets.
No geometry, asset, or production changes. Nonselected slots receive an authored
color/depth-write-disabled shader. A missing slot changes occlusion; these are
controlled counterfactuals, not additive pixel decomposition.
"""
import argparse,hashlib,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_traced_scene_runtime as prior
need=prior.need;load=prior.load;sha=prior.sha
NAMES=prior.NAMES;SIZE=prior.SIZE;FRAME=prior.FRAME
ORDER=(7,0,1,2,3,4,5,6,7)
LABELS=tuple(l for i,m in enumerate(ORDER) for l in (f"m{m}"+("_rollback" if i==8 else ""),f"m{m}"+("_rollback" if i==8 else "")+"_repeat"))
COUNT=3*2*len(LABELS);TOTAL=COUNT*FRAME
FLAGS=prior.ARM_FLAGS+("mask_shader_supported","all_mask_bindings_exact","mask_restored")
SHADER='''Shader "Hidden/WM01/SlotMaskNoColorDepth" {
 SubShader {
  Tags { "RenderType"="Opaque" "Queue"="Geometry" }
  Pass {
   Tags { "LightMode"="ForwardBase" }
   ColorMask 0
   ZWrite Off
   ZTest Always
   Cull Off
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma only_renderers vulkan
   #include "UnityCG.cginc"
   float4 vert(float4 v:POSITION):SV_POSITION { return UnityObjectToClipPos(v); }
   fixed4 frag():SV_Target { return fixed4(0,0,0,0); }
   ENDCG
  }
 }
 Fallback Off
}
'''
def history():
    prior.history()
    a=load(Path("clients/WHITE_MESH/actual-47530060196.json"));q=a["observation"]
    need(a["run_id"]==47530060196 and a["job_id"]==145705006217 and a["head_sha"]=="1cdd3e5c7992c301c52b067b48690c502005c123" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_TRACED_SCENE_ANDROID_RASTER_ABA" and q["android_runtime_draw_verified"] is True and q["actual_exposed_material_bindings_exact"] is True and q["private_raster_frames_exact"]==24 and q["repeat_rollback_exact"] is True and q["clean_exit"] is True)
    need([(x["baseline"]["exact_white"],x["candidate"]["exact_white"],x["baseline"]["chromatic"],x["candidate"]["chromatic"]) for x in q["views"]]==[(227,216,19,34),(222,219,18,21)])
    need(q["white_mesh_repair_verified"] is False)
def stage_runtime(out):
    history()
    for path,expected in ((Path(prior.__file__),"717852bb3ee1dea783945d35648b33eb4f9ecf14"),(prior.ROOT/"Wm01TracedSceneRuntime.cs","a8cce7c782d7500ca4343d106cf347669d81ad92")):
        b=path.read_bytes();need(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==expected)
    prior.stage_runtime(out)
    p=out/prior.prior.PLAYER;s=p.read_text()
    def rep(old,new):
        nonlocal s
        s=prior.prior.replace(s,old,new)
    rep("bindings_stable,scene_unloaded;","bindings_stable,scene_unloaded,mask_shader_supported,all_mask_bindings_exact,mask_restored;")
    rep("RenderTexture rt=null;Texture2D cpu=null;","RenderTexture rt=null;Texture2D cpu=null;Material maskMaterial=null;")
    rep('     for(int v=0;v<2;v++){','''     var maskShader=Resources.Load<Shader>("Wm01SlotMask");
     arm.mask_shader_supported=maskShader!=null&&maskShader.isSupported&&maskShader.name=="Hidden/WM01/SlotMaskNoColorDepth"&&maskShader.passCount==1;
     Need(arm.mask_shader_supported);maskMaterial=new Material(maskShader);
     arm.all_mask_bindings_exact=true;
     for(int v=0;v<2;v++){''')
    rep('''       mr.enabled=false;view.frames.Add(Capture(cam,rt,cpu,file,"empty0"));
       mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,"draw"));view.frames.Add(Capture(cam,rt,cpu,file,"repeat"));
       Need(cam.actualRenderingPath==RenderingPath.Forward&&mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh);
       mr.enabled=false;view.frames.Add(Capture(cam,rt,cpu,file,"empty1"));''','''       mr.enabled=true;int[] order={7,0,1,2,3,4,5,6,7};
       for(int j=0;j<order.Length;j++){
         int m=order[j];var selected=Enumerable.Range(0,3).Select(i=>(m&(1<<i))!=0?mats[i]:maskMaterial).ToArray();
         mr.sharedMaterials=selected;
         Need(mr.sharedMaterials.SequenceEqual(selected)&&mf.sharedMesh==mesh);
         string label="m"+m+(j==8?"_rollback":"");
         view.frames.Add(Capture(cam,rt,cpu,file,label));
         view.frames.Add(Capture(cam,rt,cpu,file,label+"_repeat"));
         arm.all_mask_bindings_exact&=cam.actualRenderingPath==RenderingPath.Forward&&mr.sharedMaterials.SequenceEqual(selected)&&mf.sharedMesh==mesh;
         Need(arm.all_mask_bindings_exact);
       }
       mr.sharedMaterials=mats;
       Need(mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh);''')
    rep("     arm.bindings_stable=mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh;","     arm.mask_restored=mr.sharedMaterials.SequenceEqual(mats);arm.bindings_stable=arm.mask_restored&&mf.sharedMesh==mesh;")
    rep("     mr.enabled=oldEnabled;mr.shadowCastingMode=oldCast;","     mr.sharedMaterials=mats;if(maskMaterial!=null)Destroy(maskMaterial);\n     mr.enabled=oldEnabled;mr.shadowCastingMode=oldCast;")
    rep("stream.Length==24L*Size*Size*4","stream.Length==108L*Size*Size*4")
    p.write_text(s)
    (out/"Wm01SlotMask.shader").write_text(SHADER)
    p=out/prior.prior.TRANSPORT;t=p.read_text()
    t=prior.prior.replace(t,"head -c 1572865","head -c 7077889")
    t=prior.prior.replace(t,'== 1572864','== 7077888')
    p.write_text(t)
    print("WM01_TRACED_SLOT_MASK_STAGE=PASS masks=8 frames=108")
def safe_arm(x):
    r=prior.safe_arm(x);r.update({k:x.get(k) is True for k in FLAGS if k not in prior.ARM_FLAGS});return r
def diff(a,b):return sum(a[i:i+4]!=b[i:i+4] for i in range(0,FRAME,4))
def exactwhite(b):return b[:3]==b"\xff\xff\xff"
def nearwhite(b):return min(b[:3])>=240 and max(b[:3])-min(b[:3])<12
def masks_measure(arms,raw):
    need([x["name"] for x in arms]==list(NAMES) and len(raw)==TOTAL)
    clear=bytes((0,0,0,255))*(SIZE*SIZE);offset=0;frames={}
    for a in arms:
        need([v["view"] for v in a["views"]]==[0,1])
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==list(LABELS))
            seq=[]
            for f in v["frames"]:
                b=raw[offset:offset+FRAME];offset+=FRAME
                need(f["bytes"]==len(b)==FRAME and f["sha256"]==sha(b));seq.append(b)
            need(all(seq[j]==seq[j+1] for j in range(0,len(seq),2)) and seq[0]==seq[-2] and seq[2]==clear)
            frames[(a["name"],v["view"])]=dict(zip(ORDER[:-1],seq[0:-2:2],strict=True))
    need(offset==TOTAL)
    out=[]
    for v in range(2):
        a,b,c=[frames[(n,v)] for n in NAMES];need(a==c)
        views=[]
        for name,z in (("A",a),("B",b)):
            masks=[dict(mask=m,**prior.raster.measure(clear,z[m])) for m in range(8)]
            full=z[7];white=[i for i in range(0,FRAME,4) if exactwhite(full[i:i+4])]
            near=[i for i in range(0,FRAME,4) if nearwhite(full[i:i+4])]
            slots=[]
            for i in range(3):
                iso=z[1<<i];without=z[7^(1<<i)]
                slots.append(dict(slot=i,full_exact_white=len(white),full_near_white=len(near),
                    full_white_same_isolated=sum(iso[j:j+4]==full[j:j+4] for j in white),
                    full_white_removed_without_slot=sum(not exactwhite(without[j:j+4]) for j in white),
                    full_white_same_without_slot=sum(without[j:j+4]==full[j:j+4] for j in white),
                    full_near_white_removed_without_slot=sum(not nearwhite(without[j:j+4]) for j in near),
                    full_pixels_changed_without_slot=diff(full,without)))
            views.append(dict(arm=name,masks=masks,slot_counterfactuals=slots))
        out.append(dict(view=v,arms=views,all_mask_repeats_and_rollback_exact=True,
            mask_candidate_changes=[dict(mask=m,changed_pixels=diff(a[m],b[m]),near_white_delta=prior.raster.measure(clear,b[m])["near_white"]-prior.raster.measure(clear,a[m])["near_white"],chromatic_delta=prior.raster.measure(clear,b[m])["chromatic"]-prior.raster.measure(clear,a[m])["chromatic"]) for m in range(8)]))
    return out
def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,full_original_scene_import_verified=False,original_payload_exported=False,original_lighting_verified=False,XAPK=False,android_runtime_draw_verified=False)
    try:
        history();build=prior.build_gate(a.build,a.thread,a.run_id,a.apk)
        v=load(a.bundle_verify);need(v["status"]=="OBSERVED_TRACED_ANDROID_SCENE_BUNDLES_ABA" and v["candidate_scene_pair_hashes_exact"]==524)
        q=load(a.guest/"input.json");r=load(a.guest/"receipt.json");o["phase"]="actual_guest_receipt"
        o.update(actual_receipt_status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",actual_backend=r.get("backend") if r.get("backend") in ("Vulkan","OpenGLES3","Null") else "unknown",guest_api=r.get("guest_api") if r.get("guest_api") in (30,35) else None,guest_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException") else None,arms=[safe_arm(x) for x in r.get("arms",[])[:3]])
        g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
        o.update(clean_exit=g["clean_exit"] is True,four_input_byte_comparisons=g["four_input_byte_comparisons"] is True,layer_disabled_exact=g["layer_disabled_exact"] is True)
        need(g["run_id"]==q["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["requested_gpu"]=="lavapipe" and g["android_api"]==30 and g["process_exit_observed"] is True and g["clean_exit"] is True and g["four_input_byte_comparisons"] is True and g["layer_disabled_exact"] is True)
        need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
        need(r["width"]==r["height"]==SIZE and [x["name"] for x in r["arms"]]==list(NAMES))
        for x in r["arms"]:
            need(all(x[k] is True for k in FLAGS) and x["shader_names_exact"]==x["shader_supported_rows"]==x["keyword_rows_exact"]==3 and x["hierarchy_depth"]==5 and x["exposed_slot_rows"]==x["uv_exact"]==27 and x["nonnull_exact"]==x["texture_partition"]==x["texture_shapes_exact"]==10 and x["null_exact"]==17)
        need(g["raster_pulled"] is True)
        o["phase"]="private_mask_raster"
        rows=masks_measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
        o.update(status="OBSERVED_TRACED_SCENE_ANDROID_SLOT_COUNTERFACTUALS",phase="complete",views=rows,private_raster_frames_exact=COUNT,all_masks_repeat_and_rollback_exact=True,zero_mask_clear_exact=True,all_material_bindings_exact=True,geometry_unchanged=True,android_runtime_draw_verified=True,actual_engine_selected_module_pairs_verified=False,exclusive_pixel_attribution_verified=False,diagnostic_mask_only=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_TRACED_SLOT_MASK_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_TRACED_SCENE_ANDROID_SLOT_COUNTERFACTUALS" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out";stage_runtime(p)
            self.assertEqual(subprocess.run(["bash","-n",str(p/prior.prior.TRANSPORT)]).returncode,0)
            self.assertIn("108L*Size*Size*4",(p/prior.prior.PLAYER).read_text())
    def fixture(self):
        c=bytes((0,0,0,255))*(SIZE*SIZE);w=bytes((255,255,255,255))+c[4:];x=bytes((35,70,110,255))+c[4:]
        arms=[];raw=[]
        for n in NAMES:
            views=[]
            for v in range(2):
                fs=[]
                for m,l in zip((m for m in ORDER for _ in range(2)),LABELS,strict=True):
                    b=w if m&1 else x if m&2 else c;raw.append(b);fs.append(dict(label=l,bytes=len(b),sha256=sha(b)))
                views.append(dict(view=v,frames=fs))
            arms.append(dict(name=n,views=views))
        return arms,b"".join(raw)
    def test_counterfactual(self):
        a,b=self.fixture();q=masks_measure(a,b);s=q[0]["arms"][1]["slot_counterfactuals"]
        self.assertEqual(s[0]["full_white_removed_without_slot"],1);self.assertEqual(s[0]["full_white_same_isolated"],1)
        self.assertEqual(s[1]["full_white_removed_without_slot"],0)
    def test_tamper(self):
        a,b=self.fixture()
        with self.assertRaises(ValueError):masks_measure(a,b[:-1]+b"\0")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-runtime","prepare","verify"))
    for n in ("out","guest","bundle-verify","build","thread","apk"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage-runtime":stage_runtime(a.out);return 0
    if a.mode=="prepare":prior.prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
