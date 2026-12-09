"""Source-free WM02 runtime route-window evidence contract.

A marked diagnostic camera render is not itself an original game render.
Do not choose a desired module pair from multiple same-count indexed draws.
The layer-off and layer-on runs must have identical same-run input and frame
bytes before a route can be attributed. Raw shader modules stay private.
"""
import json,re,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_guest_raster_contract as bridge
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from tools.white_mesh_batch import wm01_integrated_route_capture as previous
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
from tools.white_mesh_batch import wm01_android_layer_canary as capture
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage

need=guest.need;sha=guest.sha
MARKERS=("a0","b0","a1")
NAMES=bridge.NAMES
HASH=re.compile(r"[0-9a-f]{64}")

def history():
    guest.history();previous.history();routes.history()

def player_source(*,view_index=0):
    need(type(view_index) is int and view_index in (0,1))
    s=bridge.player_source()
    def r(a,b):
        nonlocal s
        s=prior.replace(s,a,b)
    r(' [Serializable] class Arm {',' [Serializable] class Arm {\n   public string route_marker,route_frame_sha256;public int route_windows;public bool route_target_only,route_marker_removed;')
    r('static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){',
      'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,string markerPath=null,string marker=null){')
    r('     cam.Render();RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,Size,Size),0,0,false);cpu.Apply(false,false);',
      '''     if(marker!=null){Need(markerPath!=null);Atomic(markerPath,marker);}
     try{cam.Render();}finally{if(marker!=null){Need(File.Exists(markerPath));File.Delete(markerPath);Need(!File.Exists(markerPath));}}
     RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,Size,Size),0,0,false);cpu.Apply(false,false);''')
    r('void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file){',
      'void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file,string markerPath){')
    r('         mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw"));view.frames.Add(Capture(cam,rt,cpu,file,bg+"_repeat"));',
      '''         mr.enabled=true;
         if(v==0&&bg=="black"){
           arm.route_marker=arm.name=="A"?"a0":arm.name=="B"?"b0":"a1";
           // The only active camera is this disabled camera's explicit Render.
           // Verify no other enabled renderer on the target layer in any
           // loaded scene, including inactive objects and the bootstrap scene.
           var visible=Enumerable.Range(0,SceneManager.sceneCount).Select(SceneManager.GetSceneAt)
             .SelectMany(sc=>sc.GetRootGameObjects()).SelectMany(g=>g.GetComponentsInChildren<Renderer>(true))
             .Where(z=>z.enabled&&z.gameObject.activeInHierarchy&&z.gameObject.layer==q.layer).ToArray();
           arm.route_target_only=visible.Length==1&&visible[0]==mr&&cam.enabled==false&&cam.clearFlags==CameraClearFlags.SolidColor;
           Need(arm.route_target_only&&arm.route_windows==0&&!File.Exists(markerPath));
           var draw=Capture(cam,rt,cpu,file,bg+"_draw",markerPath,arm.route_marker);
           arm.route_windows++;arm.route_marker_removed=!File.Exists(markerPath);
           arm.route_frame_sha256=draw.sha256;Need(arm.route_marker_removed);
           view.frames.Add(draw);
         }else view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw"));
         view.frames.Add(Capture(cam,rt,cpu,file,bg+"_repeat"));''')
    r('Need(arm.bindings_stable);','Need(arm.bindings_stable&&arm.route_windows==1&&arm.route_target_only&&arm.route_marker_removed);')
    r('Input q=null;Scene boot=SceneManager.GetActiveScene();FileStream stream=null;',
      'Input q=null;Scene boot=SceneManager.GetActiveScene();FileStream stream=null;string markerPath=null;')
    r('     r.phase="input";Need(new FileInfo(inputPath).Length>0',
      '''     string traceDir=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");
     Need(!Directory.Exists(traceDir));Directory.CreateDirectory(traceDir);markerPath=Path.Combine(traceDir,"marker");
     r.phase="input";Need(new FileInfo(inputPath).Length>0''')
    r('Observe(scene,q,x,a,stream);ok=true;','Observe(scene,q,x,a,stream,markerPath);ok=true;')
    if view_index==1:r('if(v==0&&bg=="black"){','if(v==1&&bg=="black"){')
    return s

def window_receipt(r,packet,*,view_index=0):
    need(type(view_index) is int and view_index in (0,1))
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["run_id"]==packet["run_id"])
    need(r["backend"]=="Vulkan" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False)
    need(r["device_family"]=="lavapipe" and r["all_bundles_unloaded"] is True)
    out=[]
    for marker,n,x,p in zip(MARKERS,NAMES,r["arms"],packet["arms"],strict=True):
        guest.check_arm(x,p,packet["depth"],batch=packet["case_index"]!=0);need(x["name"]==n and x["route_marker"]==marker)
        need(x["route_windows"]==1 and x["route_target_only"] is x["route_marker_removed"] is True)
        frames=x["views"][view_index]["frames"];need(x["views"][view_index]["view"]==view_index and frames[1]["label"]=="black_draw")
        h=x["route_frame_sha256"];need(type(h) is str and HASH.fullmatch(h) and h==frames[1]["sha256"])
        out.append(h)
    return out

def collect(files,index_count,validate=capture.validate):
    need(type(index_count) is int and 0<index_count<=6000000 and "capture-error" not in files)
    expected=set();rows={m:[] for m in MARKERS};total=0
    for name,raw in sorted(files.items()):
        if not name.endswith(".json"):continue
        stem=name[:-5];r=json.loads(raw);m=r["marker"]
        need(m in rows and re.fullmatch(re.escape(m)+r"-[0-9]{1,3}",stem) and r["schema"]==1)
        need(type(r["count"]) is int and type(r["instances"]) is int and r["count"]>0 and r["instances"]>0)
        expected.add(name);total+=1
        for ext in ("vert.spv","frag.spv"):
            if stem+"."+ext in files:expected.add(stem+"."+ext)
        if r["kind"]!="draw_indexed" or r["count"]!=index_count or r["instances"]!=1:continue
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v,f=files[stem+".vert.spv"],files[stem+".frag.spv"];validate(v,0);validate(f,4)
        rows[m].append((sha(v),sha(f)))
    need(set(files)==expected and total<=256)
    return rows,total

def attribute(rows,total,packet,ref,actual,saved,source_registry):
    s,rev=routes.compare_catalogs(packet,ref,actual)
    counts=[len(rows[m]) for m in MARKERS]
    out=dict(marker_draw_counts=counts,total_observed_draws=total,all_markers_single_target_draw=counts==[1,1,1],
        actual_candidate_pair_observed=False,candidate_catalog_pair_matched=False,original_engine_selection_verified=False)
    if counts!=[1,1,1]:return out
    a,b,c=(rows[m][0] for m in MARKERS)
    out.update(a_rollback_module_pair_exact=a==c,candidate_pair_distinct=b!=a,actual_candidate_pair_observed=True)
    q=routes.classify(b,s,rev,saved,source_registry);out["candidate_route"]=q
    out["candidate_catalog_pair_matched"]=q["catalog_pair_matched"] and a==c and b!=a
    return out

def compare_raster(packet,baseline,observed,a_raw,b_raw,input_digest,*,view_index=0):
    need(type(input_digest) is str and HASH.fullmatch(input_digest))
    need(baseline["input_sha256"]==observed["input_sha256"]==input_digest)
    a=window_receipt(baseline,packet,view_index=view_index);b=window_receipt(observed,packet,view_index=view_index)
    coverage.measure(baseline["arms"],a_raw);coverage.measure(observed["arms"],b_raw)
    need(a==b and a_raw==b_raw)
    return dict(layer_off_on_frames_exact=True,exact_frames=48,marker_frame_digests_exact=True,isolated_target_windows=3)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_generated_player(self):
        s=player_source();self.assertIn('arm.route_windows++',s);self.assertIn('visible.Length==1&&visible[0]==mr',s)
        self.assertIn('try{cam.Render();}finally{if(marker!=null)',s)
        self.assertIn('v==0&&bg=="black"',s);self.assertIn('stream.Length==48L*Size*Size*4',s)
    def fixture(self):
        p,c,registry=routes.Controls().fixture()
        return p,c,registry
    def test_global_pair_and_multi_draw(self):
        p,c,registry=self.fixture();a=("f"*64,"e"*64);b=c[(0,())]
        rows={"a0":[a],"b0":[b],"a1":[a]}
        q=attribute(rows,3,p,c,c,set(),registry)
        self.assertTrue(q["candidate_catalog_pair_matched"]);self.assertTrue(q["candidate_route"]["unique_projected_key"])
        self.assertFalse(q["candidate_route"]["original_engine_selection_verified"])
        rows["b0"].append(b);q=attribute(rows,4,p,c,c,set(),registry)
        self.assertFalse(q["all_markers_single_target_draw"]);self.assertFalse(q["actual_candidate_pair_observed"])
    def test_rollback_mismatch(self):
        p,c,registry=self.fixture();rows={"a0":[("f"*64,"e"*64)],"b0":[c[(0,())]],"a1":[("d"*64,"e"*64)]}
        self.assertFalse(attribute(rows,3,p,c,c,set(),registry)["candidate_catalog_pair_matched"])
    def test_capture_file_closure(self):
        files={}
        for i,m in enumerate(MARKERS):
            stem=m+"-"+str(i);files[stem+".json"]=json.dumps(dict(schema=1,marker=m,kind="draw_indexed",count=12,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main")).encode()
            files[stem+".vert.spv"]=b"v";files[stem+".frag.spv"]=b"b" if m=="b0" else b"a"
        rows,total=collect(files,12,lambda *_:None);self.assertEqual(total,3);self.assertEqual([len(rows[m]) for m in MARKERS],[1,1,1])
        with self.assertRaises(ValueError):collect(dict(files,**{"unpaired.vert.spv":b"v"}),12,lambda *_:None)
        with self.assertRaises(ValueError):collect(dict(files,**{"capture-error":b"bad"}),12,lambda *_:None)

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_GUEST_ROUTE_WINDOWS_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),
        actual_route_capture=False,actual_guest_draw=False,original_engine_selection_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_GUEST_ROUTE_WINDOWS_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
