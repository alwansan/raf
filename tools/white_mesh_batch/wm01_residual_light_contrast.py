"""Source-free residual-white light intensity discriminator.

Prepared for second cohort cases 0 and 3 only. Preserve the existing A/B/A
scene bundle loading, exact renderer and material gates, camera and light
identity. Within B, compare diagnostic directional intensity 2 -> 1 -> 2.
Not a reconstruction of original lights or a proposed production setting.
"""
import hashlib,json,unittest
from pathlib import Path

SOURCE=Path("tools/white_mesh_batch/Wm01SampleCoverageRuntime.cs")
TRIAGE=Path("clients/WHITE_MESH/residual-white-triage-20261206.json")
ARMS=("A","B","A_rollback")
BACKGROUNDS=("black","white")
LABELS=tuple(bg+"_"+s for bg in BACKGROUNDS for s in ("empty0","draw","repeat","empty1"))

def need(ok):
    if not ok:raise ValueError("residual_light_contract")

def once(s,a,b):
    need(s.count(a)==1)
    return s.replace(a,b,1)

def history():
    q=json.loads(TRIAGE.read_text())
    need(q["status"]=="HISTORICAL_RESIDUAL_WHITE_DIAGNOSTIC_TRIAGE" and q["scope"]==dict(cohorts=2,distinct_case_views=16,private_frames_previously_verified=384))
    need(q["totals"]["before_white"]==1376 and q["totals"]["after_white"]==31 and q["second_cohort_exact_white"]==27 and q["top_two_view_exact_white"]==21)
    need([(x["cohort"],x["case_index"],x["view"],x["white"]) for x in q["ranked_remaining_exact_white_views"][:2]]==[(2,0,1,12),(2,3,1,9)])
    return q

def stage_player(s):
    for anchor in ('sun.intensity=2;sun.color=Color.white;', 'sun.transform.rotation=Quaternion.Euler(40,25,0);', 'RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);', 'cam.allowHDR=false;cam.allowMSAA=false;', 'RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear'):
        need(s.count(anchor)==1)
    s=once(s,"[Serializable] class Input {public string run_id,scene;",
        "[Serializable] class Input {public bool residual_light_contrast;public string run_id,scene;")
    s=once(s,"public int case_index,guest_api,width=128,height=128;",
        "public bool residual_light_contrast;public int case_index,guest_api,width=128,height=128;")
    s=once(s,"public string name;public bool bundle_sha_exact,scene_path_exact,scene_loaded,geometry_counts_exact",
        "public string name;public bool light_intensity_schedule_exact,bundle_sha_exact,scene_path_exact,scene_loaded,geometry_counts_exact")
    s=once(s,"q.arms.Length==3&&q.materials.Length==1",
        "q.residual_light_contrast&&(q.case_index==0||q.case_index==3)&&q.arms.Length==3&&q.materials.Length==1")
    s=once(s,"r.run_id=q.run_id;r.case_index=q.case_index;",
        "r.run_id=q.run_id;r.case_index=q.case_index;r.residual_light_contrast=q.residual_light_contrast;")
    s=once(s,'     for(int v=0;v<2;v++){',
        '''     // All B intensity arms reuse the actual light, renderer, camera and material objects.
     var originalMaterial=mats.Single();var originalShader=originalMaterial.shader;
     var originalKeys=originalMaterial.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
     var textureSlots=q.materials[0].slots.Where(x=>originalMaterial.HasProperty(x.name)).ToArray();
     var originalTextures=textureSlots.Select(x=>originalMaterial.GetTexture(x.name)).ToArray();
     var lightRotation=sun.transform.rotation;var lightColor=sun.color;var lightMask=sun.cullingMask;
     Need(textureSlots.Length==9&&Same(sun.intensity,2f));
     for(int v=0;v<2;v++){''')
    s=once(s,'       foreach(var bg in new[]{"black","white"}){',
        '''       var levels=arm.name=="B"?new[]{2f,1f,2f}:new[]{2f};
       var prefixes=arm.name=="B"?new[]{"","half_","restore_"}:new[]{""};
       for(int k=0;k<levels.Length;k++){
         sun.intensity=levels[k];Need(Same(sun.intensity,levels[k]));
         Need(RenderSettings.sun==sun&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask&&sun.type==LightType.Directional&&sun.shadows==LightShadows.None&&sun.renderMode==LightRenderMode.ForcePixel);
         Need(mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh&&originalMaterial.shader==originalShader&&originalKeys.SequenceEqual(originalMaterial.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal))&&textureSlots.Select(x=>originalMaterial.GetTexture(x.name)).SequenceEqual(originalTextures));
         foreach(var bg in new[]{"black","white"}){''')
    for name in ("empty0","draw","repeat","empty1"):
        s=once(s,'file,bg+"_'+name+'")','file,prefixes[k]+bg+"_'+name+'")')
    s=once(s,'''       }
     }
     arm.bindings_stable=mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh;''',
        '''         }
         Need(Same(sun.intensity,levels[k])&&RenderSettings.sun==sun&&sun.transform.rotation==lightRotation&&sun.color==lightColor&&sun.cullingMask==lightMask);
         Need(originalMaterial.shader==originalShader&&originalKeys.SequenceEqual(originalMaterial.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal))&&textureSlots.Select(x=>originalMaterial.GetTexture(x.name)).SequenceEqual(originalTextures));
       }
       Need(Same(sun.intensity,2f));
     }
     arm.light_intensity_schedule_exact=true;
     arm.bindings_stable=mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh;''')
    s=once(s,"stream.Length==48L*Size*Size*4","stream.Length==80L*Size*Size*4&&r.arms.All(x=>x.light_intensity_schedule_exact)")
    return s

def measure(arms,raw,width=128,height=128):
    """Exact frame digest/order/clear/repeat and light rollback, no payload output."""
    need(type(width) is int and type(height) is int and width>0 and height>0 and width*height<=1024*1024)
    n=width*height;size=n*4
    clears={bg:bytes(rgb)*n for bg,rgb in (("black",(0,0,0,255)),("white",(255,255,255,255)))}
    need([a["name"] for a in arms]==list(ARMS) and type(raw) is bytes and len(raw)==80*size)
    p=0;frames={}
    for a in arms:
        need(a["light_intensity_schedule_exact"] is True and [v["view"] for v in a["views"]]==[0,1])
        prefixes=("","half_","restore_") if a["name"]=="B" else ("",)
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==[prefix+l for prefix in prefixes for l in LABELS])
            for prefix in prefixes:
                for bg in BACKGROUNDS:
                    seq=[]
                    for j in range(4):
                        f=v["frames"][(prefixes.index(prefix)*8)+(BACKGROUNDS.index(bg)*4)+j]
                        b=raw[p:p+size];p+=size
                        need(f["bytes"]==len(b)==size and f["sha256"]==hashlib.sha256(b).hexdigest());seq.append(b)
                    need(seq[0]==seq[3]==clears[bg] and seq[1]==seq[2])
                    frames[(a["name"],v["view"],prefix,bg)]=seq[1]
    need(p==len(raw));rows=[]
    for view in range(2):
        for bg in BACKGROUNDS:
            need(frames["A",view,"",bg]==frames["A_rollback",view,"",bg])
            need(frames["B",view,"",bg]==frames["B",view,"restore_",bg])
        out=dict(view=view,baseline_white_black=0,half_white_black=0,baseline_white_to_nonwhite_same_pixel=0,
            baseline_white_to_chromatic_same_pixel=0,baseline_white_to_unobserved=0,baseline_union=0,half_union=0,lost=0,gained=0,
            changed_rgb_black=0,changed_rgb_white=0,changed_alpha_black=0,changed_alpha_white=0)
        for i in range(0,size,4):
            a={bg:frames["B",view,"",bg][i:i+4] for bg in BACKGROUNDS}
            b={bg:frames["B",view,"half_",bg][i:i+4] for bg in BACKGROUNDS}
            vis_a=any(a[bg][:3]!=clears[bg][i:i+3] for bg in BACKGROUNDS)
            vis_b=any(b[bg][:3]!=clears[bg][i:i+3] for bg in BACKGROUNDS)
            wa=a["black"][:3]==b"\xff"*3;wb=b["black"][:3]==b"\xff"*3
            out["baseline_union"]+=vis_a;out["half_union"]+=vis_b;out["lost"]+=vis_a and not vis_b;out["gained"]+=vis_b and not vis_a
            out["baseline_white_black"]+=wa;out["half_white_black"]+=wb
            out["baseline_white_to_nonwhite_same_pixel"]+=wa and not wb and vis_b
            out["baseline_white_to_chromatic_same_pixel"]+=wa and vis_b and max(b["black"][:3])-min(b["black"][:3])>=12
            out["baseline_white_to_unobserved"]+=wa and not vis_b
            for bg in BACKGROUNDS:
                out["changed_rgb_"+bg]+=a[bg][:3]!=b[bg][:3]
                out["changed_alpha_"+bg]+=a[bg][3]!=b[bg][3]
        out["dual_background_rgb_union_mask_equal"]=out["lost"]==out["gained"]==0
        rows.append(out)
    return dict(private_frames=80,repeat_and_light_rollback_exact=True,source_bundle_rollback_exact=True,
        views=rows,actual_selected_module_identity_verified=False,original_lighting_verified=False,
        white_mesh_repair_verified=False,game_runtime=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        s=SOURCE.read_text();t=stage_player(s)
        self.assertIn('arm.name=="B"?new[]{2f,1f,2f}',t)
        self.assertIn("stream.Length==80L*Size*Size*4",t)
        self.assertIn("sun.transform.rotation==lightRotation",t)
        with self.assertRaises(ValueError):stage_player(t)
        with self.assertRaises(ValueError):stage_player(s.replace("sun.intensity=2;","sun.intensity=4;"))
    def test_measure(self):
        arms=[];raw=bytearray()
        for n in ARMS:
            views=[]
            for v in range(2):
                fs=[]
                for prefix in (("","half_","restore_") if n=="B" else ("",)):
                    for bg,clear in (("black",b"\x00\x00\x00\xff"),("white",b"\xff\xff\xff\xff")):
                        pixel=b"\xff\xff\xff\xff" if prefix!="half_" else b"\x64\x32\x32\xff"
                        for label,b in zip(("empty0","draw","repeat","empty1"),(clear,pixel,pixel,clear)):
                            fs.append(dict(label=prefix+bg+"_"+label,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()));raw.extend(b)
                views.append(dict(view=v,frames=fs))
            arms.append(dict(name=n,views=views,light_intensity_schedule_exact=True))
        q=measure(arms,bytes(raw),1,1)
        self.assertTrue(all(v["baseline_white_to_chromatic_same_pixel"]==1 and v["lost"]==0 for v in q["views"]))
        self.assertFalse(q["original_lighting_verified"])
        raw[-1]^=1
        with self.assertRaises(ValueError):measure(arms,bytes(raw),1,1)

if __name__=="__main__":unittest.main()
