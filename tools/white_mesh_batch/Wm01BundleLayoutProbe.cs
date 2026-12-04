// Source-free diagnostic of Unity 2021.3 Android bundle layout.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm01BundleLayoutProbe {
 [Serializable] class Row {public string status="INCONCLUSIVE",run_id,phase="entry",unity_version,bundle_sha256,failure_category;public long bundle_bytes;public int names,manifest_bundles;public bool android_vulkan,source_assets_authored=true,mesh_probe;}
 static void Need(bool b){if(!b)throw new InvalidOperationException("WM01 authored bundle layout");}
 static string HashFile(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 [StructLayout(LayoutKind.Sequential)] struct AuthoredVertex {
   public float x,y,z,u,v;
   public AuthoredVertex(float x,float y,float z,float u,float v){this.x=x;this.y=y;this.z=z;this.u=u;this.v=v;}
 }
 static void AuthorMesh(){
   // Explicit binary layout, no source or reconstructed game geometry.
   var mesh=new Mesh{name="AuthoredTriangle"};
   mesh.SetVertexBufferParams(3,new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3,0),
       new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2,0));
   var vertices=new[]{new AuthoredVertex(-1,0,0,0,0),new AuthoredVertex(1,0,0,1,0),new AuthoredVertex(0,1,0,0.5f,1)};
   mesh.SetVertexBufferData(vertices,0,0,vertices.Length,0,MeshUpdateFlags.DontRecalculateBounds);
   mesh.SetIndexBufferParams(3,IndexFormat.UInt16);
   mesh.SetIndexBufferData(new ushort[]{0,1,2},0,0,3,MeshUpdateFlags.DontRecalculateBounds);
   var bounds=new Bounds(new Vector3(0,0.5f,0),new Vector3(2,1,0));
   mesh.subMeshCount=1;
   mesh.SetSubMesh(0,new SubMeshDescriptor(0,3,MeshTopology.Triangles){baseVertex=0,firstVertex=0,vertexCount=3,bounds=bounds},MeshUpdateFlags.DontRecalculateBounds);
   mesh.bounds=bounds;
   Need(mesh.isReadable&&mesh.vertexCount==3&&mesh.vertexBufferCount==1&&mesh.GetVertexBufferStride(0)==20&&mesh.GetVertexAttributeOffset(VertexAttribute.TexCoord0)==12);
   AssetDatabase.CreateAsset(mesh,"Assets/AuthoredMesh.asset");
 }
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Row{run_id=run,unity_version=Application.unityVersion,mesh_probe=args.Contains("-wm01MeshProbe")};string root=Directory.GetParent(Application.dataPath).FullName;
   string output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);int rc=2;
   try{
     Need(r.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&!String.IsNullOrEmpty(run));
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});r.android_vulkan=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.android_vulkan);
     r.phase="author";var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Wm01Authored.shader");Need(sh!=null&&!ShaderUtil.ShaderHasError(sh));
     for(int n=0;n<2;n++){
       var t=new Texture2D(4,4,TextureFormat.RGBA32,false,true);t.name="AuthoredTexture"+n;t.SetPixels32(Enumerable.Repeat(n==0?new Color32(255,0,0,255):new Color32(0,255,0,255),16).ToArray());t.Apply(false,false);
       AssetDatabase.CreateAsset(t,"Assets/Native"+n+".asset");
     }
     var m=new Material(sh);m.SetTexture("_MainTex",AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Native0.asset"));m.SetTextureScale("_MainTex",new Vector2(2f,0.5f));m.SetTextureOffset("_MainTex",new Vector2(-0.25f,0f));AssetDatabase.CreateAsset(m,"Assets/Authored.mat");
     var c=new ShaderVariantCollection();Need(c.Add(new ShaderVariantCollection.ShaderVariant(sh,PassType.Normal,new string[0])));AssetDatabase.CreateAsset(c,"Assets/AuthoredRoutes.shadervariants");AssetDatabase.SaveAssets();
     var paths=new[]{"Assets/Wm01Authored.shader","Assets/Native0.asset","Assets/Native1.asset","Assets/Authored.mat","Assets/AuthoredRoutes.shadervariants"};
     var addresses=new[]{"wm01_shader","wm01_native0","wm01_native1","wm01_material0","wm01_routes"};
     if(r.mesh_probe){AuthorMesh();AssetDatabase.SaveAssets();paths=paths.Concat(new[]{"Assets/AuthoredMesh.asset"}).ToArray();addresses=addresses.Concat(new[]{"wm01_mesh_fixture"}).ToArray();}
     r.names=addresses.Length;
     string dir=Path.Combine(output,"Private");Directory.CreateDirectory(dir);r.phase="build";
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="wm01-layout",assetNames=paths,addressableNames=addresses}},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
     Need(manifest!=null);r.manifest_bundles=manifest.GetAllAssetBundles().Length;Need(r.manifest_bundles==1);
     string file=Path.Combine(dir,"wm01-layout");Need(File.Exists(file));r.bundle_bytes=new FileInfo(file).Length;r.bundle_sha256=HashFile(file);Need(r.bundle_bytes>0&&r.bundle_bytes<16*1024*1024);
     r.phase="complete";r.status="OBSERVED_AUTHORED_ANDROID_BUNDLE";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");EditorApplication.Exit(rc);
 }
}
#endif
