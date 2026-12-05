"""Bounded actual-module attribution for the residual-light experiment.

Source-free staging and synthetic controls only. Actual caller must first
authenticate the second-cohort bundle, exact same-run catalog, guest inputs,
paired receipts/frames and layer lifecycle. Only B draw markers are captured.
"""
import hashlib,json,re,tarfile,unittest
from tools.white_mesh_batch import wm01_residual_light_contrast as contrast

need=contrast.need;once=contrast.once
MARKERS=tuple("b_"+n+"_v"+str(v) for n in ("base","half","restore") for v in range(2))
LIMIT=64*1024*1024

def marked_player(s):
    s=contrast.stage_player(s)
    s=once(s,'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){',
        'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,string marker=null,string id=null){')
    s=once(s,'     cam.Render();RenderTexture.active=rt;',
        '     if(marker!=null){Need(id!=null);Atomic(marker,id);}\n     cam.Render();RenderTexture.active=rt;')
    s=once(s,'}finally{RenderTexture.active=before;}','}finally{RenderTexture.active=before;if(marker!=null&&File.Exists(marker))File.Delete(marker);}')
    s=once(s,'void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file){',
        'void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file,string marker){')
    s=once(s,'mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,prefixes[k]+bg+"_draw"));',
        'mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,prefixes[k]+bg+"_draw",arm.name=="B"&&bg=="black"?marker:null,"b_"+new[]{"base","half","restore"}[k]+"_v"+v));')
    s=once(s,'Observe(scene,q,x,a,stream);','Observe(scene,q,x,a,stream,Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture","marker"));')
    s=once(s,'Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready")',
        'Directory.CreateDirectory(root);string trace=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");Need(!Directory.Exists(trace));Directory.CreateDirectory(trace);Atomic(Path.Combine(root,"ready")')
    return s

def archive(path):
    need(path.is_file() and 1024<=path.stat().st_size<=LIMIT and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    out={};total=0
    with tarfile.open(path,"r:") as t:
        for m in t:
            n=m.name.removeprefix("./")
            if m.isdir() and n in ("","."):continue
            need(m.isfile() and not m.issym() and not m.islnk() and n not in out)
            z=re.fullmatch(r"([a-z_]+_v[01])-[0-9]{1,3}\.(json|vert\.spv|frag\.spv)",n)
            need(z is not None and z[1] in MARKERS and 0<m.size<=2*1024*1024 and len(out)<18)
            total+=m.size;need(total<=LIMIT);f=t.extractfile(m);need(f is not None)
            raw=f.read(m.size+1);need(len(raw)==m.size);out[n]=raw
    return out

def targets(files,index_count,validate):
    need(type(index_count) is int and index_count>0 and len(files)==18)
    out={};seen=set()
    for n,raw in sorted(files.items()):
        if not n.endswith(".json"):continue
        stem=n[:-5];m=stem.rsplit("-",1)[0];r=json.loads(raw)
        need(m in MARKERS and m not in out and r["schema"]==1 and r["marker"]==m)
        need(r["kind"]=="draw_indexed" and type(r["count"]) is int and r["count"]==index_count and type(r["instances"]) is int and r["instances"]==1)
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v=files[stem+".vert.spv"];f=files[stem+".frag.spv"];validate(v,0);validate(f,4)
        out[m]=(hashlib.sha256(v).hexdigest(),hashlib.sha256(f).hexdigest())
        seen.update((n,stem+".vert.spv",stem+".frag.spv"))
    need(set(out)==set(MARKERS) and set(files)==seen)
    return out

def classify(selected,pairs,expected_count=524):
    """Report exact module equality independently from key uniqueness.

    Never reject an actual catalog pair solely because multiple serialized
    keyword keys share identical modules. Do not infer the selected key.
    An intensity-induced pair change remains INCONCLUSIVE for light-only
    attribution even if both pairs are in the admitted original catalog.
    """
    need(set(selected)==set(MARKERS) and len(pairs)==expected_count)
    by_pair={}
    for k,p in pairs.items():
        need(type(k) is tuple and len(k)==2 and type(k[0]) is int and type(k[1]) is tuple)
        need(type(p) is tuple and len(p)==2)
        by_pair.setdefault(p,[]).append(k)
    ordinals={lane:{k:i for i,k in enumerate(sorted(k for l,k in pairs if l==lane))} for lane in {l for l,k in pairs}}
    rows=[]
    for marker in MARKERS:
        candidates=by_pair.get(selected[marker],[])
        r=dict(marker=marker,catalog_pair_exact=bool(candidates),catalog_key_candidates=len(candidates),catalog_key_unique=len(candidates)==1)
        if len(candidates)==1:
            l,k=candidates[0];r.update(lane_ordinal=l,key_ordinal=ordinals[l][k])
        rows.append(r)
    views=[]
    for v in range(2):
        base,half,rest=(selected["b_"+n+"_v"+str(v)] for n in ("base","half","restore"))
        views.append(dict(view=v,light_rollback_pair_exact=base==rest,half_pair_exact=base==half,all_three_pair_exact=base==half==rest))
    exact=all(r["catalog_pair_exact"] for r in rows);same=all(v["all_three_pair_exact"] for v in views)
    return dict(status="OBSERVED_EXACT_INTENSITY_MODULE_IDENTITY" if exact and same else "INCONCLUSIVE",
        catalog_pairs=len(pairs),unique_target_markers=len(selected),catalog_exact_markers=sum(r["catalog_pair_exact"] for r in rows),
        unique_catalog_key_markers=sum(r["catalog_key_unique"] for r in rows),markers=rows,views=views,
        same_modules_across_intensities=exact and same,original_lighting_verified=False,game_runtime=False)

class Controls(unittest.TestCase):
    def test_stage(self):
        s=contrast.SOURCE.read_text();t=marked_player(s)
        self.assertIn('arm.name=="B"&&bg=="black"?marker:null',t)
        self.assertIn('new[]{"base","half","restore"}[k]',t)
        self.assertIn('stream.Length==80L*Size*Size*4',t)
        self.assertIn('File.Delete(marker)',t)
        with self.assertRaises(ValueError):marked_player(t)
    def test_targets(self):
        files={}
        for m in MARKERS:
            stem=m+"-0";files[stem+".json"]=json.dumps(dict(marker=m,schema=1,kind="draw_indexed",count=3,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main")).encode()
            files[stem+".vert.spv"]=b"v";files[stem+".frag.spv"]=b"f"
        q=targets(files,3,lambda *_:None);self.assertEqual(len(q),6)
        with self.assertRaises(ValueError):targets(files,4,lambda *_:None)
        del files[MARKERS[0]+"-0.vert.spv"]
        with self.assertRaises(ValueError):targets(files,3,lambda *_:None)
    def test_ambiguity_and_route_change(self):
        p=("v","f");q=("x","y")
        catalog={(0,("a",)):p,(0,("b",)):p,(1,()):q}
        selected={m:p for m in MARKERS}
        r=classify(selected,catalog,3);self.assertEqual(r["status"],"OBSERVED_EXACT_INTENSITY_MODULE_IDENTITY")
        self.assertEqual(r["unique_catalog_key_markers"],0)
        selected["b_half_v1"]=q
        r=classify(selected,catalog,3);self.assertEqual(r["status"],"INCONCLUSIVE")
        self.assertTrue(r["views"][0]["all_three_pair_exact"])
        self.assertFalse(r["views"][1]["half_pair_exact"])
        selected["b_half_v1"]=("unadmitted","pair")
        self.assertEqual(classify(selected,catalog,3)["catalog_exact_markers"],5)

if __name__=="__main__":unittest.main()
