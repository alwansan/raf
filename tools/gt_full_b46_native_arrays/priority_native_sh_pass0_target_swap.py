"""Private exact-state translated Pass0 camera attachment probe. No submitted module identity."""
import argparse,hashlib,json,math,struct,tempfile,unittest
from pathlib import Path
SIDE=64
N=SIDE*SIDE
TOL=.00001
TAGS=("clear","first","empty","second","untouched-a","restore","untouched-b")
PINS={
  "clients/GT/sessions/20261129-top-material-engine-context/priority-native-sh-pass0-scope-actual-47562137962.json": "532822fae23e0f6a7a34e88e83355f257e145c2f",
  "clients/GT/sessions/20261129-top-material-engine-context/priority-original-sh-compiled-load-actual-47565837736.json": "b7ba5a2cc6bcfeab9a0880b9b98608b444490986",
  "clients/GT/sessions/20261208-sh-paired-member-store-boundary-actual-47979299891.json": "8a613f755033a1def7a32d1abec8b16c608b111e",
  "clients/GT/sessions/20261208-sh-paired-member-output-interface-actual-47983676286.json": "e1356fb2f24a4de94100125672382fb0bfae87b9",
  "clients/GT/sessions/20261208-sh-unity-framebuffer-attachment-canary-actual-47992325004.json": "d216dda7d3bab9532fc2d8b4c09931b9e8416cfd"
}
PATHS=["clients/GT/sessions/20261129-top-material-engine-context/priority-native-sh-pass0-scope-actual-47562137962.json","clients/GT/sessions/20261129-top-material-engine-context/priority-original-sh-compiled-load-actual-47565837736.json","clients/GT/sessions/20261208-sh-paired-member-store-boundary-actual-47979299891.json","clients/GT/sessions/20261208-sh-paired-member-output-interface-actual-47983676286.json","clients/GT/sessions/20261208-sh-unity-framebuffer-attachment-canary-actual-47992325004.json"]
A1="    static void SHIntervene(Camera cam,MeshRenderer a,MeshRenderer b,Material mat,Shader[] shaders,Texture2D read,Row row,Color[] clear,Color[] geometry,Color[][] baseline){"
A2="                    frame.nativeRepeat=Delta(output[step],DualPixels(cam,a,b,native,read),false);"
INJECT="    static int SHAttachWitness=-1;\n    static void SHAttachWrite(string root,string key,string tag,Color[] pixels){\n        Need(pixels.Length==Side*Side);\n        using(var f=new BinaryWriter(new FileStream(Path.Combine(root,key+\"-\"+tag+\".bin\"),FileMode.CreateNew,FileAccess.Write))){\n            foreach(var c in pixels){Need(SHFinite(c));f.Write(c.r);f.Write(c.g);f.Write(c.b);f.Write(c.a);}\n        }\n    }\n    static Color[] SHAttachRead(RenderTexture rt,Texture2D read){\n        var saved=RenderTexture.active;\n        try{\n            RenderTexture.active=rt;read.ReadPixels(new Rect(0,0,Side,Side),0,0,false);read.Apply(false,false);\n            return read.GetPixels();\n        }finally{RenderTexture.active=saved;}\n    }\n    static void SHAttachProbe(Camera cam,MeshRenderer a,MeshRenderer b,Material native,Texture2D read,int band,int arm,int step,Color[] first,Color[] clear){\n        Need(SHAttachWitness>=0&&SHAttachWitness<3&&native.passCount==1&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan);\n        var rt=cam.targetTexture;var active=RenderTexture.active;var ap=a.sharedMaterials;var bp=b.sharedMaterials;\n        bool ae=a.enabled,be=b.enabled;int mask=cam.cullingMask;\n        var projection=cam.projectionMatrix;var view=cam.worldToCameraMatrix;\n        Need(rt!=null&&rt.IsCreated()&&rt.width==Side&&rt.height==Side&&rt.antiAliasing==1&&!rt.sRGB&&\n            rt.graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.R32G32B32A32_SFloat&&read.format==TextureFormat.RGBAFloat);\n        var root=Path.Combine(Path.GetDirectoryName(Priv),\"sh-target-probe\");Directory.CreateDirectory(root);\n        string key=SHAttachWitness+\"-\"+band+\"-\"+arm+\"-\"+step;\n        RenderTexture other=null;\n        try{\n            other=new RenderTexture(rt.descriptor);other.filterMode=rt.filterMode;\n            Need(other.Create()&&other.IsCreated()&&other!=rt&&other.width==rt.width&&other.height==rt.height&&other.graphicsFormat==rt.graphicsFormat&&other.depth==rt.depth&&other.antiAliasing==1&&!other.sRGB);\n            SHAttachWrite(root,key,\"clear\",clear);SHAttachWrite(root,key,\"first\",first);\n            cam.targetTexture=other;Need(cam.targetTexture==other&&cam.projectionMatrix.Equals(projection)&&cam.worldToCameraMatrix.Equals(view));\n            SHAttachWrite(root,key,\"empty\",DualPixels(cam,a,b,null,read));\n            SHAttachWrite(root,key,\"second\",DualPixels(cam,a,b,native,read));\n            Need(cam.targetTexture==other&&cam.actualRenderingPath==RenderingPath.Forward);\n            SHAttachWrite(root,key,\"untouched-a\",SHAttachRead(rt,read));\n            cam.targetTexture=rt;Need(cam.targetTexture==rt&&cam.projectionMatrix.Equals(projection)&&cam.worldToCameraMatrix.Equals(view));\n            SHAttachWrite(root,key,\"restore\",DualPixels(cam,a,b,native,read));\n            SHAttachWrite(root,key,\"untouched-b\",SHAttachRead(other,read));\n            Need(cam.targetTexture==rt&&cam.actualRenderingPath==RenderingPath.Forward&&RenderTexture.active==active);\n            File.WriteAllText(Path.Combine(root,key+\"-done.txt\"),\"target_format_binding_restore_verified\");\n        }finally{\n            cam.targetTexture=rt;cam.cullingMask=mask;a.sharedMaterials=ap;b.sharedMaterials=bp;a.enabled=ae;b.enabled=be;\n            RenderTexture.active=active;if(other!=null){other.Release();UnityEngine.Object.DestroyImmediate(other);}\n        }\n    }\n"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+bytes([0])+b).hexdigest()
def history():
    data=[]
    for name in PATHS:
        b=Path(name).read_bytes();need(blob(b)==PINS[name],"history_pin");data.append(json.loads(b))
    a,b,c,d,e=data
    need([q["run"] for q in data]==[47562137962,47565837736,47979299891,47983676286,47992325004] and all(q["conclusion"]=="success" for q in data),"history_runs")
    need(a["original_native_witnesses"]==3 and a["accepted_pairs"]==a["full_rgba_and_effect_equal_pairs"]==12 and all(a[k] for k in ("all_507_mips_sampler_exact","all_201_native_material_links_uv_exact","source_packet_unchanged","material_packet_unchanged","settings_restored","all_context_controls_exact")),"history_pass")
    rows=b["observed"]["paired_stage_reports"]
    need(len(rows)==4 and {(r["mask"],r["stage"]):r["compiled_named_sh_load_observed"] for r in rows}=={(3,"vertex"):True,(3,"fragment"):True,(19,"vertex"):False,(19,"fragment"):False},"compiled_routes")
    q=c["observed"];rows=q["stage_reports"];need(len(rows)==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8,"layout")
    seen=set();n=0;routes=0
    for r in rows:
        k=(r["arm"],r["mask"],r["stage"])
        need(k not in seen and k[0] in ("explicit_selector","engine_pragma") and k[1] in (3,19) and k[2] in ("vertex","fragment"),"stage_population")
        seen.add(k);need(r["cpu_layout_diagnostic"]["reason"]=="descriptor_duplicate" and r["layout_state"]=="unsupported_or_incomplete_layout","descriptor")
        v=r["paired_member_store_boundary_diagnostic"]["classified_store_occurrences"]
        need(v==(12 if k[1:]==(3,"fragment") else 0),"store_partition");n+=v;routes+=int(v>0)
    t=d["observed"]["paired_member_output_interface_totals"]
    need(n==t["classified_interface_occurrences"]==24 and routes==t["distinct_stage_slot_coordinates"]==2 and t["slot_occurrence_counts"][0]==24 and not any(t["slot_occurrence_counts"][1:]) and t["historical_owned_lane_occurrences"]==72 and not any(t["unresolved_reasons"]),"slot")
    need(d["observed"]["admitted_layout_stages"]==0 and not t["framebuffer_binding_verified"] and not t["output_causality_verified"],"output_gate")
    f=e["observed"];need(e["cleanup_pass"] and e["independent_aggregate_pass"] and f["exact_float_lanes"]==5120 and f["authored_rendertexture_binding_verified"] and f["swapped_binding_exact"] and not f["original_framebuffer_binding_verified"],"calibration")
    return dict(historical_stage_pairs=8,historical_named_fragment_candidate_routes=2,historical_output_stores=24,historical_strict_admitted_layout_stages=0,shared_route_class_mask=3,comparison_mask=19,historical_route_class_join_only=True,exact_submitted_module_identity_verified=False)
def patch(s):
    need(s.count(A1)==s.count(A2)==1 and "SHAttachProbe(" not in s,"editor_anchors")
    return s.replace(A1,INJECT+A1+"\n        SHAttachWitness++;",1).replace(A2,A2+"\n                    if(passes==1)SHAttachProbe(cam,a,b,native,read,band,arm,step,output[step],clear);",1)
def pixels(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==N*16,"raw_size")
    b=p.read_bytes();v=list(struct.iter_unpack("<4f",b));need(all(math.isfinite(x) for row in v for x in row),"nonfinite");return b,v
def same(a,b,n=4):return all(abs(x-y)<=TOL for x,y in zip(a[:n],b[:n]))
def delta(a,b):return sum(not same(x,y) for x,y in zip(a,b,strict=True))
def coverage(a,c):
    l=r=0
    for i,(x,y) in enumerate(zip(a,c,strict=True)):
        if not same(x,y):
            if i%SIDE<SIDE//2:l+=1
            else:r+=1
    return l,r
def effect(a,b,c):
    l=r=out=0
    for i,(x,y,z) in enumerate(zip(a,b,c,strict=True)):
        if not same(x,y,3):
            if same(x,z) or same(y,z):out+=1
            elif i%SIDE<SIDE//2:l+=1
            else:r+=1
    return l,r,out
def frame(root,key,expected):
    p=root/(key+"-done.txt")
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=64 and p.read_text()=="target_format_binding_restore_verified","binding_marker")
    v={k:pixels(root/(key+"-"+k+".bin")) for k in TAGS}
    pairs=(("clear","empty"),("first","second"),("first","untouched-a"),("first","restore"),("second","untouched-b"))
    need(all(delta(v[a][1],v[b][1])==0 for a,b in pairs),"target_pixel_drift")
    c=coverage(v["first"][1],v["clear"][1]);need(c==expected and min(c)>0,"coverage")
    exact=sum(sum(x==y for x,y in zip(struct.iter_unpack("<4I",v[a][0]),struct.iter_unpack("<4I",v[b][0]),strict=True)) for a,b in pairs)
    return v["first"][1],v["clear"][1],exact
def audit(root,out):
    need(root.is_dir() and not root.is_symlink(),"raw_root")
    need(out["phase"]=="complete" and out["sh_pass0_accepted_arms"]==12 and out["sh_band_all_12_arms_admitted"] and out["all_context_controls_exact"] and out["settings_restored"] and out["public_keywords_unchanged"],"base_admission")
    rows=out["sh_pass0_rows"];need(len(rows)==3,"witness_count")
    names=set();n=bit=effects=0
    for i,r in enumerate(rows):
        need(r["witness"]==i and r["isolated"]["trusted"] and len(r["isolated"]["arms"])==len(r["comparisons"])==4,"witness_schema")
        for j,(a,c) in enumerate(zip(r["isolated"]["arms"],r["comparisons"],strict=True)):
            band,arm=j//2+1,j%2;mask=(3,19)[arm]
            need(a["accepted"] and a["state"]=="rgb_response_observed" and c["accepted"] and c["state"]=="pass0_full_rgba_and_effect_equal" and a["band"]==band and a["mask"]==mask and c["band"]==band and c["mask"]==mask,"prior_pass0_replay")
            q=a["observed"];need(len(q["frames"])==3,"frames");p=[];clears=[]
            for step,f in enumerate(q["frames"]):
                need(f["step"]==step and f["expectedMask"]==mask and f["vertexMask"]==f["fragmentMask"]==mask,"frame_route")
                key=f"{i}-{band}-{arm}-{step}"
                names.update({key+"-"+k+".bin" for k in TAGS}|{key+"-done.txt"})
                v,cl,ex=frame(root,key,(f["nativeLeft"],f["nativeRight"]))
                p.append(v);clears.append(cl);bit+=ex;n+=1
            need(delta(clears[0],clears[1])==delta(clears[0],clears[2])==0 and delta(p[0],p[2])==0,"coefficient_restore")
            e=effect(p[0],p[1],clears[0]);need(e==(q["rgbChangedLeft"],q["rgbChangedRight"],q["rgbChangedOutside"]) and min(e[:2])>0 and e[2]==0,"coefficient_effect");effects+=1
    need({p.name for p in root.iterdir()}==names and n==36 and effects==12,"private_population")
    return dict(scope="original_derived_exact_state_pass0_editor_target_swap",witnesses=3,arms=12,frames=n,readback_vectors=n*7*N,comparison_vectors=n*5*N,bit_exact_comparison_vectors=bit,within_historical_tolerance_comparison_vectors=n*5*N,coefficient_response_arms=effects,original_derived_wrapper_target_swap_verified=True,original_derived_wrapper_rendertexture_binding_verified=True,original_source_packet_replayed=True,original_material_packet_replayed=True,source_free=False,original_binary_module_identity_verified=False,original_framebuffer_binding_verified=False,original_output_causality_verified=False,actual_runtime_descriptor_values_verified=False,direct_original_sh_consumption_verified=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def make(self,root):
        c=[(.125,.25,.375,.5)]*N;a=list(c);a[0]=(1.,.5,.25,1.);a[SIDE-1]=(.5,1.,.25,1.)
        key="0-1-0-0"
        for k in TAGS:
            v=c if k in ("clear","empty") else a
            (root/(key+"-"+k+".bin")).write_bytes(b"".join(struct.pack("<4f",*x) for x in v))
        (root/(key+"-done.txt")).write_text("target_format_binding_restore_verified");return key
    def test_history(self):self.assertEqual(history()["historical_strict_admitted_layout_stages"],0)
    def test_patch(self):
        s=patch(A1+"\n"+A2);self.assertEqual(s.count("SHAttachWitness++;"),1);self.assertEqual(s.count("if(passes==1)SHAttachProbe"),1)
    def test_duplicate(self):
        with self.assertRaises(ValueError):patch(A1*2+A2)
    def test_good(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r);self.assertEqual(frame(r,k,(1,1))[2],N*5)
    def reject(self,tag):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r);p=r/(k+"-"+tag+".bin");p.write_bytes(struct.pack("<f",99.)+p.read_bytes()[4:])
            with self.assertRaises(ValueError):frame(r,k,(1,1))
    def test_swap(self):self.reject("second")
    def test_untouched_a(self):self.reject("untouched-a")
    def test_untouched_b(self):self.reject("untouched-b")
    def test_clear(self):self.reject("empty")
    def test_restore(self):self.reject("restore")
    def test_coverage(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r)
            with self.assertRaises(ValueError):frame(r,k,(2,1))
    def test_nonfinite(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r);p=r/(k+"-first.bin");p.write_bytes(struct.pack("<f",float("nan"))+p.read_bytes()[4:])
            with self.assertRaises(ValueError):frame(r,k,(1,1))
    def test_effect(self):
        c=[(0,0,0,0)]*N;a=list(c);b=list(c)
        for i in (0,SIDE-1):a[i]=(1,1,1,1);b[i]=(2,1,1,1)
        self.assertEqual(effect(a,b,c),(1,1,0));self.assertEqual(effect(c,b,c),(0,0,2))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","patch","audit"))
    for k in ("source","destination","raw","base","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PASS0_TARGET_SWAP_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        h=history()
        if a.mode=="patch":
            b=a.source.read_bytes();need(blob(b)=="4dc2e855f8ba5688a48a49083935a9d2d411350d","source_pin")
            a.destination.write_text(patch(b.decode("utf8")),encoding="utf8");return
        need(a.base.is_file() and 0<a.base.stat().st_size<=64*1024*1024,"base_bound")
        q=audit(a.raw,json.loads(a.base.read_bytes()));q.update(h)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_PASS0_TARGET_SWAP_CENSUS "+json.dumps(q,sort_keys=True))
    except (ValueError,OSError,KeyError,TypeError) as e:
        r=str(e);print("GT_SH_PASS0_TARGET_SWAP_INCONCLUSIVE="+(r if r.isidentifier() else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
