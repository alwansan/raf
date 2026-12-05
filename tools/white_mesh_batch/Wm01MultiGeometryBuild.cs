// Private mesh-only Android bundle. Does not reconstruct or replace materials.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using RaftGT;
public static class Wm01MultiGeometryBuild {
 [Serializable] sealed class Receipt {public string status="INCONCLUSIVE",run_id,unity_version,failure_category;public bool vulkan_only;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 multi geometry");}
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-multi-layout-private"));
   var q=new Receipt{run_id=run,unity_version=Application.unityVersion};int code=2;
   try {
     Need(Application.isBatchMode&&q.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
     q.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(q.vulkan_only);
     string candidate=File.ReadAllText(Path.Combine(root,"direct-mesh","candidate.sha256")).Trim();
     var paths=DirectSourceMeshes.Stage(root,run,candidate);Need(paths.Length==1);
     var m=AssetDatabase.LoadAssetAtPath<Mesh>(paths[0]);Need(m!=null&&m.isReadable&&m.subMeshCount==3&&m.vertexCount==26310&&m.GetVertexBufferStride(0)==32&&m.GetIndexCount(0)==6234&&m.GetIndexCount(1)==96480&&m.GetIndexCount(2)==4032);
     string output=Path.Combine(root,"bundle");Directory.CreateDirectory(output);
     var manifest=BuildPipeline.BuildAssetBundles(output,new[]{new AssetBundleBuild{assetBundleName="wm01-multi-geometry",assetNames=paths,addressableNames=new[]{"wm01_multi_geometry"}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{"wm01-multi-geometry"})&&manifest.GetAllDependencies("wm01-multi-geometry").Length==0);
     q.status="BUILT";code=0;
   } catch(Exception e){q.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(q)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
