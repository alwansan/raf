"""Source-free isolated draw window / exact layer-off parity contract.
No claim of engine route before actual candidate catalog and capture exist.
No shader bytes, coordinates, or private frames leave the runner.
"""
import argparse,collections,io,json,re,struct,subprocess,tarfile,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_fifth_shader_raster as raster
from tools.white_mesh_batch import wm01_fifth_route_evidence as routes
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import wm01_android_layer_canary as canary

need=raster.need;sha=raster.sha
ARMS={"A":"a0","B":"b0","A_rollback":"a1"}
FRAMES={"black_empty0":"e0","black_draw":"d","black_repeat":"r","black_empty1":"e1"}
MARKERS=tuple(f"{a}v{v}{f}" for a in ARMS.values() for v in range(2) for f in FRAMES.values())
MAX_TAR=64*1024*1024
FILE=re.compile(r"([a-z0-9]+)-([0-9]{1,3})\.(json|vert\.spv|frag\.spv)")
KINDS={"draw","draw_indexed","draw_indirect","draw_indexed_indirect"}

def history():
    raster.admitted_history()
    p=raster.load(Path("clients/WHITE_MESH/actual-48015820023.json"));q=p["observation"]
    need(p["conclusion"]=="success" and q["status"]=="AUTHORED_FIFTH_ROUTE_EVIDENCE_CONTROLS" and q["controls"]==5 and q["errors"]==q["failures"]==0)
    need(q["actual_draw_capture_observed"] is False)

def player_source():
    s=raster.player_source()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r('class Frame {public string label,sha256;public int bytes;}','class Frame {public string label,sha256,marker;public int bytes;public bool marker_renderer_enabled;}')
    r(' float[] boundsReference;',' float[] boundsReference;\n static string traceRoot;')
    r('static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){','static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,MeshRenderer mr,string marker=null){')
    r('     cam.Render();RenderTexture.active=rt;cpu.ReadPixels','     bool enabled=mr.enabled;string markerPath=marker==null?null:Path.Combine(traceRoot,"marker");\n     if(markerPath!=null){Need(!cam.enabled&&marker.Length<=16&&enabled==(label=="black_draw"||label=="black_repeat"));Atomic(markerPath,marker);}\n     cam.Render();RenderTexture.active=rt;cpu.ReadPixels')
    r('return new Frame{label=label,bytes=raw.Length,sha256=Hash(raw)};','return new Frame{label=label,bytes=raw.Length,sha256=Hash(raw),marker=marker,marker_renderer_enabled=enabled};')
    r('}finally{RenderTexture.active=before;}','}finally{RenderTexture.active=before;if(marker!=null){string path=Path.Combine(traceRoot,"marker");if(File.Exists(path))File.Delete(path);}}')
    r('       foreach(var bg in new[]{"black","white"}){','       string prefix=(arm.name=="A"?"a0":arm.name=="B"?"b0":"a1")+"v"+v;\n       foreach(var bg in new[]{"black","white"}){')
    for label,suffix in (("empty0","e0"),("draw","d"),("repeat","r"),("empty1","e1")):
        a='Capture(cam,rt,cpu,file,bg+"_'+label+'")'
        r(a,a[:-1]+',mr,bg=="black"?prefix+"'+suffix+'":null)')
    r('Need(!Directory.Exists(root));Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready")','Need(!Directory.Exists(root));Directory.CreateDirectory(root);traceRoot=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");Need(!Directory.Exists(traceRoot));Directory.CreateDirectory(traceRoot);Atomic(Path.Combine(root,"ready")')
    return s

def stage(out):
    history();raster.stage(out)
    (out/prior.PLAYER).write_text(player_source())
    subprocess.run(["bash","-n",str(out/prior.TRANSPORT)],check=True)
    print("WM01_FIFTH_ROUTE_WINDOW_STAGE=PASS source_free=true windows=24")

def markers(receipt):
    need([a["name"] for a in receipt["arms"]]==list(ARMS))
    seen=[]
    for a in receipt["arms"]:
        need([v["view"] for v in a["views"]]==[0,1])
        for v in a["views"]:
            need([f["label"] for f in v["frames"]]==list(raster.coverage.LABELS))
            for f in v["frames"]:
                label=f["label"];on=label.endswith("_draw") or label.endswith("_repeat")
                need(f["marker_renderer_enabled"] is on)
                m=f.get("marker")
                if label in FRAMES:
                    want=f'{ARMS[a["name"]]}v{v["view"]}{FRAMES[label]}';need(m==want);seen.append(m)
                else:need(m in ("",None))
    need(seen==list(MARKERS))
    return seen

def parity(off_receipt,on_receipt,off_raw,on_raw):
    # Both runs must be separately authenticated by same APK/input/transport.
    need(off_receipt==on_receipt and off_raw==on_raw)
    need(off_receipt["status"]=="OBSERVED" and off_receipt["phase"]=="complete" and off_receipt["graphics_multi_threaded"] is False and off_receipt["backend"]=="Vulkan")
    markers(off_receipt)
    rows=raster.measure(off_receipt["arms"],off_raw)
    return rows

def checked_marker_set(markers):
    need(type(markers) in (tuple,list) and 0<len(markers)<=96 and len(set(markers))==len(markers))
    need(all(type(m) is str and re.fullmatch(r"[a-z][a-z0-9]{0,15}",m) is not None for m in markers))
    return set(markers)

def read_tar(path,markers=MARKERS):
    allowed=checked_marker_set(markers)
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<MAX_TAR)
    out={};total=0
    with tarfile.open(path,mode="r:") as t:
        for m in t:
            n=m.name.removeprefix("./")
            if m.isdir() and n in ("","."):continue
            match=FILE.fullmatch(n)
            need(m.isfile() and not m.issym() and not m.islnk() and n not in out and (n=="capture-error" or match is not None and match[1] in allowed and 0<=int(match[2])<256))
            need(0<m.size<=2*1024**2);total+=m.size;need(total<MAX_TAR and len(out)<769)
            f=t.extractfile(m);need(f is not None);b=f.read(m.size+1);need(len(b)==m.size);out[n]=b
    return out

def unique_selected_entry(module,model,name):
    # A module hash is not a selected program identity if the module exposes
    # several entry points. SPIR-V validation alone only checks stage models
    # in the inherited validator, not the layer's recorded entry name.
    need(type(name) is str and 0<len(name)<=256 and "\0" not in name)
    need(len(module)>=20 and len(module)%4==0 and struct.unpack_from("<I",module)[0]==0x07230203)
    entries=[];i=5;n=len(module)//4
    while i<n:
        w=struct.unpack_from("<I",module,i*4)[0];wc=w>>16;op=w&65535
        need(wc>0 and i+wc<=n)
        if op==15:
            need(wc>=4)
            stage=struct.unpack_from("<I",module,(i+1)*4)[0]
            raw=module[(i+3)*4:(i+wc)*4];literal,sep,tail=raw.partition(b"\0")
            need(bool(sep) and bool(literal) and len(literal)<=256)
            padding=(-len(literal)-1)%4
            need(tail[:padding]==b"\0"*padding)
            entries.append((stage,literal.decode("utf-8","strict")))
        i+=wc
    need(entries==[(model,name)])

def trace_windows(files,validate=canary.validate,markers=MARKERS):
    allowed=checked_marker_set(markers)
    need("capture-error" not in files and len(files)<=768)
    windows={k:[] for k in markers};serials=set();consumed=set()
    for name,data in sorted(files.items()):
        m=FILE.fullmatch(name);need(m is not None and m[1] in allowed)
        if m[3]!="json":continue
        n=int(m[2]);need(0<=n<256 and n not in serials);serials.add(n);consumed.add(name)
        r=json.loads(data)
        need(r["schema"]==1 and r["marker"]==m[1] and r["kind"] in KINDS and type(r["count"]) is type(r["instances"]) is int and 0<=r["count"]<=2**32-1 and 0<=r["instances"]<=2**32-1 and type(r["complete"]) is type(r["dynamic_vertex"]) is bool)
        stem=name[:-5];pair=None
        if r["complete"]:
            need(not r["dynamic_vertex"] and r["vertex_entry"] and r["fragment_entry"])
            v=files[stem+".vert.spv"];f=files[stem+".frag.spv"];validate(v,0);validate(f,4)
            unique_selected_entry(v,0,r["vertex_entry"]);unique_selected_entry(f,4,r["fragment_entry"])
            pair=(sha(v),sha(f));consumed.update((stem+".vert.spv",stem+".frag.spv"))
        else:
            for ext in (".vert.spv",".frag.spv"):
                if stem+ext in files:consumed.add(stem+ext)
        # Keep full observed command/vertex layout as a comparison signature.
        sig=(r["kind"],r["count"],r["instances"],pair,r["dynamic_vertex"],json.dumps([r["bindings"],r["attributes"],r["bound"]],separators=(",",":"),sort_keys=True))
        windows[m[1]].append(sig)
    need(consumed==set(files) and serials==set(range(len(serials))))
    return windows

def isolate(windows,prefix,index_count):
    need(type(index_count) is int and index_count>0 and all(prefix+x in windows for x in FRAMES.values()))
    e0,d,r,e1=(collections.Counter(windows[prefix+x]) for x in FRAMES.values())
    observed=dict(empty0_draws=sum(e0.values()),empty1_draws=sum(e1.values()),draw_window_draws=sum(d.values()),repeat_window_draws=sum(r.values()),empty_windows_equal=e0==e1,draw_repeat_commands_equal=d==r)
    # Unresolved background records could conceal a changed shader/command;
    # matching partial signatures is not proof that the background is stable.
    if any(s[3] is None or s[4] for c in (e0,d,r,e1) for s in c):
        return dict(observed,status="WINDOW_CONTAINS_UNRESOLVED_COMMANDS"),None
    if e0!=e1 or d!=r:return dict(observed,status="WINDOW_COMMANDS_UNSTABLE"),None
    if e0-d:return dict(observed,status="EMPTY_COMMANDS_NOT_PRESERVED"),None
    extra=d-e0;observed["added_draws"]=sum(extra.values())
    if sum(extra.values())!=1:return dict(observed,status="NO_UNIQUE_ADDED_DRAW"),None
    s=next(iter(extra))
    if s[0]!="draw_indexed" or s[1]!=index_count or s[2]!=1 or s[3] is None or s[4]:
        return dict(observed,status="ADDED_DRAW_NOT_EXACT_INDEXED_TARGET"),None
    return dict(observed,status="ISOLATED_INDEXED_DRAW_PAIR"),s[3]

def classify(windows,index_count,specs,reverse,saved):
    need(set(windows)==set(MARKERS))
    rows=[]
    for v in range(2):
        a0,b,a1=[isolate(windows,f"{a}v{v}",index_count) for a in ARMS.values()]
        q=dict(view=v,baseline=a0[0],candidate=b[0],rollback=a1[0],baseline_rollback_pair_exact=a0[1] is not None and a0[1]==a1[1])
        q["candidate_pair_observed"]=b[1] is not None
        if b[1] is not None:
            q["candidate_route"]=routes.classify_pair(b[1],specs,reverse,saved)
        q["full_aba_pair_evidence"]=q["baseline_rollback_pair_exact"] and b[1] is not None
        rows.append(q)
    return rows

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";stage(p);s=(p/prior.PLAYER).read_text()
            self.assertIn('wm01-layer-capture',s);self.assertIn('prefix+"e0"',s);self.assertIn('prefix+"r"',s);self.assertIn("marker_renderer_enabled=enabled",s)
    def fixture(self):
        arms,raw=raster.Controls().fixture()
        for a in arms:
            for v in a["views"]:
                for f in v["frames"]:
                    l=f["label"];f["marker_renderer_enabled"]=l.endswith("_draw") or l.endswith("_repeat")
                    f["marker"]=f'{ARMS[a["name"]]}v{v["view"]}{FRAMES[l]}' if l in FRAMES else None
        return dict(arms=arms,status="OBSERVED",phase="complete",backend="Vulkan",graphics_multi_threaded=False),raw
    def test_parity_and_window_identity(self):
        r,b=self.fixture();self.assertEqual(markers(r),list(MARKERS));self.assertEqual(len(parity(r,r,b,b)),2)
        with self.assertRaises(ValueError):parity(r,r,b,b[:-1]+b"\0")
        r["arms"][1]["views"][0]["frames"][0]["marker_renderer_enabled"]=True
        with self.assertRaises(ValueError):markers(r)
    def test_isolate_with_background_commands(self):
        bg=("draw",3,1,("g","h"),False,"[]");target=("draw_indexed",12,1,("v","f"),False,"[]")
        w={"b0v0e0":[bg],"b0v0e1":[bg],"b0v0d":[bg,target],"b0v0r":[target,bg]}
        q,p=isolate(w,"b0v0",12);self.assertEqual(q["status"],"ISOLATED_INDEXED_DRAW_PAIR");self.assertEqual(p,("v","f"))
        w["b0v0d"].append(target);w["b0v0r"].append(target)
        self.assertEqual(isolate(w,"b0v0",12)[0]["status"],"NO_UNIQUE_ADDED_DRAW")
        w["b0v0r"].pop();self.assertEqual(isolate(w,"b0v0",12)[0]["status"],"WINDOW_COMMANDS_UNSTABLE")
    @staticmethod
    def fake_module(model,*names):
        # Parser-only fixture; real modules must separately pass spirv-val.
        b=struct.pack("<5I",0x07230203,0x00010000,0,16,0)
        for i,name in enumerate(names,1):
            n=name.encode()+b"\0";n+=b"\0"*((-len(n))%4)
            b+=struct.pack("<3I",((3+len(n)//4)<<16)|15,model,i)+n
        return b
    def test_entry_identity_and_multiple_entries(self):
        unique_selected_entry(self.fake_module(0,"main"),0,"main")
        for b,m,n in ((self.fake_module(0,"main"),0,"wrong"),(self.fake_module(4,"main"),0,"main"),(self.fake_module(0,"main","other"),0,"main"),(self.fake_module(0,"main")[:-4],0,"main")):
            with self.assertRaises(ValueError):unique_selected_entry(b,m,n)
    def test_unresolved_background_rejected(self):
        bg=("draw",3,1,None,False,"[]");target=("draw_indexed",12,1,("v","f"),False,"[]")
        w={"b0v0e0":[bg],"b0v0e1":[bg],"b0v0d":[bg,target],"b0v0r":[bg,target]}
        q,p=isolate(w,"b0v0",12);self.assertEqual(q["status"],"WINDOW_CONTAINS_UNRESOLVED_COMMANDS");self.assertIsNone(p)
    def test_trace_complete_and_serial_gap(self):
        f={}
        for i,m in enumerate(("b0v0d","b0v0r")):
            stem=m+"-"+str(i);f[stem+".json"]=json.dumps(dict(schema=1,marker=m,kind="draw_indexed",count=12,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main",bindings=[],attributes=[],bound=[])).encode();f[stem+".vert.spv"]=self.fake_module(0,"main");f[stem+".frag.spv"]=self.fake_module(4,"main")
        w=trace_windows(f,lambda *_:None);self.assertEqual(isolate(w,"b0v0",12)[0]["status"],"ISOLATED_INDEXED_DRAW_PAIR")
        wrong=json.loads(f["b0v0d-0.json"]);wrong["vertex_entry"]="other"
        with self.assertRaises(ValueError):trace_windows(dict(f,**{"b0v0d-0.json":json.dumps(wrong).encode()}),lambda *_:None)
        f.pop("b0v0d-0.json")
        with self.assertRaises(ValueError):trace_windows(f,lambda *_:None)
    def test_custom_marker_namespace(self):
        f={}
        for i,m in enumerate(("b2v0d","b2v0r")):
            stem=m+"-"+str(i);f[stem+".json"]=json.dumps(dict(schema=1,marker=m,kind="draw_indexed",count=12,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main",bindings=[],attributes=[],bound=[])).encode();f[stem+".vert.spv"]=self.fake_module(0,"main");f[stem+".frag.spv"]=self.fake_module(4,"main")
        ms=("b2v0e0","b2v0d","b2v0r","b2v0e1")
        self.assertEqual(isolate(trace_windows(f,lambda *_:None,markers=ms),"b2v0",12)[0]["status"],"ISOLATED_INDEXED_DRAW_PAIR")
        with self.assertRaises(ValueError):trace_windows(f,lambda *_:None)
        for bad in (("bad/marker",),("a","a")):
            with self.assertRaises(ValueError):trace_windows({},lambda *_:None,markers=bad)
    def test_tar_no_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"t.tar"
            with tarfile.open(p,"w") as t:
                x=tarfile.TarInfo("../bad");x.size=1;t.addfile(x,io.BytesIO(b"x"))
            with self.assertRaises(ValueError):read_tar(p)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    o=dict(status="AUTHORED_FIFTH_ISOLATED_DRAW_WINDOW_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),expected_marker_windows=24,actual_player_build=False,actual_guest=False,actual_layer_capture=False,actual_engine_selected_route_verified=False,original_payload_exported=False,game_runtime=False,XAPK=False)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_ROUTE_WINDOW_CONTROLS "+json.dumps(o,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
