// Private native-texture-only Android bundle; no Material or Shader assets.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using RaftGT;
public static class Wm01MultiNativeBuild {
 [Serializable] sealed class Receipt {public string status="INCONCLUSIVE",phase="entry",run_id,unity_version,failure_category,bundle_sha256;public bool vulkan_only;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 multi native");}
 static string HashFile(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-multi-layout-private"));
   var q=new Receipt{run_id=run,unity_version=Application.unityVersion};int code=2;
   try {
     Need(Application.isBatchMode&&q.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
     q.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(q.vulkan_only);
     string candidate=File.ReadAllText(Path.Combine(root,"direct-native","candidate.sha256")).Trim();
     Need(HashFile(Path.Combine(root,"direct-native","materials.json"))==candidate);
     q.phase="stage";var paths=DirectNativeTextures.Stage(root,run,candidate);Need(paths.Length==10);
     Need(AssetDatabase.FindAssets("t:Material",new[]{"Assets"}).Length==0&&AssetDatabase.FindAssets("t:Shader",new[]{"Assets"}).Length==0);
     q.phase="build";string output=Path.Combine(root,"bundle");Directory.CreateDirectory(output);
     const string name="wm01-multi-native";
     var manifest=BuildPipeline.BuildAssetBundles(output,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=paths,addressableNames=Enumerable.Range(0,10).Select(j=>"wm01_multi_native"+j).ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0);
     q.bundle_sha256=HashFile(Path.Combine(output,name));q.phase="complete";q.status="BUILT";code=0;
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(q)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
