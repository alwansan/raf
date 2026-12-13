// Compile authored public keyword controls via real AssetBundle build, without a variant collection.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
 public static class P05SecondShadowWitnessProbe {
  [Serializable] sealed class Request { public int index; public string[] names; public int[] paired,projected,arms; }
  [Serializable] sealed class Requests { public Request[] passes; }
  [Serializable] sealed class Receipt {
   public string unityVersion,requestSha256,bundleSha256,checkpoint;
   public bool androidVulkanOnly,complete,variantCollectionCreated;
   public int shaderCount,errors,defaultMaterials,instancedMaterials;
  }
  static readonly HashSet<string> Public=new HashSet<string>("DIRECTIONAL POINT SPOT POINT_COOKIE DIRECTIONAL_COOKIE LIGHTPROBE_SH LIGHTMAP_ON DIRLIGHTMAP_COMBINED DYNAMICLIGHTMAP_ON LIGHTMAP_SHADOW_MIXING SHADOWS_SHADOWMASK SHADOWS_SCREEN SHADOWS_DEPTH SHADOWS_CUBE SHADOWS_SOFT VERTEXLIGHT_ON INSTANCING_ON UNITY_HDR_ON FOG_LINEAR FOG_EXP FOG_EXP2".Split(' '));
  static void Need(bool b){if(!b)throw new InvalidOperationException("P05EngineBundleGuard");}
  static string Hash(byte[] raw){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(raw)).Replace("-","").ToLowerInvariant();}
  public static void Run(){
   var r=new Receipt{unityVersion=Application.unityVersion,checkpoint="setup"};
   string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");
   Directory.CreateDirectory(output);int rc=1;
   try{
    Need(r.unityVersion=="2021.3.45f2");
    byte[] raw=File.ReadAllBytes(Path.Combine(root,"GTKeywordRequests.json"));Need(raw.Length>0&&raw.Length<=16384);
    r.requestSha256=Hash(raw);
    var req=JsonUtility.FromJson<Requests>(System.Text.Encoding.UTF8.GetString(raw));
    Need(req!=null&&req.passes!=null&&req.passes.Length==1&&req.passes[0].index==3);
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
    r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.androidVulkanOnly);
    var assets=new List<string>();var shaders=new List<Shader>();r.checkpoint="import";
    foreach(var p in req.passes){
     Need(p.index>=0&&p.index<4&&p.names!=null&&p.names.Length==new[]{5,9,3,4}[p.index]&&p.names.Distinct().Count()==p.names.Length&&p.names.Count(n=>n=="GT_SHADOW_UNKNOWN_CONTROL")==1&&p.names.All(n=>Public.Contains(n)||n=="GT_SHADOW_UNKNOWN_CONTROL")&&p.arms!=null&&p.arms.SequenceEqual(p.index==1?new[]{0,1,2}:new[]{0,1}));
     foreach(int arm in p.arms){
      string stem="Assets/P05Pragma"+p.index+"_"+arm,path=stem+".shader";
      AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
      var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(shader!=null);
      assets.Add(path);shaders.Add(shader);r.shaderCount++;
      var m=new Material(shader);m.enableInstancing=false;Need(!m.enableInstancing);
      string mp=stem+"_Default.mat";AssetDatabase.CreateAsset(m,mp);assets.Add(mp);r.defaultMaterials++;
      if(p.names.Contains("INSTANCING_ON")){
       var inst=new Material(shader);inst.enableInstancing=true;Need(inst.enableInstancing);
       string ip=stem+"_Instanced.mat";AssetDatabase.CreateAsset(inst,ip);assets.Add(ip);r.instancedMaterials++;
      }
     }
    }
    Need(r.shaderCount==req.passes.Sum(p=>p.arms.Length)&&r.defaultMaterials==r.shaderCount&&r.instancedMaterials==req.passes.Where(p=>p.names.Contains("INSTANCING_ON")).Sum(p=>p.arms.Length));
    AssetDatabase.SaveAssets();
    Need(AssetDatabase.FindAssets("t:ShaderVariantCollection",new[]{"Assets"}).Length==0);
    string dest=Path.Combine(output,"Private");Directory.CreateDirectory(dest);r.checkpoint="build";
    var manifest=BuildPipeline.BuildAssetBundles(dest,new[]{new AssetBundleBuild{assetBundleName="gt-engine-pragmas",assetNames=assets.ToArray()}},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
    Need(manifest!=null);r.checkpoint="check";
    foreach(var shader in shaders){r.errors+=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");Need(!ShaderUtil.ShaderHasError(shader));}
    Need(r.errors==0);
    var bytes=File.ReadAllBytes(Path.Combine(dest,"gt-engine-pragmas"));Need(bytes.Length>0&&bytes.Length<=256*1024*1024);
    r.bundleSha256=Hash(bytes);r.complete=true;rc=0;
   }catch(Exception){}finally{
    File.WriteAllText(Path.Combine(output,"gt-engine-bundle-editor.json"),JsonUtility.ToJson(r,true));
    Debug.Log("GT_P05_SECOND_SHADOW_EDITOR complete="+r.complete+" checkpoint="+r.checkpoint+" shaders="+r.shaderCount+" errors="+r.errors);
    EditorApplication.Exit(rc);
   }
  }
 }
}
