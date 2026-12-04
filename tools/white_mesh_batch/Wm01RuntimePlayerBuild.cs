// Authored diagnostic APK only. No RAFT assets or production integration.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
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
 [StructLayout(LayoutKind.Sequential)] struct LoadedVertex {
   public float x,y,z,u,v;
   public LoadedVertex(float x,float y,float z,float u,float v){this.x=x;this.y=y;this.z=z;this.u=u;this.v=v;}
 }
 static void AuthorStreamMesh(string a){
   const int n=32766;
   var m=new Mesh{name="WM01 authored large loaded mesh"};
   Need(m.vertexBufferTarget==GraphicsBuffer.Target.Vertex&&m.indexBufferTarget==GraphicsBuffer.Target.Index);
   var v=new LoadedVertex[n];var ix=new ushort[n];
   for(int i=0;i<n;i++){v[i]=new LoadedVertex(i%128,(i/128)%128,i%7,i%2,(i/2)%2);ix[i]=(ushort)i;}
   m.SetVertexBufferParams(n,new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3,0),new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2,0));
   m.SetVertexBufferData(v,0,0,n,0,MeshUpdateFlags.DontRecalculateBounds);
   m.SetIndexBufferParams(n,IndexFormat.UInt16);m.SetIndexBufferData(ix,0,0,n,MeshUpdateFlags.DontRecalculateBounds);
   var bounds=new Bounds(new Vector3(63.5f,63.5f,3),new Vector3(127,127,6));m.bounds=bounds;m.subMeshCount=1;
   m.SetSubMesh(0,new SubMeshDescriptor(0,n,MeshTopology.Triangles){firstVertex=0,vertexCount=n,baseVertex=0,bounds=bounds},MeshUpdateFlags.DontRecalculateBounds);
   const string source="Assets/Wm01LargeReadable.asset";
   AssetDatabase.CreateAsset(m,source);AssetDatabase.SaveAssets();
   string raw=File.ReadAllText(source);var re=new Regex(@"(?m)^(  m_IsReadable: )1(\r?)$");
   Need(raw.StartsWith("%YAML")&&re.Matches(raw).Count==1&&!File.Exists(a));
   File.WriteAllText(a,re.Replace(raw,x=>x.Groups[1].Value+"0"+x.Groups[2].Value,1));
   string original=HashFile(source);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(a);
   Need(mesh!=null&&!mesh.isReadable&&mesh.vertexCount==n&&mesh.vertexBufferCount==1&&mesh.GetVertexBufferStride(0)==20&&mesh.GetIndexCount(0)==n&&HashFile(source)==original);
   Need(AssetDatabase.DeleteAsset(source));AssetDatabase.SaveAssets();
 }
 static void AuthorLoadedMeshBundle(string output,bool streamProbe){
   EditorSettings.serializationMode=SerializationMode.ForceText;
   const string a="Assets/Wm01LoadedReadable.asset",b="Assets/Wm01LoadedUnreadable.asset";
   var m=new Mesh{name="WM01 authored loaded quad"};
   Need(m.vertexBufferTarget==GraphicsBuffer.Target.Vertex&&m.indexBufferTarget==GraphicsBuffer.Target.Index);
   m.SetVertexBufferParams(4,new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3,0),new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2,0));
   m.SetVertexBufferData(new[]{new LoadedVertex(-1,0,0,0,0),new LoadedVertex(1,0,0,1,0),new LoadedVertex(1,1,0,1,1),new LoadedVertex(-1,1,0,0,1)},0,0,4,0,MeshUpdateFlags.DontRecalculateBounds);
   m.SetIndexBufferParams(6,IndexFormat.UInt16);m.SetIndexBufferData(new ushort[]{0,1,2,0,2,3},0,0,6,MeshUpdateFlags.DontRecalculateBounds);
   var bounds=new Bounds(new Vector3(0,.5f,0),new Vector3(2,1,0));m.bounds=bounds;m.subMeshCount=1;
   m.SetSubMesh(0,new SubMeshDescriptor(0,6,MeshTopology.Triangles){firstVertex=0,vertexCount=4,baseVertex=0,bounds=bounds},MeshUpdateFlags.DontRecalculateBounds);
   AssetDatabase.CreateAsset(m,a);AssetDatabase.SaveAssets();
   string raw=File.ReadAllText(a);var re=new Regex(@"(?m)^(  m_IsReadable: )1(\r?)$");
   Need(raw.StartsWith("%YAML")&&re.Matches(raw).Count==1&&!File.Exists(b));
   File.WriteAllText(b,re.Replace(raw,x=>x.Groups[1].Value+"0"+x.Groups[2].Value,1));
   string shaA=HashFile(a),shaB=HashFile(b);
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   var x0=AssetDatabase.LoadAssetAtPath<Mesh>(a);var x1=AssetDatabase.LoadAssetAtPath<Mesh>(b);
   Need(x0!=null&&x1!=null&&x0!=x1&&x0.isReadable&&!x1.isReadable);
   const string c="Assets/Wm01LargeUnreadable.asset";
   if(streamProbe)AuthorStreamMesh(c);
   string shaC=streamProbe?HashFile(c):null;
   var dir=Path.Combine(output,"AuthoredBundle");Directory.CreateDirectory(dir);
   var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="wm01-authored-mesh",assetNames=streamProbe?new[]{a,b,c}:new[]{a,b},addressableNames=streamProbe?new[]{"wm01_authored_readable","wm01_authored_unreadable","wm01_authored_large"}:new[]{"wm01_authored_readable","wm01_authored_unreadable"}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
   Need(manifest!=null&&manifest.GetAllAssetBundles().Length==1&&manifest.GetAllDependencies("wm01-authored-mesh").Length==0&&HashFile(a)==shaA&&HashFile(b)==shaB&&(!streamProbe||HashFile(c)==shaC));
   string bundle=Path.Combine(dir,"wm01-authored-mesh"),resource="Assets/Resources/Wm01AuthoredMeshBundle.bytes";
   Need(new FileInfo(bundle).Length>0&&new FileInfo(bundle).Length<=1024*1024&&!File.Exists(resource));
   File.Copy(bundle,resource,false);AssetDatabase.ImportAsset(resource,ImportAssetOptions.ForceSynchronousImport);
   var asset=AssetDatabase.LoadAssetAtPath<TextAsset>(resource);Need(asset!=null&&asset.bytes.SequenceEqual(File.ReadAllBytes(bundle)));
   Need(AssetDatabase.DeleteAsset(a)&&AssetDatabase.DeleteAsset(b));if(streamProbe)Need(AssetDatabase.DeleteAsset(c));
   AssetDatabase.SaveAssets();
 }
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
     if(args.Contains("-wm01AuthoredLoadedMesh")){Need(mode=="bundle"&&requested=="Vulkan");r.phase="authored_mesh_bundle";AuthorLoadedMeshBundle(output,args.Contains("-wm01AuthoredStreamMesh"));}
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
