"""Fifth residual-white diagnostic: source-free stage and independent pixel oracle.

The candidate already rendered on Android. This measures only sensitivity to
the authored diagnostic light, never claims original light or production repair.
All images, scene data and positions stay private.
"""
import argparse,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_fifth_shader_raster as raster
from tools.white_mesh_batch import wm01_fifth_route_transport as route
prior=raster.prior
need=raster.need;sha=raster.sha
ARMS=raster.NAMES;LABELS=raster.coverage.LABELS;SIZE=raster.coverage.SIZE;FRAME=raster.coverage.FRAME
PREFIXES=("","half_","quarter_","restore_")
LEVELS=(2,1,.5,2)
FRAMES=96
TARGETS=(0,2)

def history():
    q=route.history()
    rows=[(c["case_index"],v["view"],v["candidate"]["exact_white"]) for c in q["cases"] for v in c["views"]]
    need(rows==[(0,0,0),(0,1,599),(1,0,0),(1,1,0),(2,0,0),(2,1,1)])
    need(sum(z[2] for z in rows)==600)
    return q

def player_source():
    s=raster.player_source()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    for a in ('sun.intensity=2;sun.color=Color.white;', 'sun.transform.rotation=Quaternion.Euler(40,25,0);',
              'RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);',
              'cam.allowHDR=false;cam.allowMSAA=false;', 'RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear'):
        need(s.count(a)==1)
    r('public bool scene_valid_before,','public bool light_schedule_exact,scene_valid_before,')
    r('q.case_index<3','q.case_index<3&&q.case_index!=1')
    r('     for(int v=0;v<2;v++){','''     var lightRotation=sun.transform.rotation;var lightColor=sun.color;var lightMask=sun.cullingMask;
     var lightAmbient=RenderSettings.ambientLight;var camRotation=cam.transform.rotation;
     var keys=mats[0].shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
     Need(Same(sun.intensity,2f)&&slotNames.Length==9);
     for(int v=0;v<2;v++){''')
    r('       foreach(var bg in new[]{"black","white"}){','''       var levels=arm.name=="B"?new[]{2f,1f,.5f,2f}:new[]{2f};
       var prefixes=arm.name=="B"?new[]{"","half_","quarter_","restore_"}:new[]{""};
       var pose=cam.transform.position;camRotation=cam.transform.rotation;
       for(int k=0;k<levels.Length;k++){
         sun.intensity=levels[k];
         Need(Same(sun.intensity,levels[k])&&RenderSettings.sun==sun&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask&&sun.type==LightType.Directional&&sun.shadows==LightShadows.None&&sun.renderMode==LightRenderMode.ForcePixel&&RenderSettings.ambientLight==lightAmbient);
         Need(cam.transform.position==pose&&cam.transform.rotation==camRotation&&mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh&&mats[0].shader==originalShader&&keys.SequenceEqual(mats[0].shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal))&&slotNames.Select(n=>mats[0].GetTexture(n)).SequenceEqual(textureRefs));
         foreach(var bg in new[]{"black","white"}){''')
    for label in ("empty0","draw","repeat","empty1"):
        r('file,bg+"_'+label+'")','file,prefixes[k]+bg+"_'+label+'")')
    r('''       }
     }
     arm.bindings_stable=''','''         }
         Need(Same(sun.intensity,levels[k])&&RenderSettings.sun==sun&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask&&RenderSettings.ambientLight==lightAmbient);
         Need(cam.transform.position==pose&&cam.transform.rotation==camRotation&&mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh&&mats[0].shader==originalShader&&keys.SequenceEqual(mats[0].shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal))&&slotNames.Select(n=>mats[0].GetTexture(n)).SequenceEqual(textureRefs));
       }
       Need(Same(sun.intensity,2f));
     }
     arm.light_schedule_exact=true;
     arm.bindings_stable=''')
    r('stream.Length==48L*Size*Size*4','stream.Length==96L*Size*Size*4&&r.arms.All(x=>x.light_schedule_exact)')
    return s

def stage(out):
    history();raster.stage(out)
    (out/prior.PLAYER).write_text(player_source())
    p=out/prior.TRANSPORT;s=p.read_text()
    s=prior.replace(s,"head -c 3145729","head -c 6291457")
    s=prior.replace(s,"== 3145728","== 6291456")
    p.write_text(s);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_FIFTH_RESIDUAL_LIGHT_STAGE=PASS source_free=true frames=96 cases=0,2")

def frames_and_replay(arms,raw):
    need([a["name"] for a in arms]==list(ARMS) and len(raw)==FRAMES*FRAME)
    at=0;frames={};normal=[];base_arms=[]
    for a in arms:
        need(a["light_schedule_exact"] is True and [v["view"] for v in a["views"]]==[0,1])
        aa=dict(name=a["name"],views=[]);base_arms.append(aa)
        prefixes=PREFIXES if a["name"]=="B" else ("",)
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==[p+l for p in prefixes for l in LABELS])
            vv=dict(view=v["view"],frames=[]);aa["views"].append(vv)
            for f in v["frames"]:
                b=raw[at:at+FRAME];at+=FRAME
                need(f["bytes"]==len(b)==FRAME and f["sha256"]==sha(b))
                frames[a["name"],v["view"],f["label"]]=b
                if f["label"] in LABELS:vv["frames"].append(f);normal.append(b)
            for p in prefixes:
                for bg in ("black","white"):
                    e,d,r,z=[frames[a["name"],v["view"],p+bg+"_"+k] for k in ("empty0","draw","repeat","empty1")]
                    clear=bytes((0,0,0,255) if bg=="black" else (255,255,255,255))*(SIZE*SIZE)
                    need(e==z==clear and d==r)
    need(at==len(raw))
    for v in range(2):
        for l in LABELS:need(frames["B",v,l]==frames["B",v,"restore_"+l])
    return frames,raster.measure(base_arms,b"".join(normal))

def partition(a,b):
    # Two backgrounds distinguish visible black/white from unchanged clear.
    need(len(a)==len(b)==2 and all(len(z)==FRAME for z in (*a,*b)))
    o=dict(residual_white_positions=0,white_persisted=0,white_to_chromatic=0,white_to_neutral_nonwhite=0,
           white_to_black=0,white_to_unobserved=0,white_to_background_dependent=0,new_white=0,
           baseline_union=0,probe_union=0,lost=0,gained=0,background_dependent=0)
    clear=((0,0,0),(255,255,255))
    for i in range(0,FRAME,4):
        x=[tuple(z[i:i+3]) for z in a];y=[tuple(z[i:i+3]) for z in b]
        av=any(x[j]!=clear[j] for j in range(2));bv=any(y[j]!=clear[j] for j in range(2))
        aw=x==[clear[1],clear[1]];bw=y==[clear[1],clear[1]]
        dependent=bv and y[0]!=y[1]
        o["baseline_union"]+=av;o["probe_union"]+=bv;o["lost"]+=av and not bv;o["gained"]+=bv and not av
        o["background_dependent"]+=dependent;o["new_white"]+=bw and not aw
        if not aw:continue
        o["residual_white_positions"]+=1
        if not bv:k="white_to_unobserved"
        elif dependent:k="white_to_background_dependent"
        elif bw:k="white_persisted"
        elif y[0]==clear[0]:k="white_to_black"
        elif max(y[0])-min(y[0])>=12:k="white_to_chromatic"
        else:k="white_to_neutral_nonwhite"
        o[k]+=1
    keys=("white_persisted","white_to_chromatic","white_to_neutral_nonwhite","white_to_black","white_to_unobserved","white_to_background_dependent")
    need(sum(o[k] for k in keys)==o["residual_white_positions"])
    o["contribution_mask_exact"]=o["lost"]==o["gained"]==0
    return o

def measure(arms,raw,case=None):
    frames,baseline=frames_and_replay(arms,raw)
    if case is not None:
        need(case in TARGETS and baseline==history()["cases"][case]["views"])
    rows=[]
    for v in range(2):
        base=[frames["B",v,b+"_draw"] for b in ("black","white")]
        probes=[partition(base,[frames["B",v,p+b+"_draw"] for b in ("black","white")]) for p in ("half_","quarter_")]
        need(all(x["residual_white_positions"]==baseline[v]["candidate"]["exact_white"] for x in probes))
        rows.append(dict(view=v,half=probes[0],quarter=probes[1]))
    return dict(private_frames=96,historical_raster_exact=case is not None,exact_repeat_and_rollback=True,views=rows,
                actual_selected_module_identity_verified=False,original_lighting_verified=False,white_mesh_repair_verified=False,game_runtime=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);s=(p/prior.PLAYER).read_text()
            self.assertIn('new[]{2f,1f,.5f,2f}',s);self.assertIn("96L*Size*Size*4",s)
            self.assertIn("light_schedule_exact=true",s);self.assertIn("6291456",(p/prior.TRANSPORT).read_text())
    def fixture(self):
        clears={b:bytes(rgb)*(SIZE*SIZE) for b,rgb in (("black",(0,0,0,255)),("white",(255,255,255,255)))}
        arms=[];raw=[]
        for n in ARMS:
            views=[]
            for v in range(2):
                fs=[]
                for p in (PREFIXES if n=="B" else ("",)):
                    for bg in ("black","white"):
                        c=clears[bg];pix=(255,255,255,255) if p in ("","restore_") else (100,50,20,255) if p=="half_" else (0,0,0,255)
                        d=bytes(pix)+c[4:]
                        for label,b in zip(("empty0","draw","repeat","empty1"),(c,d,d,c),strict=True):
                            fs.append(dict(label=p+bg+"_"+label,bytes=len(b),sha256=sha(b)));raw.append(b)
                views.append(dict(view=v,frames=fs))
            arms.append(dict(name=n,views=views,light_schedule_exact=True))
        return arms,b"".join(raw)
    def test_measure(self):
        arms,raw=self.fixture();q=measure(arms,raw)
        self.assertTrue(all(v["half"]["white_to_chromatic"]==1 and v["quarter"]["white_to_black"]==1 for v in q["views"]))
        self.assertTrue(all(v["half"]["contribution_mask_exact"] and v["quarter"]["contribution_mask_exact"] for v in q["views"]))
        self.assertFalse(q["actual_selected_module_identity_verified"])
        with self.assertRaises(ValueError):measure(arms,raw[:-1]+b"\0")
    def test_partition_lost_and_background_dependent(self):
        w=bytes((255,255,255,255));k=bytes((0,0,0,255));a=(w+w+k*(SIZE*SIZE-2),w*(SIZE*SIZE))
        b=(k+bytes((50,25,0,255))+k*(SIZE*SIZE-2),w*(SIZE*SIZE))
        q=partition(a,b);self.assertEqual((q["white_to_unobserved"],q["white_to_background_dependent"],q["white_to_chromatic"]),(1,1,0))
        self.assertFalse(q["contribution_mask_exact"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    o=dict(status="AUTHORED_FIFTH_RESIDUAL_LIGHT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),target_cases=list(TARGETS),historical_residual_white=600,planned_frames_per_case=FRAMES,actual_guest=False,actual_player_build=False,original_lighting_verified=False,game_runtime=False,XAPK=False)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_RESIDUAL_LIGHT_CONTROLS "+json.dumps(o,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
