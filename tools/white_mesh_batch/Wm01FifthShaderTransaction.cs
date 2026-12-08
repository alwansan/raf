// Private source-bound shader-only A/B/A transaction. No player draw.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

public static class Wm01FifthShaderTransaction {
 [Serializable] public class FileRow {public string path,sha256;}
 [Serializable] public class AssetRow {public string path,guid,address;public long file_id;}
 [Serializable] public class Slot {public string name,guid;public long file_id;public float[] scale,offset;}
 [Serializable] public class MaterialRow : AssetRow {public string shader_guid,sha256,b_sha256;public long shader_file_id;public string[] keywords;public Slot[] slots;}
 [Serializable] public class Trs {public float[] position,rotation,scale;}
 [Serializable] public class SceneRow {public int case_index,layer,vertex_count,index_count;public string scene,scene_guid;public long renderer_id,filter_id,go_id;public AssetRow mesh;public Trs[] chain;public double[] world;}
 [Serializable] public class Input {public string run_id;public FileRow[] files;public MaterialRow material;public AssetRow[] textures;public SceneRow[] scenes;public AssetRow candidate;public string candidate_name;public Wm01IntegratedOriginalFilter.Lane[] candidate_lanes;}
 [Serializable] public class BundleRow {public bool built;public string bundle_sha256;public long bundle_bytes;}
 [Serializable] public class SceneObs : BundleRow {public int case_index,hierarchy_depth,local_vectors_numeric_exact,slots_exact,dependency_paths,unexpected_dependencies;public string phase="entry";public bool scene_loaded,anchors_exact,mesh_exact,geometry_counts_exact,world_exact,active_layer_exact,material_exact;}
 [Serializable] public class Arm {public string name,shader_name;public bool tracked_exact;public BundleRow control;public List<SceneObs> scenes=new List<SceneObs>();}
 [Serializable] public class Receipt {public string run_id,input_sha256,unity_version,status="INCONCLUSIVE",phase="entry",failure_category;public bool private_guard,vulkan_only,tracked_exact,rollback_bytes_exact;public List<Arm> arms=new List<Arm>();}
 static bool candidateArm;static Input activeInput;
 static void Need(bool v){if(!v)throw new InvalidOperationException("WM01 scene import contract");}
 static string Sha(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string Join(string root,string rel){Need(rel!=null&&rel.StartsWith("Assets/",StringComparison.Ordinal)&&!rel.Contains("\\")&&!rel.Split('/').Any(x=>x.Length==0||x=="."||x==".."));string p=Path.GetFullPath(Path.Combine(root,rel));Need(p.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.Ordinal));return p;}
 static bool Identity(UnityEngine.Object o,string guid,long id){
   if(o==null)return id==0&&guid==new string('0',32);
   string g;long n;return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out n)&&g==guid&&n==id;
 }
 static bool Same(float x,float y){return BitConverter.ToInt32(BitConverter.GetBytes(x),0)==BitConverter.ToInt32(BitConverter.GetBytes(y),0);}
 static bool Vec(Vector2 v,float[] a){return a!=null&&a.Length==2&&Same(v.x,a[0])&&Same(v.y,a[1]);}
 static string[] Keywords(SerializedObject so) {
   var v=so.FindProperty("m_ValidKeywords");var n=so.FindProperty("m_InvalidKeywords");var old=so.FindProperty("m_ShaderKeywords");
   if(v!=null&&v.isArray){
     var r=new List<string>();foreach(var p in new[]{v,n})if(p!=null&&p.isArray)for(int i=0;i<p.arraySize;i++)r.Add(p.GetArrayElementAtIndex(i).stringValue);
     return r.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   }
   if(old!=null&&old.propertyType==SerializedPropertyType.String)return old.stringValue.Split((char[])null,StringSplitOptions.RemoveEmptyEntries).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   return null;
 }
 static int Slots(Material m,Slot[] slots) {
   var so=new SerializedObject(m);var a=so.FindProperty("m_SavedProperties.m_TexEnvs");
   if(a==null||!a.isArray||a.arraySize!=slots.Length)return 0;
   var expected=slots.ToDictionary(x=>x.name,StringComparer.Ordinal);var seen=new HashSet<string>(StringComparer.Ordinal);int matched=0;
   for(int i=0;i<a.arraySize;i++){
     var el=a.GetArrayElementAtIndex(i);var first=el.FindPropertyRelative("first");var second=el.FindPropertyRelative("second");
     if(first==null||second==null)continue;
     string name=first.stringValue;Slot s;if(!seen.Add(name)||!expected.TryGetValue(name,out s))continue;
     var t=second.FindPropertyRelative("m_Texture");var scale=second.FindPropertyRelative("m_Scale");var offset=second.FindPropertyRelative("m_Offset");
     if(t!=null&&scale!=null&&offset!=null&&Identity(t.objectReferenceValue,s.guid,s.file_id)&&Vec(scale.vector2Value,s.scale)&&Vec(offset.vector2Value,s.offset))matched++;
   }return matched;
 }

 static bool Tracked(Input p,string root){return p.files.All(x=>File.Exists(Join(root,x.path))&&Sha(Join(root,x.path))==(candidateArm&&x.path==p.material.path?p.material.b_sha256:x.sha256));}
 static Shader Candidate(Input p){var s=AssetDatabase.LoadAssetAtPath<Shader>(p.candidate.path);Need(s!=null&&Identity(s,p.candidate.guid,p.candidate.file_id)&&s.name==p.candidate_name&&s.GetPropertyCount()==27&&!ShaderUtil.ShaderHasError(s));return s;}
 static void SetArm(Input p,string root,string project,bool b){
   candidateArm=b;string src=Path.Combine(root,b?"material-b.mat":"material-a.mat");Need(Sha(src)==(b?p.material.b_sha256:p.material.sha256));File.Copy(src,Join(project,p.material.path),true);
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);AssetDatabase.ImportAsset(p.material.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);Need(Tracked(p,project));
 }
 static bool Numeric(float a,float b){return !Single.IsNaN(a)&&!Single.IsInfinity(a)&&a==b;}
 static bool V3(Vector3 v,float[] a){return a!=null&&a.Length==3&&Numeric(v.x,a[0])&&Numeric(v.y,a[1])&&Numeric(v.z,a[2]);}
 static bool Q4(Quaternion v,float[] a){return a!=null&&a.Length==4&&Numeric(v.x,a[0])&&Numeric(v.y,a[1])&&Numeric(v.z,a[2])&&Numeric(v.w,a[3]);}
 static void Bundle(string dir,string name,AssetBundleBuild build,BundleRow r){
   Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
   AssetBundleManifest manifest;var shader=Candidate(activeInput);
   if(candidateArm)Wm01IntegratedOriginalFilter.Begin(shader,activeInput.candidate_lanes);
   try{manifest=BuildPipeline.BuildAssetBundles(dir,new[]{build},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);}
   finally{if(candidateArm)Wm01IntegratedOriginalFilter.End();}
   string file=Path.Combine(dir,name);
   Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&File.Exists(file));
   r.bundle_bytes=new FileInfo(file).Length;Need(r.bundle_bytes>0&&r.bundle_bytes<=256L*1024*1024);r.bundle_sha256=Sha(file);r.built=true;
 }
 static bool MaterialExact(Material m,MaterialRow row){
   if(m==null||!Identity(m,row.guid,row.file_id)||m.shader==null)return false;
   if(candidateArm?m.shader!=Candidate(activeInput):!Identity(m.shader,row.shader_guid,row.shader_file_id))return false;
   var so=new SerializedObject(m);var s=so.FindProperty("m_Shader");var k=Keywords(so);
   return s!=null&&s.objectReferenceValue==m.shader&&k!=null&&k.SequenceEqual(row.keywords);
 }
 static void Observe(Input p,SceneRow q,string root,string project,Arm r){
   var z=new SceneObs{case_index=q.case_index};r.scenes.Add(z);
   Need(q.case_index==r.scenes.Count-1&&q.chain.Length>0&&q.world.Length==16);
   z.phase="scene_open";var s=EditorSceneManager.OpenScene(q.scene,OpenSceneMode.Single);z.scene_loaded=s.IsValid()&&s.isLoaded;Need(z.scene_loaded);
   try{
     var roots=s.GetRootGameObjects();var rr=roots.SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).ToArray();var ff=roots.SelectMany(x=>x.GetComponentsInChildren<MeshFilter>(true)).ToArray();
     Need(roots.Length==1&&rr.Length==1&&ff.Length==1&&rr[0].gameObject==ff[0].gameObject);var mr=rr[0];var mf=ff[0];
     z.phase="anchors";var ri=GlobalObjectId.GetGlobalObjectIdSlow(mr);var fi=GlobalObjectId.GetGlobalObjectIdSlow(mf);var gi=GlobalObjectId.GetGlobalObjectIdSlow(mr.gameObject);
     z.anchors_exact=unchecked((long)ri.targetObjectId)==q.renderer_id&&unchecked((long)fi.targetObjectId)==q.filter_id&&unchecked((long)gi.targetObjectId)==q.go_id&&ri.assetGUID.ToString()==q.scene_guid&&fi.assetGUID.ToString()==q.scene_guid&&gi.assetGUID.ToString()==q.scene_guid&&AssetDatabase.AssetPathToGUID(q.scene)==q.scene_guid;Need(z.anchors_exact);
     z.phase="mesh";var mesh=mf.sharedMesh;z.mesh_exact=mesh!=null&&Identity(mesh,q.mesh.guid,q.mesh.file_id);Need(z.mesh_exact);
     z.geometry_counts_exact=mesh.vertexCount==q.vertex_count&&mesh.subMeshCount==1&&mesh.GetIndexCount(0)==q.index_count;Need(z.geometry_counts_exact);
     z.active_layer_exact=mr.enabled&&mr.gameObject.activeInHierarchy&&mr.gameObject.layer==q.layer;Need(z.active_layer_exact);
     z.phase="hierarchy";for(Transform t=mr.transform;t!=null;t=t.parent){int k=z.hierarchy_depth++;Need(k<q.chain.Length);var a=q.chain[k];if(V3(t.localPosition,a.position))z.local_vectors_numeric_exact++;if(Q4(t.localRotation,a.rotation))z.local_vectors_numeric_exact++;if(V3(t.localScale,a.scale))z.local_vectors_numeric_exact++;}
     Need(z.hierarchy_depth==q.chain.Length&&z.local_vectors_numeric_exact==3*q.chain.Length);var world=mr.localToWorldMatrix;z.world_exact=true;
     for(int k=0;k<16;k++){double x=world[k/4,k%4],y=q.world[k];if(Double.IsNaN(x)||Double.IsInfinity(x)||Math.Abs(x-y)>Math.Max(1e-5,1e-6*Math.Max(Math.Abs(x),Math.Abs(y))))z.world_exact=false;}
     Need(z.world_exact);
     z.phase="material";var mats=mr.sharedMaterials;Need(mats.Length==1);z.material_exact=MaterialExact(mats[0],p.material);Need(z.material_exact);
     z.slots_exact=Slots(mats[0],p.material.slots);Need(z.slots_exact==9);
   }finally{EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);}
   z.phase="dependencies";var known=new HashSet<string>(new[]{q.scene,q.mesh.path,p.material.path}.Concat(p.textures.Select(x=>x.path)),StringComparer.Ordinal);
   if(candidateArm)known.Add(p.candidate.path);
   var deps=AssetDatabase.GetDependencies(q.scene,true);z.dependency_paths=deps.Length;z.unexpected_dependencies=deps.Count(x=>!known.Contains(x)&&x!="Resources/unity_builtin_extra"&&x!="Library/unity default resources");Need(z.unexpected_dependencies==0&&known.All(x=>deps.Contains(x)));
   z.phase="bundle";string name="wm01-fifth-scene";Bundle(Path.Combine(root,"arms",r.name,"scenes","case"+q.case_index),name,new AssetBundleBuild{assetBundleName=name,assetNames=new[]{q.scene}},z);
   Need(Tracked(p,project));z.phase="complete";
 }
 public static void Run(){
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,"..")),root=Path.GetFullPath(Path.Combine(project,"../wm01-fifth-scene-import-private"));
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion};int rc=2;Input p=null;bool copied=false;
   try{
     Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);r.private_guard=true;
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});r.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkan_only);
     string input=Path.Combine(root,"input.json");r.input_sha256=Sha(input);p=JsonUtility.FromJson<Input>(File.ReadAllText(input));
     Need(p!=null&&p.run_id==run&&p.material!=null&&p.material.slots.Length==9&&p.textures.Length==4&&p.scenes.Length==3&&p.files.Length==24&&p.files.Select(x=>x.path).Distinct().Count()==24&&p.candidate!=null&&p.candidate_lanes.Length==7&&p.candidate_lanes.Select(x=>x.variants.Length).SequenceEqual(new[]{96,156,32,96,48,120,16}));
     r.phase="private_copy";foreach(var x in p.files){string src=Join(Path.Combine(root,"payload"),x.path),dst=Join(project,x.path);Need(File.Exists(src)&&Sha(src)==x.sha256&&!File.Exists(dst));Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(src,dst,false);}
     copied=true;activeInput=p;candidateArm=false;AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);Need(Tracked(p,project));Candidate(p);
     foreach(var name in new[]{"A","B","A_rollback"}){
       r.phase=name;SetArm(p,root,project,name=="B");var arm=new Arm{name=name};r.arms.Add(arm);
       r.phase=name+"_material_control";foreach(var x in p.textures)Need(Identity(AssetDatabase.LoadAssetAtPath<Texture2D>(x.path),x.guid,x.file_id));
       var m=AssetDatabase.LoadAssetAtPath<Material>(p.material.path);Need(MaterialExact(m,p.material)&&Slots(m,p.material.slots)==9);arm.shader_name=m.shader.name;
       var assets=new AssetRow[]{p.material}.Concat(p.textures).Concat(candidateArm?new[]{p.candidate}:new AssetRow[0]).ToArray();Need(assets.Length==5+(candidateArm?1:0)&&assets.Select(x=>x.address).Distinct().Count()==assets.Length);
       arm.control=new BundleRow();string bundle="wm01-fifth-control";Bundle(Path.Combine(root,"arms",name,"control"),bundle,new AssetBundleBuild{assetBundleName=bundle,assetNames=assets.Select(x=>x.path).ToArray(),addressableNames=assets.Select(x=>x.address).ToArray()},arm.control);
       r.phase=name+"_scene_imports";foreach(var q in p.scenes)Observe(p,q,root,project,arm);
       Need(arm.scenes.Count==3);arm.tracked_exact=Tracked(p,project);Need(arm.tracked_exact);
     }
     Need(r.arms.Count==3);r.tracked_exact=Tracked(p,project)&&Sha(input)==r.input_sha256;Need(r.tracked_exact);
     r.status="OBSERVED";r.phase="complete";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{try{if(copied&&p!=null){SetArm(p,root,project,false);r.rollback_bytes_exact=Tracked(p,project)&&Sha(Join(project,p.material.path))==p.material.sha256;Need(r.rollback_bytes_exact);}}catch(Exception e){r.failure_category=e.GetType().Name;r.status="INCONCLUSIVE";rc=2;}}
   try{File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));}catch{rc=2;}EditorApplication.Exit(rc);
 }
}
