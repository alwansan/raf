// Source-data assembly only. Authored layout shaders and inactive prefab.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using RaftGT;
public static class Wm01MultiFixedForwardBuild {
 [Serializable] sealed class ShaderRow {public int ordinal;public string name,sha256;}
 [Serializable] sealed class Packet {public string run_id,material_sha256,mesh_sha256;public ShaderRow[] shaders;}
 [Serializable] sealed class Receipt {public string status="INCONCLUSIVE",phase="entry",run_id,unity_version,failure_category,packet_sha256,bundle_sha256;public bool vulkan_only;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 multi assembly");}
 static string HashFile(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int j=Array.IndexOf(args,"-gtMipRunId");string run=j>=0&&j+1<args.Length?args[j+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-multi-layout-private"));
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion};int code=2;
   try{
     Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
     r.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkan_only);
     string packet=Path.Combine(root,"assembly.json");r.packet_sha256=HashFile(packet);
     var q=JsonUtility.FromJson<Packet>(File.ReadAllText(packet));Need(q!=null&&q.run_id==run&&q.shaders.Length==5&&q.material_sha256==HashFile(Path.Combine(root,"direct-native","materials.json"))&&q.mesh_sha256==HashFile(Path.Combine(root,"direct-mesh","input.json")));
     r.phase="layouts";var shaderPaths=new string[5];var shaders=new Shader[5];
     for(int i=0;i<5;i++){
       var x=q.shaders[i];Need(x.ordinal==i&&x.name==(i<3?"Hidden/WM01/FixedForwardSlot"+i:i==3?"Hidden/WM01/BindingCalibration/dxc":"Hidden/WM01/SharedSampler/dxc"));
       shaderPaths[i]="Assets/LayoutOnly"+i+".shader";File.Copy(Path.Combine(root,"layout"+i+".shader"),shaderPaths[i]);Need(HashFile(shaderPaths[i])==x.sha256);
       AssetDatabase.ImportAsset(shaderPaths[i],ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
       shaders[i]=AssetDatabase.LoadAssetAtPath<Shader>(shaderPaths[i]);Need(shaders[i]!=null&&shaders[i].name==x.name&&(i>=3||shaders[i].GetPropertyCount()==(i==0?16:27))&&!ShaderUtil.ShaderHasError(shaders[i]));
     }
     r.phase="textures";var nativePaths=DirectNativeTextures.Stage(root,run,q.material_sha256);Need(nativePaths.Length==10);
     r.phase="materials";var materialPaths=DirectSourceMaterials.Stage(root,run,q.material_sha256,shaders,nativePaths);Need(materialPaths.Length==3);
     r.phase="geometry";string candidate=File.ReadAllText(Path.Combine(root,"direct-mesh","candidate.sha256")).Trim();
     var meshPaths=DirectSourceMeshes.Stage(root,run,candidate);Need(meshPaths.Length==1);
     var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(meshPaths[0]);Need(mesh!=null&&mesh.isReadable&&mesh.vertexCount==26310&&mesh.subMeshCount==3&&mesh.GetVertexBufferStride(0)==32);
     var mats=materialPaths.Select(p=>AssetDatabase.LoadAssetAtPath<Material>(p)).ToArray();Need(mats.All(m=>m!=null)&&mats[0].shader==shaders[0]&&mats[1].shader==shaders[1]&&mats[2].shader==shaders[2]);
     r.phase="prefab";const string prefabPath="Assets/WM01InactiveAssembly.prefab";
     var go=new GameObject("WM01InactiveAssembly");go.SetActive(false);go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterials=mats;
     var saved=PrefabUtility.SaveAsPrefabAsset(go,prefabPath);UnityEngine.Object.DestroyImmediate(go);Need(saved!=null&&!saved.activeSelf&&saved.GetComponent<MeshFilter>().sharedMesh==mesh&&saved.GetComponent<MeshRenderer>().sharedMaterials.SequenceEqual(mats));
     AssetDatabase.SaveAssets();
     r.phase="build";string dir=Path.Combine(root,"bundle");Directory.CreateDirectory(dir);const string name="wm01-multi-fixed-forward";
     var paths=shaderPaths.Concat(nativePaths).Concat(materialPaths).Concat(meshPaths).Concat(new[]{prefabPath}).ToArray();
     var labels=Enumerable.Range(0,5).Select(i=>"wm01_layout"+i).Concat(Enumerable.Range(0,10).Select(i=>"wm01_multi_native"+i)).Concat(Enumerable.Range(0,3).Select(i=>"wm01_multi_material"+i)).Concat(new[]{"wm01_multi_geometry","wm01_multi_prefab"}).ToArray();
     Need(paths.Length==20&&labels.Length==20);
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=paths,addressableNames=labels}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&shaders.All(s=>!ShaderUtil.ShaderHasError(s))&&HashFile(packet)==r.packet_sha256);
     r.bundle_sha256=HashFile(Path.Combine(dir,name));r.status="BUILT";r.phase="complete";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(r)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
