// Authored keyword-only probes, not original shaders or materials.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm01ShadowKeywordBuild {
 [Serializable] sealed class Variant {public string[] keywords;}
 [Serializable] sealed class Lane {public int ordinal,source_pass;public string name,sha256;public bool shadow;public Variant[] variants;}
 [Serializable] sealed class Input {public string run_id;public Lane[] lanes;}
 [Serializable] sealed class Row {public int ordinal,requested,registered,rejected,compiler_errors;public bool built;public string phase="entry",failure_category,bundle_sha256;}
 [Serializable] sealed class Receipt {public string run_id,unity_version,input_sha256;public bool vulkan_only;public Row[] rows;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 keyword probe");}
 static string HashFile(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int n=Array.IndexOf(args,"-gtMipRunId");string run=n>=0&&n+1<args.Length?args[n+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-multi-layout-private"));
   var q=new Receipt{run_id=run,unity_version=Application.unityVersion};int code=2;
   try{
     Need(Application.isBatchMode&&q.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});q.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(q.vulkan_only);
     string packet=Path.Combine(root,"input.json");q.input_sha256=HashFile(packet);
     var input=JsonUtility.FromJson<Input>(File.ReadAllText(packet));Need(input!=null&&input.run_id==run&&input.lanes!=null&&input.lanes.Length==4);
     q.rows=new Row[4];
     for(int i=0;i<4;i++){
       var x=input.lanes[i];var r=new Row{ordinal=i,requested=x.variants.Length};q.rows[i]=r;
       try{
         Need(x.ordinal==i&&x.shadow==(i%2==1)&&x.source_pass==(i<2?2:6)&&r.requested==(i<2?32:16));
         string asset="Assets/KeywordProbe"+i+".shader", collection="Assets/KeywordProbe"+i+".shadervariants";
         r.phase="import";Need(!File.Exists(asset));File.Copy(Path.Combine(root,"probe"+i+".shader"),asset);Need(HashFile(asset)==x.sha256);
         AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
         var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);Need(shader!=null&&shader.name==x.name&&shader.passCount==1);
         var svc=new ShaderVariantCollection();r.phase="register";
         var pass=x.shadow?PassType.ShadowCaster:PassType.Normal;
         foreach(var v in x.variants){
           Need(v.keywords!=null&&v.keywords.Distinct().Count()==v.keywords.Length);
           try {var sv=new ShaderVariantCollection.ShaderVariant(shader,pass,v.keywords);if(svc.Add(sv)&&svc.Contains(sv))r.registered++;else r.rejected++;}
           catch(ArgumentException){r.rejected++;}
         }
         Need(r.registered+r.rejected==r.requested);
         AssetDatabase.CreateAsset(svc,collection);AssetDatabase.SaveAssets();
         r.phase="build";string dir=Path.Combine(root,"bundle"+i);Directory.CreateDirectory(dir);
         const string name="wm01-keyword-probe";
         var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=new[]{asset,collection},addressableNames=new[]{"wm01_keyword_shader","wm01_keyword_variants"}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
         r.compiler_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
         Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&r.compiler_errors==0&&!ShaderUtil.ShaderHasError(shader)&&HashFile(asset)==x.sha256);
         r.bundle_sha256=HashFile(Path.Combine(dir,name));r.built=true;r.phase="complete";
       }catch(Exception e){r.failure_category=e.GetType().Name;}
     }
     Need(HashFile(packet)==q.input_sha256);code=0;
   }catch(Exception){}
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(q)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
