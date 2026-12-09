// Runner-private WM02 baseline import. No source identifiers or payload in logs.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm02ActiveSourceImport {
 [Serializable] sealed class FileRow {public string path,sha256;}
 [Serializable] sealed class Slot {public string name,guid;public long file_id;public float[] scale,offset;}
 [Serializable] sealed class Packet {
   public int schema,layer,depth,retained_documents,vertex_count,index_count;
   public string run_id,scene,scene_guid,material,material_guid,shader,shader_guid,mesh,mesh_guid;
   public long material_id,shader_id,mesh_id;public float[] world;public Slot[] slots;public FileRow[] files;
 }
 [Serializable] sealed class Receipt {
   public string run_id,unity_version,input_sha256,phase="entry",failure_category,bundle_sha256;
   public bool editor_entered,vulkan_only,scene_opened,renderer_filter_exact,mesh_identity_exact,material_identity_exact,shader_identity_exact,
     geometry_counts_exact,hierarchy_depth_layer_exact,world_within_tolerance,saved_slots_exact,shader_supported,built;
   public int payload_files_exact,saved_slot_count,saved_slot_matches,shader_pass_count,shader_errors;
 }
 static void Need(bool yes){if(!yes)throw new InvalidOperationException("WM02 private import contract");}
 static string Hash(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string AssetPath(string root,string rel){
   Need(!String.IsNullOrEmpty(rel)&&rel.StartsWith("Assets/",StringComparison.Ordinal)&&!rel.Contains("\\"));
   string[] parts=rel.Split('/');Need(parts.All(x=>x.Length>0&&x!="."&&x!=".."));
   string full=Path.GetFullPath(Path.Combine(root,rel));Need(full.StartsWith(Path.GetFullPath(root)+Path.DirectorySeparatorChar,StringComparison.Ordinal));return full;
 }
 static bool Id(UnityEngine.Object obj,string guid,long fid){
   if(obj==null)return false;
   string g;long id;return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out g,out id)&&g==guid&&id==fid;
 }
 static bool Close(float a,float b){return !Single.IsNaN(a)&&!Single.IsNaN(b)&&!Single.IsInfinity(a)&&!Single.IsInfinity(b)&&Math.Abs(a-b)<=Math.Max(1e-5f,1e-5f*Math.Max(Math.Abs(a),Math.Abs(b)));}
 static bool Vec(Vector2 a,float[] b){return b!=null&&b.Length==2&&!Single.IsNaN(a.x)&&!Single.IsNaN(a.y)&&!Single.IsInfinity(a.x)&&!Single.IsInfinity(a.y)&&a.x==b[0]&&a.y==b[1];}
 static bool SlotMatch(SerializedProperty pair,Slot s){
   var key=pair.FindPropertyRelative("first");var value=pair.FindPropertyRelative("second");
   if(key==null||value==null||key.stringValue!=s.name)return false;
   var t=value.FindPropertyRelative("m_Texture");var scale=value.FindPropertyRelative("m_Scale");var off=value.FindPropertyRelative("m_Offset");
   if(t==null||scale==null||off==null)return false;
   bool tex=s.file_id==0?t.objectReferenceValue==null:Id(t.objectReferenceValue,s.guid,s.file_id);
   return tex&&Vec(scale.vector2Value,s.scale)&&Vec(off.vector2Value,s.offset);
 }
 public static void Build(){
   string[] args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");
   string run=i>=0&&i+1<args.Length?args[i+1]:"";
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
   string root=Path.GetFullPath(Path.Combine(project,"../wm02-unity-private"));
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion};int exit=2;
   try{
     Need(!String.IsNullOrEmpty(run)&&System.Text.RegularExpressions.Regex.IsMatch(run,@"^[0-9]+-[0-9]+$"));
     Need(File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     r.editor_entered=true;string input=Path.Combine(root,"input.json");r.input_sha256=Hash(input);
     var p=JsonUtility.FromJson<Packet>(File.ReadAllText(input));
     Need(p!=null&&p.schema==1&&p.run_id==run&&p.depth>=1&&p.depth<=256&&p.retained_documents==2*p.depth+2&&p.world!=null&&p.world.Length==16);
     Need(p.files!=null&&p.files.Length>=8&&p.files.Length<=128&&p.files.Select(x=>x.path).Distinct(StringComparer.OrdinalIgnoreCase).Count()==p.files.Length);
     Need(p.slots!=null&&p.slots.Length>0&&p.slots.Length<=80&&p.slots.Select(x=>x.name).Distinct(StringComparer.Ordinal).Count()==p.slots.Length);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
     PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
     r.vulkan_only=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
     Need(r.vulkan_only);
     r.phase="copy_verified_private_payload";
     foreach(var f in p.files){
       string src=AssetPath(Path.Combine(root,"payload"),f.path),dst=AssetPath(project,f.path);
       Need(File.Exists(src)&&Hash(src)==f.sha256&&!File.Exists(dst));
       Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(src,dst);Need(Hash(dst)==f.sha256);r.payload_files_exact++;
     }
     r.phase="actual_asset_import";
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     Need(AssetDatabase.AssetPathToGUID(p.scene)==p.scene_guid);
     var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(p.mesh);var mat=AssetDatabase.LoadAssetAtPath<Material>(p.material);var shader=AssetDatabase.LoadAssetAtPath<Shader>(p.shader);
     r.mesh_identity_exact=Id(mesh,p.mesh_guid,p.mesh_id);r.material_identity_exact=Id(mat,p.material_guid,p.material_id);r.shader_identity_exact=Id(shader,p.shader_guid,p.shader_id)&&mat!=null&&mat.shader==shader;
     Need(r.mesh_identity_exact&&r.material_identity_exact&&r.shader_identity_exact);
     r.shader_pass_count=shader.passCount;r.shader_supported=shader.isSupported;r.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
     r.phase="actual_scene_open";
     var scene=EditorSceneManager.OpenScene(p.scene,OpenSceneMode.Single);r.scene_opened=scene.IsValid()&&scene.isLoaded;
     Need(r.scene_opened);
     var roots=scene.GetRootGameObjects();var renderers=roots.SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
     var filters=roots.SelectMany(x=>x.GetComponentsInChildren<MeshFilter>(true)).ToArray();
     if(renderers.Length==1&&filters.Length==1){
       var mr=renderers[0];var mf=filters[0];
       r.renderer_filter_exact=mr.gameObject==mf.gameObject&&mr.enabled&&mr.gameObject.activeInHierarchy&&mf.sharedMesh==mesh&&mr.sharedMaterials.Length==1&&mr.sharedMaterials[0]==mat;
       r.geometry_counts_exact=mesh.vertexCount==p.vertex_count&&mesh.subMeshCount==1&&mesh.GetIndexCount(0)==(uint)p.index_count&&mesh.GetTopology(0)==MeshTopology.Triangles;
       int depth=0;for(var t=mr.transform;t!=null;t=t.parent){depth++;Need(depth<=256);}
       r.hierarchy_depth_layer_exact=roots.Length==1&&depth==p.depth&&mr.gameObject.layer==p.layer&&roots.SelectMany(x=>x.GetComponentsInChildren<Transform>(true)).Count()==p.depth;
       var world=mr.localToWorldMatrix;r.world_within_tolerance=true;
       for(int y=0;y<4;y++)for(int x=0;x<4;x++)if(!Close(world[y,x],p.world[4*y+x]))r.world_within_tolerance=false;
     }
     r.phase="actual_saved_material_slots";
     var so=new SerializedObject(mat);var slots=so.FindProperty("m_SavedProperties.m_TexEnvs");
     if(slots!=null&&slots.isArray&&slots.arraySize<=4096){
       r.saved_slot_count=slots.arraySize;var seen=new HashSet<int>();
       foreach(var s in p.slots){
         var hits=new List<int>();for(int n=0;n<slots.arraySize;n++)if(SlotMatch(slots.GetArrayElementAtIndex(n),s))hits.Add(n);
         if(hits.Count==1&&seen.Add(hits[0]))r.saved_slot_matches++;
       }
       r.saved_slots_exact=r.saved_slot_count==p.slots.Length&&r.saved_slot_matches==p.slots.Length;
     }
     Need(r.renderer_filter_exact&&r.geometry_counts_exact&&r.hierarchy_depth_layer_exact&&r.world_within_tolerance&&r.saved_slots_exact);
     r.phase="android_vulkan_scene_bundle";
     string dir=Path.Combine(root,"bundle");Directory.CreateDirectory(dir);
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="wm02-active",assetNames=new[]{p.scene}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
     r.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{"wm02-active"})&&manifest.GetAllDependencies("wm02-active").Length==0&&r.shader_errors==0);
     r.bundle_sha256=Hash(Path.Combine(dir,"wm02-active"));
     Need(Hash(input)==r.input_sha256&&p.files.All(f=>Hash(AssetPath(Path.Combine(root,"payload"),f.path))==f.sha256)&&r.shader_pass_count==1);
     r.built=true;r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   // Private input/logs remain unexported. Host verifies the aggregate receipt.
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(r)+"\n");exit=0;}catch{}
   EditorApplication.Exit(exit);
 }
}
