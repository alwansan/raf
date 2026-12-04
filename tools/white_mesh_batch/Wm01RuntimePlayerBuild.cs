// Authored diagnostic APK only. No RAFT assets or production integration.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm01RuntimePlayerBuild {
 [Serializable] class Receipt { public string status="INCONCLUSIVE",phase="entry",run_id,unity_version,failure_category,apk_sha256,graphics_api,probe_mode;public bool x86_64_enum,android_vulkan_only,android_gles3_only,linear,debuggable_requested;public long apk_bytes; }
 static void Need(bool v){if(!v)throw new InvalidOperationException("WM01 player preflight");}
 static string HashFile(string p){using(var s=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");
   string run=i>=0&&i+1<args.Length?args[i+1]:"";
   int gi=Array.IndexOf(args,"-wm01GraphicsApi");string requested=gi>=0&&gi+1<args.Length?args[gi+1]:"Vulkan";
   int mi=Array.IndexOf(args,"-wm01ProbeMode");string mode=mi>=0&&mi+1<args.Length?args[mi+1]:"boot";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion,graphics_api=requested,probe_mode=mode};
   var root=Directory.GetParent(Application.dataPath).FullName;var output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);
   int code=2;
   try{
     File.WriteAllText(Path.Combine(output,"method-entered"),run);
     Need(!String.IsNullOrEmpty(run)&&Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
     r.phase="architecture";r.x86_64_enum=Enum.GetNames(typeof(AndroidArchitecture)).Contains("X86_64");
     Need(r.x86_64_enum);PlayerSettings.Android.targetArchitectures=(AndroidArchitecture)Enum.Parse(typeof(AndroidArchitecture),"X86_64");
     r.phase="settings";PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"org.raft.qa.wm01native");
     PlayerSettings.companyName="WM01 QA";PlayerSettings.productName="Private Native Diagnostic";
     PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
     Need((mode=="boot"||mode=="bundle")&&(requested=="Vulkan"||requested=="OpenGLES3")&&(mode!="bundle"||requested=="Vulkan"));
     var api=requested=="Vulkan"?GraphicsDeviceType.Vulkan:GraphicsDeviceType.OpenGLES3;
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{api});
     var actual=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
     r.android_vulkan_only=actual.SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
     r.android_gles3_only=actual.SequenceEqual(new[]{GraphicsDeviceType.OpenGLES3});
     Need(actual.SequenceEqual(new[]{api})&&r.android_vulkan_only!=r.android_gles3_only);
     PlayerSettings.colorSpace=ColorSpace.Linear;r.linear=PlayerSettings.colorSpace==ColorSpace.Linear;Need(r.linear);
     PlayerSettings.Android.minSdkVersion=AndroidSdkVersions.AndroidApiLevel24;EditorUserBuildSettings.buildAppBundle=false;
     PlayerSettings.Android.useCustomKeystore=false;PlayerSettings.Android.forceSDCardPermission=false;
     r.phase="scene";var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     var probe=new GameObject("WM01 Authored Probe");Need(probe.AddComponent<Wm01AndroidNativeRuntime>()!=null);
     var camera=new GameObject("WM01 Authored Camera").AddComponent<Camera>();
     camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
     Need(EditorSceneManager.SaveScene(scene,"Assets/Wm01Boot.unity"));
     Need(UnityEngine.Object.FindObjectsOfType<Wm01AndroidNativeRuntime>().Length==1);
     Need(AssetDatabase.FindAssets("t:Texture2D",new[]{"Assets"}).Length==0&&AssetDatabase.FindAssets("t:Material",new[]{"Assets"}).Length==0);
     r.phase="authored_boot_input";
     string resource="Assets/Resources/Wm01BootInput.json";Need(!File.Exists(resource));
     if(mode=="boot"){
       File.WriteAllText(resource,JsonUtility.ToJson(new Wm01AndroidNativeRuntime.BootInput{run_id=run,expected_backend=requested}));
       AssetDatabase.ImportAsset(resource,ImportAssetOptions.ForceSynchronousImport);
       var bootInput=AssetDatabase.LoadAssetAtPath<TextAsset>(resource);
       Need(bootInput!=null&&bootInput.bytes.SequenceEqual(File.ReadAllBytes(resource)));
     }else Need(AssetDatabase.LoadAssetAtPath<TextAsset>(resource)==null);
     r.phase="build";string apk=Path.Combine(output,"diagnostic.apk");Need(!File.Exists(apk));
     r.debuggable_requested=true;
     var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{"Assets/Wm01Boot.unity"},locationPathName=apk,target=BuildTarget.Android,options=BuildOptions.Development});
     Need(report.summary.result==BuildResult.Succeeded&&File.Exists(apk));r.apk_bytes=new FileInfo(apk).Length;Need(r.apk_bytes>0&&r.apk_bytes<=512L*1024*1024);
     r.apk_sha256=HashFile(apk);r.phase="complete";r.status="OBSERVED_AUTHORED_PLAYER_BUILD";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
