"""Actual Android-target Unity import of the admitted same-export ASTC scenes.

Keep engine shader redirect fixed. Build per-case streamed scene bundles in
A/B/A plus named material controls from the same project and arm. Compare
binary scene links to same-arm texture payloads independently. Never publish
private payload or claim original shader body / Android player execution.
"""
import argparse,hashlib,json,shutil,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_scene_join as join
from tools.white_mesh_batch import wm01_astc_material_import as mat
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs,uv_bits
from tools.white_mesh_batch.d_android_native_bundle import numeric_values
from tools.gt_top_original_renderer import probe as graph
from scripts import gt_verify_original_mesh_export as geo
need=join.need;load=join.load;sha=join.sha
ROOT=Path("wm01-astc-scene-import-private")
BASE=Path("tools/white_mesh_batch/Wm01AstcMaterialImport.cs")
NAMES=mat.NAMES

def history():
    join.history()
    a=load(Path("clients/WHITE_MESH/actual-47968514552.json"));q=a["observation"];s=a["source_stage"]
    need(a["run_id"]==47968514552 and a["job_id"]==147148324577 and a["head_sha"]=="8402a2dd684bd20676404ea811f5157c2ad7b64f" and a["conclusion"]=="success" and a["authored_controls"]==44)
    need(q["status"]=="PREPARED_SAME_EXPORT_ASTC_REDUCED_SCENE_ABA" and q["scene_graphs_exact"]==4 and q["mesh_geometry_fields_exact"]==40 and q["source_texture_top_exact"]==13 and q["scene_documents"]==80 and q["private_files"]==58)
    need(q["private_source_rehashed"] and s["source_world_within_tolerance"]==4 and s["local_vectors_exact"]==[16,23,25,26] and s["local_vectors_expected"]==[21,27,30,30])
    need(q["unity_scene_import"] is q["game_runtime"] is q["original_shader_body_restored_here"] is False)

def chain_spec(chain):
    # JSON sort_keys changes the quaternion mapping order. Never use values().
    return [dict(position=[v["m_LocalPosition"][k] for k in ("x","y","z")],rotation=[v["m_LocalRotation"][k] for k in ("x","y","z","w")],scale=[v["m_LocalScale"][k] for k in ("x","y","z")]) for active,v in chain if active is True]

def packet(a):
    history()
    q=load(a.join);need(q["status"]=="PREPARED_SAME_EXPORT_ASTC_REDUCED_SCENE_ABA" and q["private_files"]==58 and q["private_source_rehashed"])
    s=load(join.ROOT/"scene-plan.json");m=load(mat.ROOT/"input.json");p=load(join.tx.ROOT/"plan.json");join.packet_join(s,m,p,a.run_id)
    files={x["path"]:x["sha256"] for x in m["files"]};need(len(files)==42 and len(s["files"])==16 and not set(files)&set(s["files"]))
    need(not ROOT.exists());ROOT.mkdir(mode=0o700);payload=ROOT/"payload";payload.mkdir(mode=0o700)
    for source,items in ((mat.ROOT,files),(join.ROOT,s["files"])):
        for rel,h in items.items():
            src=join.tx.transfer.path(source/"payload",rel);dst=join.tx.transfer.path(payload,rel)
            need(not dst.exists() and sha(src.read_bytes())==h);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);need(sha(dst.read_bytes())==h)
    files.update(s["files"])
    cases=[]
    for i,(r,t) in enumerate(zip(s["rows"],m["materials"],strict=True)):
        for arm in ("a","b"):
            f=mat.ROOT/f"case{i}-{arm}.mat";need(sha(f.read_bytes())==t[arm+"_sha256"]);shutil.copyfile(f,ROOT/f.name)
        d=geo.export_geometry(payload/r["mesh"],r["mesh_file_id"]);need(len(d)==10 and d["vertex_count"]>0 and len(d["submesh_ranges"])==1 and d["submesh_ranges"][0][1]>0)
        chain=chain_spec(r["exported_chain"])
        need(len(chain)==r["depth"]==join.DEPTHS[i])
        world=join.hier.draw.world([(True,"",v) for _,v in r["exported_chain"]])
        cases.append(dict(case_index=i,scene=r["scene"],scene_guid=r["scene_guid"],renderer_id=r["renderer_id"],filter_id=r["filter_id"],go_id=r["go_id"],layer=r["layer"],chain=chain,world=world,mesh=dict(path=r["mesh"],guid=r["mesh_guid"],file_id=r["mesh_file_id"]),vertex_count=d["vertex_count"],index_count=d["submesh_ranges"][0][1]))
    m.update(files=[dict(path=k,sha256=h) for k,h in sorted(files.items())],scenes=cases)
    (ROOT/"input.json").write_text(json.dumps(m,sort_keys=True)+"\n")
    return dict(status="PREPARED_ASTC_REDUCED_SCENE_IMPORT_ABA",private_files=58,scenes=4,original_materials=4,native_assets=4,original_scene_documents=80)

def editor_source():
    raw=BASE.read_bytes();need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="c8d8de6946e67ef8cb464c67efb8252b64369882")
    s=raw.decode()
    def replace(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    replace("using UnityEditor;","using UnityEditor;\nusing UnityEditor.SceneManagement;\nusing UnityEngine.SceneManagement;")
    replace("public static class Wm01AstcMaterialImport","public static class Wm01AstcSceneImport")
    replace("public MaterialRow[] materials;}","public MaterialRow[] materials;public SceneRow[] scenes;}")
    replace(" [Serializable] public class Arm {",''' [Serializable] public class Trs {public float[] position,rotation,scale;}
 [Serializable] public class SceneRow {public int case_index,layer,vertex_count,index_count;public string scene,scene_guid;public long renderer_id,filter_id,go_id;public AssetRow mesh;public Trs[] chain;public double[] world;}
 [Serializable] public class SceneObs {public string phase="entry";public int case_index,hierarchy_depth,local_vectors_exact,slots_exact,dependency_paths,unexpected_dependencies;public bool scene_loaded,anchors_exact,mesh_exact,geometry_counts_exact,world_exact,active_layer_exact,material_exact,bump_exact,built;public string bundle_sha256;public long bundle_bytes;}
 [Serializable] public class Arm {public List<SceneObs> scenes=new List<SceneObs>();''')
    replace('p.files.Length==42&&p.files.Select(x=>x.path).Distinct().Count()==42','p.files.Length==58&&p.files.Select(x=>x.path).Distinct().Count()==58&&p.scenes.Length==4')
    replace('Path.Combine(project,"../wm01-astc-material-private")','Path.Combine(project,"../wm01-astc-scene-import-private")')
    replace('r.private_guard=true;','r.private_guard=true;PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{UnityEngine.Rendering.GraphicsDeviceType.Vulkan});Need(PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{UnityEngine.Rendering.GraphicsDeviceType.Vulkan}));')
    replace('r.shader_names=names.ToArray();','r.shader_names=names.ToArray();\n   foreach(var q in p.scenes)ObserveScene(p,q,root,project,r,b);')
    replace(' public static void Run(){', ''' static bool V3(Vector3 v,float[] a){return a!=null&&a.Length==3&&Same(v.x,a[0])&&Same(v.y,a[1])&&Same(v.z,a[2]);}
 static bool Q4(Quaternion v,float[] a){return a!=null&&a.Length==4&&Same(v.x,a[0])&&Same(v.y,a[1])&&Same(v.z,a[2])&&Same(v.w,a[3]);}
 static void ObserveScene(Input p,SceneRow q,string root,string project,Arm arm,bool b){
   var z=new SceneObs{case_index=q.case_index};arm.scenes.Add(z);
   Need(q.case_index==arm.scenes.Count-1&&q.chain.Length>0&&q.world.Length==16);
   var row=p.materials[q.case_index];var slots=b?row.b_slots:row.a_slots;
   z.phase="scene_open";var s=EditorSceneManager.OpenScene(q.scene,OpenSceneMode.Single);
   z.scene_loaded=s.IsValid()&&s.isLoaded;Need(z.scene_loaded);
   try{
     var rr=s.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
     var ff=s.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<MeshFilter>(true)).ToArray();
     Need(rr.Length==1&&ff.Length==1&&s.GetRootGameObjects().Length==1);
     var mr=rr[0];var mf=ff[0];Need(mr.gameObject==mf.gameObject);
     z.phase="anchors";var ri=GlobalObjectId.GetGlobalObjectIdSlow(mr);var fi=GlobalObjectId.GetGlobalObjectIdSlow(mf);var gi=GlobalObjectId.GetGlobalObjectIdSlow(mr.gameObject);
     z.anchors_exact=unchecked((long)ri.targetObjectId)==q.renderer_id&&unchecked((long)fi.targetObjectId)==q.filter_id&&unchecked((long)gi.targetObjectId)==q.go_id&&ri.assetGUID.ToString()==q.scene_guid&&fi.assetGUID.ToString()==q.scene_guid&&gi.assetGUID.ToString()==q.scene_guid&&AssetDatabase.AssetPathToGUID(q.scene)==q.scene_guid;Need(z.anchors_exact);
     z.phase="mesh";var mesh=mf.sharedMesh;z.mesh_exact=mesh!=null&&Identity(mesh,q.mesh.guid,q.mesh.file_id);Need(z.mesh_exact);
     z.geometry_counts_exact=mesh.vertexCount==q.vertex_count&&mesh.subMeshCount==1&&mesh.GetIndexCount(0)==q.index_count;Need(z.geometry_counts_exact);
     z.active_layer_exact=mr.enabled&&mr.gameObject.activeInHierarchy&&mr.gameObject.layer==q.layer;Need(z.active_layer_exact);
     z.phase="hierarchy";for(Transform t=mr.transform;t!=null;t=t.parent){int k=z.hierarchy_depth++;Need(k<q.chain.Length);var a=q.chain[k];if(V3(t.localPosition,a.position))z.local_vectors_exact++;if(Q4(t.localRotation,a.rotation))z.local_vectors_exact++;if(V3(t.localScale,a.scale))z.local_vectors_exact++;}
     Need(z.hierarchy_depth==q.chain.Length);var world=mr.localToWorldMatrix;z.world_exact=true;
     for(int k=0;k<16;k++){double x=world[k/4,k%4],y=q.world[k];if(Double.IsNaN(x)||Double.IsInfinity(x)||Math.Abs(x-y)>Math.Max(1e-5,1e-6*Math.Max(Math.Abs(x),Math.Abs(y))))z.world_exact=false;}
     Need(z.world_exact);
     z.phase="material";var mats=mr.sharedMaterials;Need(mats.Length==1);var m=mats[0];var so=new SerializedObject(m);var shader=so.FindProperty("m_Shader");
     z.material_exact=Identity(m,row.guid,row.file_id)&&m.shader!=null&&shader!=null&&shader.objectReferenceValue==m.shader&&Identity(m.shader,row.shader_guid,row.shader_file_id)&&Keywords(so).SequenceEqual(row.keywords);Need(z.material_exact);
     z.slots_exact=Slots(m,slots);Need(z.slots_exact==9);
     var bump=slots.Single(v=>v.name=="_BumpMap");z.bump_exact=m.HasProperty("_BumpMap")&&Identity(m.GetTexture("_BumpMap"),bump.guid,bump.file_id);Need(z.bump_exact);
   }finally{EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);}
   z.phase="dependencies";var targets=p.textures.Concat(p.materials.Select(x=>(AssetRow)x.normal)).ToDictionary(x=>x.guid);
   var known=new HashSet<string>(new[]{q.scene,q.mesh.path,row.path}.Concat(slots.Where(x=>x.file_id!=0).Select(x=>targets[x.guid].path)),StringComparer.Ordinal);
   var deps=AssetDatabase.GetDependencies(q.scene,true);z.dependency_paths=deps.Length;
   z.unexpected_dependencies=deps.Count(x=>!known.Contains(x)&&x!="Resources/unity_builtin_extra"&&x!="Library/unity default resources");
   Need(z.unexpected_dependencies==0&&known.All(x=>deps.Contains(x)));
   z.phase="bundle";string dir=Path.Combine(root,"scene-bundles","case"+q.case_index,arm.name);Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
   const string bundle="wm01-astc-scene";
   var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=new[]{q.scene}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
   string file=Path.Combine(dir,bundle);Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{bundle})&&manifest.GetAllDependencies(bundle).Length==0&&File.Exists(file));
   z.bundle_bytes=new FileInfo(file).Length;Need(z.bundle_bytes>0&&z.bundle_bytes<=256L*1024*1024);z.bundle_sha256=Sha(file);z.built=true;Need(Tracked(p,project,b));z.phase="complete";
 }
 public static void Run(){''')
    return s

def stage(a,o):
    s=editor_source();o.update(packet(a));need(a.editor.parent.is_dir() and not a.editor.exists());a.editor.write_text(s)

def scene_binary(p,q,m,arm,record,control):
    import UnityPy
    path=ROOT/"scene-bundles"/f"case{q['case_index']}"/arm["name"]/"wm01-astc-scene";raw=path.read_bytes()
    need(0<len(raw)==record["bundle_bytes"]<=256*1024**2 and sha(raw)==record["bundle_sha256"])
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=5000);r=binary.Resolver(objects)
    owners=[x for x in objects if x.type.name=="AssetBundle"];need(owners)
    names=[]
    for owner in owners:
        for e in owner.read_typetree().get("m_Container",[]):
            names.append(e[0] if isinstance(e,(list,tuple)) else e.get("first",e.get("m_First")))
    need(any(isinstance(x,str) and x.casefold()==q["scene"].casefold() for x in names))
    rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(rr)==len(ff)==1)
    mr,mf=rr[0],ff[0];rd,fd=mr.read_typetree(),mf.read_typetree()
    need(rd["m_Enabled"] in (1,True) and binary.objkey(r.ptr(mr,rd["m_GameObject"],"GameObject"))==binary.objkey(r.ptr(mf,fd["m_GameObject"],"GameObject")))
    chain,same=binary.hierarchy_check(r,mr,rd,q)
    mesh=r.ptr(mf,fd["m_Mesh"],"Mesh");g=binary.mesh_geometry(mesh)
    need(g["vertex_count"]==q["vertex_count"] and len(g["submesh_ranges"])==1 and g["submesh_ranges"][0][1]==q["index_count"])
    expected=geo.export_geometry(ROOT/"payload"/q["mesh"]["path"],q["mesh"]["file_id"]);diff,_=geo.compare_geometry(expected,g)
    need(len(rd["m_Materials"])==1);o=r.ptr(mr,rd["m_Materials"][0],"Material");t=o.read_typetree()
    sh=r.ptr(o,t["m_Shader"],"Shader",engine=True);need(sh is not None)
    sk=sh if isinstance(sh,tuple) else ("packaged_shader",binary.shader_name(sh))
    sig,shaders,_=control;need(sk==shaders[q["case_index"]])
    _,doc=mat.selective.material_body((ROOT/f"case{q['case_index']}-a.mat").read_bytes())
    nv=numeric_values(t,exported=False);need(nv==numeric_values(doc,exported=True) and sorted(graph.keywords(t))==m["keywords"])
    slots=bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);wanted={x["name"]:x for x in m["b_slots" if arm["name"]=="B" else "a_slots"]};need(set(slots)==set(wanted) and len(slots)==9)
    seen={};native=False
    for k,(pp,uv) in slots.items():
        x=wanted[k];need(uv_bits(uv)==uv_bits(x["scale"]+x["offset"]))
        tex=r.ptr(o,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
        if not x["file_id"]:need(tex is None);continue
        key=binary.objkey(tex);need(key not in seen or seen[key]==x["guid"]);seen[key]=x["guid"]
        need(binary.texture_sig(tex)==sig[x["guid"]])
        if x["guid"]==m["normal"]["guid"]:
            tree=tex.read_typetree(check_read=False);need(tree["m_ColorSpace"]==0 and join.tx.native.base.source_sampler(tree)==m["normal"]["sampler"]);native=True
    need(len(seen)==sum(x["file_id"]!=0 for x in wanted.values()) and native==(arm["name"]=="B"))
    return dict(mesh=g,chain=chain,shader=sk,geometry_fields_exact=10-len(diff),local_vectors_exact=same,native_bound=native)

def verify(a,o):
    history();p=load(ROOT/"input.json");r=load(ROOT/"receipt.json");o.update(editor_status=r["status"],editor_phase=r["phase"],editor_arms=len(r["arms"]),editor_failure_category=r.get("failure_category",""),editor_scene_rows=[len(x.get("scenes",[])) for x in r["arms"]])
    last=[z for x in r["arms"] for z in x.get("scenes",[])]
    if last:o.update(editor_last_case=last[-1]["case_index"],editor_scene_phase=last[-1]["phase"] if last[-1]["phase"] in ("entry","scene_open","anchors","mesh","hierarchy","material","dependencies","bundle","complete") else "unknown")
    need(load(a.join)["status"]=="PREPARED_SAME_EXPORT_ASTC_REDUCED_SCENE_ABA" and p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["android_target"] is r["private_guard"] is r["rollback_bytes_exact"] is True and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text().strip())==0)
    need([x["name"] for x in r["arms"]]==list(NAMES) and len(p["files"])==58)
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    observations=[];controls=[]
    for arm in r["arms"]:
        o["phase"]="material_control_"+arm["name"]
        old=mat.ROOT;mat.ROOT=ROOT
        try:control=mat.material_bundle(p,arm)
        finally:mat.ROOT=old
        controls.append(control)
        need(arm["runtime_bump_exact"]==arm["runtime_bump_exposed"]==4 and arm["slots_exact"]==36 and arm["native_exact"]==4 and arm["tracked_before"] and arm["tracked_after"])
        need(len(arm["scenes"])==4)
        for i,(q,m,z) in enumerate(zip(p["scenes"],p["materials"],arm["scenes"],strict=True)):
            o.update(phase="binary_scene_"+arm["name"],case_index=i)
            need(q["case_index"]==m["case_index"]==z["case_index"]==i and z["hierarchy_depth"]==len(q["chain"]) and z["slots_exact"]==9 and z["unexpected_dependencies"]==0 and z["phase"]=="complete")
            need(all(z[k] is True for k in ("scene_loaded","anchors_exact","mesh_exact","geometry_counts_exact","world_exact","active_layer_exact","material_exact","bump_exact","built")))
            observations.append(scene_binary(p,q,m,arm,z,control))
    need(controls[0]==controls[1]==controls[2] and len(observations)==12)
    for i in range(4):
        rows=observations[i::4];need(len(rows)==3 and all(x["mesh"]==rows[0]["mesh"] and x["chain"]==rows[0]["chain"] and x["shader"]==rows[0]["shader"] for x in rows) and [x["native_bound"] for x in rows]==[False,True,False])
    o.update(status="OBSERVED_SAME_EXPORT_ASTC_SCENE_IMPORT_ANDROID_BUNDLE_ABA",phase="complete",actual_scene_imports=12,actual_scene_bundle_slots_exact=108,actual_scene_native_bump_bindings=4,scene_bundles=12,material_control_bundles=3,binary_mesh_and_chain_aba_exact=True,source_export_geometry_field_matches=[x["geometry_fields_exact"] for x in observations[:4]],binary_exported_local_vector_matches=[x["local_vectors_exact"] for x in observations[:4]],rollback_bytes_exact=True,unchanged_engine_shader_redirect=True)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_editor_source(self):
        s=editor_source()
        for v in ("Wm01AstcSceneImport","p.files.Length==58","GlobalObjectId.GetGlobalObjectIdSlow","ObserveScene(p,q","scene-bundles","GetDependencies(q.scene,true)","NativeExact(t,x.normal)","r.rollback_bytes_exact=Tracked"):self.assertIn(v,s)
        self.assertNotIn("../wm01-astc-material-private",s)
    def test_scene_payload_oracle(self):
        # Retained source geometry may be reserialized by Unity. A/B/A must
        # still be exact, and source comparison is reported separately.
        self.assertEqual(geo.SUBMESH_FIELDS[1],"indexCount")
        self.assertEqual(join.DEPTHS,(7,9,10,10))
        v={"m_LocalPosition":{"x":1,"y":2,"z":3},"m_LocalRotation":{"x":4,"y":5,"z":6,"w":7},"m_LocalScale":{"x":8,"y":9,"z":10}}
        self.assertEqual(chain_spec(json.loads(json.dumps([[True,v]],sort_keys=True)))[0],dict(position=[1,2,3],rotation=[4,5,6,7],scale=[8,9,10]))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("join","editor","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_full_scene_import=False,original_shader_body_restored_here=False,physical_phone=False,production_modified=False,full_game_fanout_verified=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_SCENE_IMPORT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
