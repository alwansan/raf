"""Source-free guest and raster oracle for WM01's seven independent bundle arms.

Render the actual scene bundle in each arm, never replace its loaded material
or normal texture. Dual-background contribution is not depth coverage.
No asset acquisition or player execution in authored controls.
"""
import hashlib,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import wm01_astc_shader_factorial_contract as factor

need=coverage.need;sha=coverage.sha
NAMES=tuple(x[0] for x in factor.ARMS)
FILES=tuple("arm"+str(i) for i in range(7))
SIZE=coverage.SIZE;FRAME=coverage.FRAME;LABELS=coverage.LABELS
TOTAL=7*2*len(LABELS)*FRAME
BACKGROUNDS=coverage.BACKGROUNDS
PAIRS=(("A","N"),("A","S"),("N","SN"),("S","SN"))
ROOT=Path("tools/white_mesh_batch")
PLAYER=ROOT/"Wm01SampleCoverageRuntime.cs"
PIN="08e7003041395371782f8f1c0ffc9b4e30378781"

def player_source():
    raw=PLAYER.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PIN)
    s=raw.decode()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r("using UnityEngine.Rendering;","using UnityEngine.Rendering;\nusing UnityEngine.Experimental.Rendering;\nusing System.Runtime.CompilerServices;")
    r("[Serializable] class Tex {public int width,height,mips,format;}","[Serializable] class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}\n [Serializable] class Tex {public int width,height,mips,format,bytes;public bool native;public string sha256;public Sampler sampler;}")
    r("[Serializable] class ArmInput {public string name,file,sha256;public string[] shaders;}","[Serializable] class ArmInput {public string name,file,sha256;public string[] shaders;public Mat[] materials;public Tex[] textures;public bool normal_native,shader_candidate;}")
    r("public ArmInput[] arms;public Mat[] materials;public Tex[] textures;","public ArmInput[] arms;")
    r("public string name;public bool bundle_sha_exact,","public string name;public bool scene_valid_before,scene_loaded_before,scene_already_active,scene_activation_attempted,scene_activation_returned_true,scene_active_exact,native_bump_exact,bump_exposed,bump_native_expected,bump_texture_shape_exact,bump_sampler_exact,bundle_sha_exact,")
    r("public int case_index,guest_api,width=128,height=128;public bool android_player,linear,graphics_multi_threaded,all_bundles_unloaded;","public int case_index,guest_api,width=128,height=128,failure_line;public string failed_phase;public bool android_player,linear,graphics_multi_threaded,all_bundles_unloaded,astc4_texture_supported,astc4_sample_supported;")
    r(' static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 traced scene runtime gate");}', ''' static int gateLine;
 static void Need(bool ok,[CallerLineNumber] int line=0){if(!ok){if(gateLine==0)gateLine=line;throw new InvalidOperationException("WM01 factorial scene runtime gate");}}
 static void Fail(Receipt r,Exception e){if(r.failure_category==null){r.failure_category=e.GetType().Name;r.failed_phase=r.phase;r.failure_line=gateLine;}}
 static int Bits(float f){return BitConverter.ToInt32(BitConverter.GetBytes(f),0);}
 static bool Match(Texture2D t,Sampler s){return s!=null&&(int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w;}
 static readonly string[] Names={"A","N","A_normal_rollback","S","SN","S_normal_rollback","A_final_rollback"};
 static readonly bool[] NativeOn={false,true,false,false,true,false,false};
 static readonly bool[] ShaderOn={false,false,false,true,true,true,false};''')
    r("var row=q.materials[i];","var row=input.materials[i];")
    # The pinned source uses q.textures twice; each occurrence has a unique context.
    r("s.texture<q.textures.Length","s.texture<input.textures.Length")
    r("var x=q.textures[kv.Key];","var x=input.textures[kv.Key];")
    r("   Need(arm.shader_names_exact==1);",'''   var bump=input.materials[0].slots.Single(s=>s.name=="_BumpMap");
   var m0=mats[0];arm.bump_native_expected=input.normal_native;
   Need(bump.texture>=0&&bump.texture<input.textures.Length);
   var spec=input.textures[bump.texture];Need(spec.native==input.normal_native);
   arm.bump_exposed=m0.HasProperty("_BumpMap");Need(arm.bump_exposed);
   var normal=m0.GetTexture("_BumpMap") as Texture2D;Need(normal!=null&&textures.ContainsKey(bump.texture)&&textures[bump.texture]==normal);
   arm.bump_texture_shape_exact=normal.width==spec.width&&normal.height==spec.height&&normal.mipmapCount==spec.mips&&(int)normal.format==spec.format;Need(arm.bump_texture_shape_exact);
   if(input.normal_native){
     arm.bump_sampler_exact=Match(normal,spec.sampler);Need(arm.bump_sampler_exact);
     Need(normal.isReadable&&normal.format==TextureFormat.ASTC_4x4&&normal.graphicsFormat==GraphicsFormat.RGBA_ASTC4X4_UNorm&&!GraphicsFormatUtility.IsSRGBFormat(normal.graphicsFormat));
     var raw=normal.GetRawTextureData<byte>();arm.native_bump_exact=raw.Length==spec.bytes&&Hash(raw.ToArray())==spec.sha256;Need(arm.native_bump_exact);
   }else{Need(!spec.native);}
   Need(arm.shader_names_exact==1&&arm.shader_supported_rows==1);
   Need(arm.keyword_rows_exact==1&&arm.exposed_slot_rows==9&&arm.uv_exact==9&&arm.nonnull_exact==input.materials[0].slots.Count(s=>s.texture>=0)&&arm.null_exact==input.materials[0].slots.Count(s=>s.texture<0)&&arm.texture_partition==input.textures.Length&&arm.texture_shapes_exact==input.textures.Length);''')
    r("   Need(scene.IsValid()&&scene.isLoaded&&SceneManager.SetActiveScene(scene));arm.scene_loaded=true;",'''   arm.scene_valid_before=scene.IsValid();arm.scene_loaded_before=arm.scene_valid_before&&scene.isLoaded;Need(arm.scene_loaded_before);
   arm.scene_already_active=SceneManager.GetActiveScene().handle==scene.handle;
   if(!arm.scene_already_active){arm.scene_activation_attempted=true;arm.scene_activation_returned_true=SceneManager.SetActiveScene(scene);Need(arm.scene_activation_returned_true);}
   arm.scene_active_exact=SceneManager.GetActiveScene().handle==scene.handle&&scene.IsValid()&&scene.isLoaded;Need(arm.scene_active_exact);arm.scene_loaded=true;''')
    r("   MatObserve(q,input,arm,mats);","   MatObserve(q,input,arm,mats);\n   var slotNames=input.materials[0].slots.Select(s=>s.name).ToArray();var textureRefs=slotNames.Select(n=>mats[0].GetTexture(n)).ToArray();var originalShader=mats[0].shader;")
    r("     arm.bindings_stable=mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh;","     arm.bindings_stable=mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh&&mats[0].shader==originalShader&&slotNames.Select(n=>mats[0].GetTexture(n)).SequenceEqual(textureRefs);")
    r("float deadline=Time.realtimeSinceStartup+300;","float deadline=Time.realtimeSinceStartup+1200;")
    r('     r.phase="input";Need(new FileInfo(inputPath).Length>0','     r.astc4_texture_supported=SystemInfo.SupportsTextureFormat(TextureFormat.ASTC_4x4);r.astc4_sample_supported=SystemInfo.IsFormatSupported(GraphicsFormat.RGBA_ASTC4X4_UNorm,FormatUsage.Sample);Need(r.astc4_texture_supported&&r.astc4_sample_supported);\n     r.phase="input";Need(new FileInfo(inputPath).Length>0')
    r("q.arms.Length==3&&q.materials.Length==1&&q.textures.Length>=1&&q.textures.Length<=8","q.arms.Length==7&&q.arms.All(x=>x.materials.Length==1&&x.textures.Length>=1&&x.textures.Length<=8)")
    r("for(int i=0;i<3;i++){\n       var x=q.arms[i];var a=new Arm{name=new[]{\"A\",\"B\",\"A_rollback\"}[i]};","for(int i=0;i<7;i++){\n       gateLine=0;var x=q.arms[i];var a=new Arm{name=Names[i]};")
    r('x.file==new[]{"bundle","integrated-bundle","mesh-bundle"}[i]&&x.shaders.Length==1','x.file=="arm"+i&&x.shaders.Length==1&&x.normal_native==NativeOn[i]&&x.shader_candidate==ShaderOn[i]&&(x.shaders[0]=="Hidden/WM01/IntegratedOriginalRoutes")==ShaderOn[i]')
    r("r.arms.Count==3&&r.arms.All(x=>x.scene_unloaded)&&stream.Length==48L*Size*Size*4","r.arms.Count==7&&r.arms.All(x=>x.scene_unloaded)&&stream.Length==112L*Size*Size*4")
    # Preserve the actual failure phase, not the later cleanup phase.
    # Six original assignments plus the inserted failure helper.
    need(s.count('r.failure_category=e.GetType().Name;')==7)
    s=s.replace('r.failure_category=e.GetType().Name;','Fail(r,e);')
    r('if(r.failure_category==null){Fail(r,e);r.failed_phase=r.phase;r.failure_line=gateLine;}','if(r.failure_category==null){r.failure_category=e.GetType().Name;r.failed_phase=r.phase;r.failure_line=gateLine;}')
    return s

def transport_source(t):
    def r(a,b):
        nonlocal t
        t=prior.replace(t,a,b)
    r('test -f "$priv/bundle" && test -f "$priv/integrated-bundle" && test -f "$priv/input.json" && test ! -e "$priv/receipt.json"\ntest -f "$priv/mesh-bundle"','test -f "$priv/input.json" && test ! -e "$priv/receipt.json"\nfor i in 0 1 2 3 4 5 6;do test -f "$priv/arm$i";done')
    r('assert [a["name"] for a in r["arms"]]==["A","B","A_rollback"] and [a["file"] for a in r["arms"]]==["bundle","integrated-bundle","mesh-bundle"]','assert [a["name"] for a in r["arms"]]=='+repr(list(NAMES))+' and [a["file"] for a in r["arms"]]=='+repr(list(FILES)))
    r('case "$name:$tag" in bundle:bundle|integrated-bundle:integrated|input.json:input|mesh-bundle:mesh) ;; *) return 1;; esac','case "$name:$tag" in arm0:arm0|arm1:arm1|arm2:arm2|arm3:arm3|arm4:arm4|arm5:arm5|arm6:arm6|input.json:input) ;; *) return 1;; esac')
    r('publish bundle bundle\npublish integrated-bundle integrated\npublish mesh-bundle mesh\npublish input.json input','for i in 0 1 2 3 4 5 6;do publish "arm$i" "arm$i";done\npublish input.json input')
    r('phase=receipt_wait\ndeadline=$((SECONDS+600))','phase=receipt_wait\ndeadline=$((SECONDS+1200))')
    r('head -c 3145729','head -c '+str(TOTAL+1))
    r('== 3145728','== '+str(TOTAL))
    r('four_input_byte_comparisons=all((p/(tag+"-guest-exact")).is_file() for tag in ("bundle","integrated","mesh","input"))','eight_input_byte_comparisons=all((p/(tag+"-guest-exact")).is_file() for tag in ("arm0","arm1","arm2","arm3","arm4","arm5","arm6","input"))')
    r('q["four_input_byte_comparisons"]','q["eight_input_byte_comparisons"]')
    return t

def stage(out):
    p=player_source()
    coverage.stage_runtime(out)
    (out/prior.PLAYER).write_text(p)
    t=out/prior.TRANSPORT;t.write_text(transport_source(t.read_text()))
    subprocess.run(["bash","-n",str(t)],check=True)

def unpack(arms,raw):
    need([x["name"] for x in arms]==list(NAMES) and type(raw) is bytes and len(raw)==TOTAL)
    clears={bg:bytes(col)*(SIZE*SIZE) for bg,col in (("black",(0,0,0,255)),("white",(255,255,255,255)))}
    frames={};off=0
    for arm in arms:
        need([v["view"] for v in arm["views"]]==[0,1])
        for v in arm["views"]:
            need([f["label"] for f in v["frames"]]==list(LABELS));seq=[]
            for f in v["frames"]:
                b=raw[off:off+FRAME];off+=FRAME;need(f["bytes"]==len(b)==FRAME and f["sha256"]==sha(b));seq.append(b)
            for j,bg in enumerate(BACKGROUNDS):
                a,b,c,d=seq[4*j:4*j+4];need(a==d==clears[bg] and b==c)
                frames[(arm["name"],v["view"],bg)]=b
    need(off==TOTAL)
    for v in range(2):
        for bg in BACKGROUNDS:
            f=lambda n:frames[n,v,bg]
            need(f("A")==f("A_normal_rollback")==f("A_final_rollback") and f("S")==f("S_normal_rollback"))
    return frames,clears

def compare(a0,a1,b0,b1):
    z=coverage.pixel_coverage(a0,a1,b0,b1)
    black=b"\0\0\0";white=b"\xff\xff\xff"
    changed=0;err=0;severe=0;common=0
    for i in range(0,FRAME,4):
        a,c,b,d=[x[i:i+3] for x in (a0,a1,b0,b1)]
        if (a==black and c==white) or (b==black and d==white):continue
        common+=1;e=max(abs(x-y) for x,y in zip(a,b));changed+=e>0;err+=e;severe+=e>32
    need(common==z["union_intersection"])
    return dict(coverage=z,common_covered_rgb_changed=changed,common_covered_max_rgb_error_sum=err,common_covered_max_rgb_error_gt32=severe)

def interaction(frames,v):
    # Signed difference of normal-map effects in the two shader contexts.
    # Not an error metric vs original PC or causal result for the full game.
    total=changed=positions=0
    for i in range(0,FRAME,4):
        f=lambda n,bg:frames[n,v,bg][i:i+3]
        if any(f(n,"black")==b"\0\0\0" and f(n,"white")==b"\xff\xff\xff" for n in ("A","N","S","SN")):continue
        positions+=1
        a,n,s,sn=[f(k,"black") for k in ("A","N","S","SN")]
        d=max(abs((w-z)-(y-x)) for x,y,z,w in zip(a,n,s,sn))
        total+=d;changed+=d>0
    return dict(common_four_arm_contribution_positions=positions,nonzero_interaction_positions=changed,max_channel_absolute_interaction_sum=total)

def measure(arms,raw):
    frames,clears=unpack(arms,raw);rows=[]
    for v in range(2):
        f=lambda n,bg:frames[n,v,bg]
        metrics={n:coverage.raster.measure(clears["black"],f(n,"black")) for n in ("A","N","S","SN")}
        comparisons=[]
        for a,b in PAIRS:
            z=compare(f(a,"black"),f(a,"white"),f(b,"black"),f(b,"white"))
            comparisons.append(dict(first=a,second=b,**z))
        rows.append(dict(view=v,metrics=metrics,comparisons=comparisons,interaction=interaction(frames,v)))
    return rows

class Controls(unittest.TestCase):
    def test_stage_source_free(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"generated";stage(out)
            s=(out/prior.PLAYER).read_text();t=(out/prior.TRANSPORT).read_text()
            for a in ("q.arms.Length==7","stream.Length==112L","x.file==\"arm\"+i","normal.GetRawTextureData<byte>()","scene_active_exact","textureRefs","bump_native_expected"):self.assertIn(a,s)
            self.assertNotIn("m.SetTexture(",s);self.assertNotIn("q.textures",s);self.assertNotIn("q.materials",s)
            self.assertIn("eight_input_byte_comparisons",t);self.assertIn("head -c "+str(TOTAL+1),t);self.assertEqual(TOTAL,7340032)
    def fixture(self):
        clears=[bytes((0,0,0,255))* (SIZE*SIZE),bytes((255,255,255,255))*(SIZE*SIZE)]
        colors={"A":(255,255,255,255),"N":(255,255,255,255),"A_normal_rollback":(255,255,255,255),"S":(100,30,20,255),"SN":(110,35,20,255),"S_normal_rollback":(100,30,20,255),"A_final_rollback":(255,255,255,255)}
        arms=[];raw=[]
        for name in NAMES:
            views=[]
            for v in range(2):
                frames=[]
                for j,bg in enumerate(BACKGROUNDS):
                    clear=clears[j];draw=bytes(colors[name])+clear[4:]
                    for label,b in zip(LABELS[j*4:j*4+4],(clear,draw,draw,clear),strict=True):
                        frames.append(dict(label=label,sha256=sha(b),bytes=len(b)));raw.append(b)
                views.append(dict(view=v,frames=frames))
            arms.append(dict(name=name,views=views))
        return arms,b"".join(raw)
    def test_isolated_factors_and_interaction(self):
        arms,raw=self.fixture();rows=measure(arms,raw)
        for row in rows:
            self.assertEqual(row["comparisons"][0]["common_covered_rgb_changed"],0)
            self.assertEqual(row["comparisons"][1]["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"],1)
            self.assertEqual(row["comparisons"][3]["common_covered_max_rgb_error_sum"],10)
            self.assertEqual(row["interaction"]["nonzero_interaction_positions"],1)
            self.assertEqual(row["interaction"]["max_channel_absolute_interaction_sum"],10)
    def test_refuse_hash_and_rollback(self):
        arms,raw=self.fixture()
        with self.assertRaises(ValueError):measure(arms,raw[:-1])
        arms[0]["views"][0]["frames"][0]["sha256"]="0"*64
        with self.assertRaises(ValueError):measure(arms,raw)
        arms,raw=self.fixture();raw=bytearray(raw);i=6*16*FRAME+FRAME
        for off in (i,i+FRAME,i+4*FRAME,i+5*FRAME):
            raw[off]=127
            j=(off-6*16*FRAME)//FRAME
            arms[6]["views"][0]["frames"][j]["sha256"]=sha(bytes(raw[off:off+FRAME]))
        with self.assertRaises(ValueError):measure(arms,bytes(raw))
if __name__=="__main__":unittest.main()
