"""Actual second-cohort source-derived ambient plus custom reflection contrast.

Preserve the previous diagnostic and original-derived ambient-only observations.
Use exact authenticated BC6H bytes in a private guest input (not a production
texture or original skybox-mode reconstruction). No manual shader globals.
"""
import argparse,base64,contextlib,copy,json,re,struct,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_source_ambient_actual as ambient
from tools.white_mesh_batch import wm01_cubemap_native_candidates as native
from tools.white_mesh_batch import wm01_engine_reflection_bindings as engine
from tools.white_mesh_batch import wm01_cube_vulkan_sample as gpu
need=ambient.need;load=ambient.load;sha=ambient.sha;once=ambient.once
prior=ambient.prior;route=ambient.route;light=ambient.light;second=ambient.second
CASES=(0,3);FRAMES=112;FRAME=prior.coverage.FRAME
PREFIXES=("","half_","reflection_","ambient_restore_","restore_")
def history():
    ambient.history();gpu.history();engine.history()
    r=load(Path("clients/WHITE_MESH/actual-47609336457.json"));q=r["observation"]
    need(r["run_id"]==47609336457 and r["job_id"]==145955170113 and r["head_sha"]=="90df15233df0eed20ca2cd92f43038a7d7ed5a72" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_AUTHORED_ENGINE_REFLECTION_BINDINGS" and q["custom_cube0_switch_exact"] is q["custom_cube1_switch_exact"] is q["all_rollback_fields_exact"] is q["clean_exit"] is True)
    need(all(q["contrast"]["zero_intensity"][x]==18 for x in ("hdr0","hdr1","decoded0","decoded1")) and all(q["contrast"]["zero_intensity"][x]==0 for x in ("raw0","raw1")))
    need(all(x==0 for x in q["contrast"]["probes_off"].values()))
    r=load(Path("clients/WHITE_MESH/actual-47601840757.json"));q=r["observation"]["cases"]
    need([x["case_index"] for x in q]==list(CASES) and all(x["status"]=="OBSERVED_SECOND_COHORT_SOURCE_AMBIENT_ONLY_CONTRAST" and x["route"]["same_modules_across_contexts"] is True for x in q))
    return {x["case_index"]:x for x in q}
def capture(a):
    history();intensity=[];old=ambient.packet
    def packet(d,run):
        need(d["m_DefaultReflectionMode"]==0)
        v=ambient.f32(d["m_ReflectionIntensity"]);need(0<v<=8);intensity.append(v)
        return old(d,run)
    ambient.packet=packet
    try:ambient.capture(a)
    finally:ambient.packet=old
    need(len(intensity)==1 and a.reflection_packet.parent.is_dir() and not a.reflection_packet.exists())
    a.reflection_packet.write_text(json.dumps(dict(run_id=a.run_id,source_reflection_intensity=intensity[0]),sort_keys=True)+"\n");a.reflection_packet.chmod(0o600)
def stage_player(s):
    s=once(s,"public bool residual_light_contrast,source_ambient_contrast;public float source_ambient_intensity;",
        "public bool residual_light_contrast,source_ambient_contrast,source_reflection_contrast;public float source_reflection_intensity,source_ambient_intensity;public string cube_base64,cube_sha256;public int[] cube_slices;public int cube_filter,cube_aniso,cube_bias_bits,cube_wrap_u,cube_wrap_v,cube_wrap_w;")
    s=once(s,"public bool residual_light_contrast,source_ambient_contrast;public int case_index,guest_api",
        "public bool residual_light_contrast,source_ambient_contrast,source_reflection_contrast;public int case_index,guest_api")
    s=once(s,"public bool source_ambient_schedule_exact,light_intensity_schedule_exact,bundle_sha_exact",
        "public bool source_ambient_schedule_exact,source_reflection_schedule_exact,cube_payload_exact,light_intensity_schedule_exact,bundle_sha_exact")
    s=once(s,"static bool ColorExact(Color a,Color b)",
        """static bool CubeSampler(Cubemap c,Input q){
   return c!=null&&(int)c.filterMode==q.cube_filter&&c.anisoLevel==q.cube_aniso&&BitConverter.ToInt32(BitConverter.GetBytes(c.mipMapBias),0)==q.cube_bias_bits&&(int)c.wrapModeU==q.cube_wrap_u&&(int)c.wrapModeV==q.cube_wrap_v&&(int)c.wrapModeW==q.cube_wrap_w;
 }
 static Cubemap CreateReflection(Input q){
   Need(SystemInfo.SupportsTextureFormat(TextureFormat.BC6H)&&SystemInfo.IsFormatSupported(UnityEngine.Experimental.Rendering.GraphicsFormat.RGB_BC6H_UFloat,UnityEngine.Experimental.Rendering.FormatUsage.Sample));
   var raw=Convert.FromBase64String(q.cube_base64);Need(raw.Length==131232&&Hash(raw)==q.cube_sha256&&q.cube_slices.Length==48);
   var c=new Cubemap(128,TextureFormat.BC6H,8);
   try{
     Need(c.isReadable&&c.mipmapCount==8&&c.graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.RGB_BC6H_UFloat);
     c.filterMode=(FilterMode)q.cube_filter;c.anisoLevel=q.cube_aniso;c.mipMapBias=BitConverter.ToSingle(BitConverter.GetBytes(q.cube_bias_bits),0);
     c.wrapModeU=(TextureWrapMode)q.cube_wrap_u;c.wrapModeV=(TextureWrapMode)q.cube_wrap_v;c.wrapModeW=(TextureWrapMode)q.cube_wrap_w;Need(CubeSampler(c,q));
     int off=0;
     for(int f=0;f<6;f++)for(int m=0;m<8;m++){
       int w=Math.Max(1,128>>m),n=q.cube_slices[f*8+m];Need(n==((w+3)/4)*((w+3)/4)*16&&off+n<=raw.Length);
       c.SetPixelData(raw.Skip(off).Take(n).ToArray(),m,(CubemapFace)f,0);off+=n;
     }
     Need(off==raw.Length);c.Apply(false,false);off=0;
     for(int f=0;f<6;f++)for(int m=0;m<8;m++){
       int n=q.cube_slices[f*8+m];var d=c.GetPixelData<byte>(m,(CubemapFace)f).ToArray();Need(d.Length==n&&d.SequenceEqual(raw.Skip(off).Take(n)));off+=n;
     }
     Need(off==raw.Length&&CubeSampler(c,q));return c;
   }catch{Destroy(c);throw;}
 }
 static bool ColorExact(Color a,Color b)""".replace("Destroy(c);throw;","UnityEngine.Object.Destroy(c);throw;"))
    s=once(s,"q.residual_light_contrast&&q.source_ambient_contrast&&","q.residual_light_contrast&&q.source_ambient_contrast&&q.source_reflection_contrast&&")
    s=once(s,"r.source_ambient_contrast=q.source_ambient_contrast;","r.source_ambient_contrast=q.source_ambient_contrast;r.source_reflection_contrast=q.source_reflection_contrast;")
    s=once(s,"var oldProbe=mr.lightProbeUsage;var oldReflect=mr.reflectionProbeUsage;int oldLights=QualitySettings.pixelLightCount;",
        """var oldProbe=mr.lightProbeUsage;var oldReflect=mr.reflectionProbeUsage;int oldLights=QualitySettings.pixelLightCount;
   var oldMode=RenderSettings.defaultReflectionMode;var oldCube=RenderSettings.customReflection;Cubemap reflectionCube=null;""")
    s=once(s,"System.Action<bool> checkAmbient=(source)=>{",
        """Need(q.source_reflection_intensity>0&&q.source_reflection_intensity<=8);
     if(arm.name=="B"){reflectionCube=CreateReflection(q);arm.cube_payload_exact=true;}
     bool reflect=false;
     System.Action<bool> checkAmbient=(source)=>{""")
    s=once(s,"Need(Same(RenderSettings.reflectionIntensity,0f)&&!RenderSettings.fog&&mr.lightProbeUsage==LightProbeUsage.Off&&mr.reflectionProbeUsage==ReflectionProbeUsage.Off);",
        """Need(Same(RenderSettings.reflectionIntensity,reflect?q.source_reflection_intensity:0f)&&RenderSettings.defaultReflectionMode==(reflect?DefaultReflectionMode.Custom:oldMode)&&RenderSettings.customReflection==(reflect?reflectionCube:oldCube));
       if(reflect)Need(CubeSampler(reflectionCube,q));
       Need(!RenderSettings.fog&&mr.lightProbeUsage==LightProbeUsage.Off&&mr.reflectionProbeUsage==ReflectionProbeUsage.Off);""")
    s=once(s,'var levels=arm.name=="B"?new[]{2f,0f,2f}:new[]{2f};','var levels=arm.name=="B"?new[]{2f,0f,0f,0f,2f}:new[]{2f};')
    s=once(s,'var prefixes=arm.name=="B"?new[]{"","half_","restore_"}:new[]{""};','var prefixes=arm.name=="B"?new[]{"","half_","reflection_","ambient_restore_","restore_"}:new[]{""};')
    s=once(s,'bool source=(arm.name=="B"&&k==1);','bool source=(arm.name=="B"&&k>=1&&k<=3);reflect=(arm.name=="B"&&k==2);')
    s=once(s,"Need(Same(sun.intensity,levels[k]));checkAmbient(source);",
        """RenderSettings.defaultReflectionMode=reflect?DefaultReflectionMode.Custom:oldMode;
         RenderSettings.customReflection=reflect?reflectionCube:oldCube;
         RenderSettings.reflectionIntensity=reflect?q.source_reflection_intensity:0f;
         Need(Same(sun.intensity,levels[k]));checkAmbient(source);
         // Unmarked warm-up only at the reflection transition and its rollback.
         if(arm.name=="B"&&(k==2||k==3)){mr.enabled=true;cam.Render();mr.enabled=false;checkAmbient(source);}""")
    s=once(s,'arm.name=="B"&&bg=="black"?marker:null,"b_"+new[]{"base","half","restore"}[k]+"_v"+v',
        'arm.name=="B"&&bg=="black"&&k>=1&&k<=3?marker:null,"b_"+new[]{"diagnostic","base","half","restore","diagnosticrestore"}[k]+"_v"+v')
    s=once(s,"arm.source_ambient_schedule_exact=true;","arm.source_ambient_schedule_exact=true;arm.source_reflection_schedule_exact=true;")
    s=once(s,"QualitySettings.pixelLightCount=oldLights;RenderSettings.sun=null;",
        """RenderSettings.reflectionIntensity=0;RenderSettings.customReflection=oldCube;RenderSettings.defaultReflectionMode=oldMode;
     if(reflectionCube!=null)Destroy(reflectionCube);
     QualitySettings.pixelLightCount=oldLights;RenderSettings.sun=null;""")
    s=once(s,"stream.Length==80L*Size*Size*4","stream.Length==112L*Size*Size*4")
    s=once(s,"x.light_intensity_schedule_exact&&x.source_ambient_schedule_exact","x.light_intensity_schedule_exact&&x.source_ambient_schedule_exact&&x.source_reflection_schedule_exact")
    return s
def stage(out):
    history();ambient.stage(out)
    p=out/prior.prior.PLAYER;p.write_text(stage_player(p.read_text()))
    p=out/prior.prior.TRANSPORT;t=p.read_text()
    t=once(t,"head -c 5242881","head -c 7340033");t=once(t,"== 5242880","== 7340032")
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
def prepare(a):
    history();ambient.prepare(a)
    p=a.guest/"input.json";q=load(p);r=load(a.reflection_packet);n=load(native.ROOT/"input.json")
    need(r["run_id"]==n["run_id"]==q["run_id"]==a.run_id and n["sampler_observed"] is True and 0<ambient.f32(r["source_reflection_intensity"])<=8)
    item=n["items"][0];need(item["format"]==24 and item["bytes"]==131232 and len(item["slices"])==48)
    raw=(native.ROOT/item["file"]).read_bytes();need(sha(raw)==item["sha256"] and len(raw)==131232)
    sampler=n["sampler"];need(set(sampler)=={"filter_mode","aniso","mip_bias_bits","wrap_u","wrap_v","wrap_w"})
    q.update(source_reflection_contrast=True,source_reflection_intensity=r["source_reflection_intensity"],cube_base64=base64.b64encode(raw).decode("ascii"),cube_sha256=item["sha256"],cube_slices=item["slices"],
        cube_filter=sampler["filter_mode"],cube_aniso=sampler["aniso"],cube_bias_bits=sampler["mip_bias_bits"],cube_wrap_u=sampler["wrap_u"],cube_wrap_v=sampler["wrap_v"],cube_wrap_w=sampler["wrap_w"])
    p.write_text(json.dumps(q,sort_keys=True)+"\n");need(p.stat().st_size<=1024*1024)
def project(arms,raw,selection,frame=FRAME):
    need(len(raw)==FRAMES*frame and [x["name"] for x in arms]==list(prior.contrast.ARMS))
    q=copy.deepcopy(arms);pos=0;chunks=[]
    for arm in q:
        need([x["view"] for x in arm["views"]]==[0,1])
        for v in arm["views"]:
            prefixes=PREFIXES if arm["name"]=="B" else ("",)
            frames=v["frames"];need([x["label"] for x in frames]==[prefix+label for prefix in prefixes for label in prior.contrast.LABELS])
            select=selection if arm["name"]=="B" else (0,)
            chosen=[]
            for j,i in enumerate(select):
                for k,label in enumerate(prior.contrast.LABELS):
                    f=frames[i*8+k];f["label"]=(("","half_","restore_")[j] if arm["name"]=="B" else "")+label;chosen.append(f)
                    off=pos+(i*8+k)*frame;chunks.append(raw[off:off+frame])
            v["frames"]=chosen;pos+=len(prefixes)*8*frame
    need(pos==len(raw));return q,b"".join(chunks)
def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",case_index=a.case_index,cohort_index=2,game_runtime=False,physical_phone=False,original_lighting_verified=False,original_default_skybox_mode_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:
        old=history();need(a.case_index in CASES)
        build=second.build_gate(a.build,a.thread,a.run_id,a.apk);second.case_gate(load(a.bundle_verify),a.case_index)
        o["phase"]="paired_guest";p=load(a.baseline/"input.json");v=load(a.packet);s=load(a.reflection_packet);n=load(native.ROOT/"input.json")
        need(p["run_id"]==s["run_id"]==n["run_id"]==a.run_id and all(p[k]==x for k,x in v.items()) and p["source_reflection_contrast"] is True and p["source_reflection_intensity"]==s["source_reflection_intensity"])
        rawcube=base64.b64decode(p["cube_base64"],validate=True);need(len(rawcube)==131232 and sha(rawcube)==p["cube_sha256"]==n["items"][0]["sha256"] and rawcube==(native.ROOT/n["items"][0]["file"]).read_bytes())
        for f in prior.FILES:need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        r=prior.admit_guest(a.baseline,"baseline",a,build,p);r2=prior.admit_guest(a.observed,"observed",a,build,p)
        need(all(x["source_ambient_contrast"] is x["source_reflection_contrast"] is True and all(y["source_ambient_schedule_exact"] is y["source_reflection_schedule_exact"] is True and y["cube_payload_exact"] is (y["name"]=="B") for y in x["arms"]) for x in (r,r2)))
        for f in ("receipt.json","traced-raster.rgba"):need((a.baseline/f).read_bytes()==(a.observed/f).read_bytes())
        o.update(layer_off_on_frames_exact=FRAMES,both_clean_exit=True,four_inputs_exact=True,receipt_pair_exact=True,source_ambient_settings_readback_exact=True,source_reflection_settings_readback_exact=True,guest_bc6h_payload_exact=True,source_sampler_exact=True,custom_reflection_candidate=True,manual_global_binding=False,local_probes_isolated_off=True)
        o["phase"]="raster";raw=(a.baseline/"traced-raster.rgba").read_bytes()
        old_arms,old_raw=project(r["arms"],raw,(0,1,4));historical=ambient.measure(old_arms,old_raw)
        need(historical==old[a.case_index]["raster"]);o["historical_ambient_counters_exact"]=True
        reflect_arms,reflect_raw=project(r["arms"],raw,(1,2,3));q=prior.contrast.measure(reflect_arms,reflect_raw)
        for v in q["views"]:
            for k in list(v):
                if k.startswith("half_"):v["reflection_"+k[5:]]=v.pop(k)
        o["raster"]=q
        o["phase"]="trace";need(light.archive(a.baseline/"trace.tar")=={})
        targets=light.targets(light.archive(a.observed/"trace.tar"),p["index_count"],route.layer.validate)
        o["phase"]="catalog";root=route.bundles.ROOT;inp=load(root/"input.json");built=load(root/"scene-bundle-build.json")
        need(inp["run_id"]==built["run_id"]==a.run_id and built["input_sha256"]==sha((root/"input.json").read_bytes()))
        _,tree=route.bundles.read_arm(root/"scene-bundles"/("case"+str(a.case_index))/"B"/"wm01-traced-scene",inp["cases"][a.case_index],built["arms"][3*a.case_index+1],1,{})
        shader=load(route.ir.P/"input.json");need(tree is not None and shader["run_id"]==a.run_id)
        pairs=route.catalog.catalog(tree,shader,a.decoder);c=light.classify(targets,pairs)
        need(c["catalog_exact_markers"]==6 and all(v["light_rollback_pair_exact"] for v in c["views"]))
        o["route"]=c
        o.update(status="OBSERVED_SECOND_COHORT_SOURCE_REFLECTION_CONTRAST",phase="complete",reflection_contrast_same_modules=c["same_modules_across_intensities"])
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SOURCE_REFLECTION_ACTUAL "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("capture","stage","prepare","verify"))
    for k in ("manifest","packet","reflection-packet","out","guest","baseline","observed","build","thread","apk","bundle-verify","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="capture":capture(a);return 0
    if a.mode=="stage":stage(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        s=ambient.stage_player(light.marked_player(prior.contrast.SOURCE.read_text()))
        t=stage_player(s)
        self.assertIn("stream.Length==112L*Size*Size*4",t);self.assertIn("CreateReflection(q)",t)
        self.assertIn("k>=1&&k<=3?marker:null",t)
    def test_projection(self):
        arms=[dict(name=n,views=[dict(view=v,frames=[dict(label=p+l) for p in (PREFIXES if n=="B" else ("",)) for l in prior.contrast.LABELS]) for v in range(2)]) for n in prior.contrast.ARMS]
        q,b=project(arms,bytes(range(112)),(0,1,4),1)
        self.assertEqual(b,bytes([*range(32),*range(48,72),*range(88,112)]))
        q,b=project(arms,bytes(range(112)),(1,2,3),1)
        self.assertEqual(b,bytes([*range(16),*range(24,48),*range(64,88),*range(96,112)]))
        self.assertEqual(len(arms[1]["views"][0]["frames"]),40)
if __name__=="__main__":raise SystemExit(main())
