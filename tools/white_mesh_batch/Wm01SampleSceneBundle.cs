// Injected only into the guarded, source-free editor project. The existing
// import probe first proves each actual serialized renderer/material arm.
// Build three independent streamed scene bundles of that identical subset.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;

public static class Wm01SampleSceneBundle {
 [Serializable] public class FilterPacket {public string run_id,name,sha256;public Wm01IntegratedOriginalFilter.Lane[] lanes;}
 [Serializable] public class Arm {
   public string name,sha256,scene_sha256;
   public long bytes;
   public int case_index,compiler_errors,dependency_paths,unexpected_dependencies;
   public bool built,manifest_no_external_bundles,tracked_before,tracked_after;
   public string[] shader_names;
   public Wm01IntegratedOriginalFilter.Entry[] compiler_rows;
 }
 [Serializable] public class Receipt {public string run_id,input_sha256,phase="entry",failure_category;public Arm[] arms;public bool complete;}
 static Receipt r;static List<Arm> arms;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 traced scene bundle contract");}
 static string Hash(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 public static void Begin(string run,string root){
   r=new Receipt{run_id=run,input_sha256=Hash(Path.Combine(root,"input.json"))};arms=new List<Arm>();
 }
 static void Write(string root){r.arms=arms.ToArray();File.WriteAllText(Path.Combine(root,"scene-bundle-build.json"),JsonUtility.ToJson(r));}
 public static void Build(Wm01SampleSceneImport.Packet q,string project,string root,string name,bool b,Func<bool> tracked){
   var a=new Arm{name=name,case_index=q.case_index};arms.Add(a);r.phase=name;Write(root);
   try{
     Need(r!=null&&q.run_id==r.run_id&&arms.Count<=12&&q.case_index==(arms.Count-1)/3&&name==new[]{"A","B","A_rollback"}[(arms.Count-1)%3]);
     a.tracked_before=tracked();Need(a.tracked_before);
     a.scene_sha256=Hash(Path.Combine(project,q.scene));
     var known=new HashSet<string>(new[]{q.scene,q.mesh.path,q.candidate.path}.Concat(q.materials.Select(x=>x.path)).Concat(q.textures.Select(x=>x.path)),StringComparer.Ordinal);
     var dep=AssetDatabase.GetDependencies(q.scene,true);
     a.dependency_paths=dep.Length;a.unexpected_dependencies=dep.Count(p=>!known.Contains(p)&&p!="Resources/unity_builtin_extra"&&p!="Library/unity default resources");
     Need(a.unexpected_dependencies==0&&dep.Contains(q.scene)&&dep.Contains(q.mesh.path)&&q.materials.All(x=>dep.Contains(x.path))&&q.textures.All(x=>dep.Contains(x.path)));
     var mats=q.materials.Select(x=>AssetDatabase.LoadAssetAtPath<Material>(x.path)).ToArray();Need(mats.All(x=>x!=null&&x.shader!=null));
     a.shader_names=mats.Select(x=>x.shader.name).ToArray();
     var candidate=AssetDatabase.LoadAssetAtPath<Shader>(q.candidate.path);Need(candidate!=null&&candidate.GetPropertyCount()==27);
     Need(mats.Length==1&&(mats[0].shader==candidate)==b);
     Need(dep.Contains(q.candidate.path)==b);
     var packetPath=Path.Combine(root,"../wm01-multi-layout-private/input.json");
     var packet=JsonUtility.FromJson<FilterPacket>(File.ReadAllText(packetPath));
     Need(packet.run_id==q.run_id&&packet.name==candidate.name&&packet.sha256==Hash(Path.Combine(project,q.candidate.path))&&packet.lanes.Length==7&&packet.lanes.Sum(x=>x.variants.Length)==524);
     var dir=Path.Combine(root,"scene-bundles","case"+q.case_index,name);Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
     const string bundleName="wm01-traced-scene";
     AssetBundleManifest manifest=null;
     if(b)Wm01IntegratedOriginalFilter.Begin(candidate,packet.lanes);
     try{
       manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=bundleName,assetNames=new[]{q.scene}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
     }finally{a.compiler_rows=b?Wm01IntegratedOriginalFilter.End():new Wm01IntegratedOriginalFilter.Entry[0];}
     a.compiler_errors=mats.Select(x=>x.shader).Distinct().Sum(x=>ShaderUtil.GetShaderMessages(x).Count(m=>m.severity.ToString()=="Error"));
     a.manifest_no_external_bundles=manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{bundleName})&&manifest.GetAllDependencies(bundleName).Length==0;
     string file=Path.Combine(dir,bundleName);Need(a.manifest_no_external_bundles&&File.Exists(file)&&a.compiler_errors==0);
     a.bytes=new FileInfo(file).Length;Need(a.bytes>0&&a.bytes<=256L*1024*1024);a.sha256=Hash(file);
     a.tracked_after=tracked();Need(a.tracked_after&&a.scene_sha256==Hash(Path.Combine(project,q.scene)));a.built=true;
   }catch(Exception e){r.failure_category=e.GetType().Name;throw;}
   finally{Write(root);}
 }
 public static void Finish(string root){
   Need(r!=null&&arms.Count==12&&arms.All(x=>x.built&&x.tracked_before&&x.tracked_after)&&arms.GroupBy(x=>x.case_index).Count()==4&&arms.GroupBy(x=>x.case_index).All(g=>g.Count()==3&&g.Select(x=>x.scene_sha256).Distinct().Count()==1));
   r.complete=true;r.phase="complete";Write(root);
 }
}
