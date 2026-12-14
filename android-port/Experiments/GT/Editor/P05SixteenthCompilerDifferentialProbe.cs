// Isolated original explicit-DXC baseline versus default compiler on exact same stage bodies.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
 public static class P05SixteenthCompilerDifferentialProbe {
  [Serializable] sealed class Arm { public int arm,errors,coordinateErrors; public string shaderSha256,bundleSha256,checkpoint; public bool compiled; }
  [Serializable] sealed class Receipt {
   public string unityVersion,requestSha256;
   public bool androidVulkanOnly,variantCollectionCreated;
   public List<Arm> arms=new List<Arm>();
  }
  static void Need(bool b){if(!b)throw new InvalidOperationException("P05NativeGuard");}
  static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
  public static void Run(){
   var r=new Receipt{unityVersion=Application.unityVersion};
   string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");
   Directory.CreateDirectory(output);int rc=1;
   try {
    Need(r.unityVersion=="2021.3.45f2");
    r.requestSha256=Hash(File.ReadAllBytes(Path.Combine(root,"GTNativeRequests.json")));
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
    r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.androidVulkanOnly);
    Need(AssetDatabase.FindAssets("t:ShaderVariantCollection",new[]{"Assets"}).Length==0);
    for(int i=0;i<2;i++){
     var a=new Arm{arm=i,checkpoint="import"};r.arms.Add(a);
     try{
      string stem="Assets/GTNative"+i,path=stem+".shader";
      a.shaderSha256=Hash(File.ReadAllBytes(Path.Combine(root,path)));
      AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
      var sh=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(sh!=null&&sh.passCount==1);
      var assets=new List<string>{path};
      for(int j=0;j<1;j++){
       var m=new Material(sh);m.enableInstancing=j==1;Need(m.enableInstancing==(j==1));
       string mp=stem+"_"+j+".mat";AssetDatabase.CreateAsset(m,mp);assets.Add(mp);
      }
      AssetDatabase.SaveAssets();
      string dest=Path.Combine(output,"Private"+i),name="gt-native"+i;
      Directory.CreateDirectory(dest);a.checkpoint="build";
      var manifest=BuildPipeline.BuildAssetBundles(dest,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=assets.ToArray()}},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
      a.checkpoint="check";
      var messages=ShaderUtil.GetShaderMessages(sh);
      a.errors=messages.Count(x=>x.severity.ToString()=="Error");
      a.coordinateErrors=messages.Count(x=>x.severity.ToString()=="Error" && x.message.Contains("Expected Coordinate to be float scalar or vector"));
      Need(manifest!=null&&a.errors==0&&!ShaderUtil.ShaderHasError(sh));
      byte[] bytes=File.ReadAllBytes(Path.Combine(dest,name));Need(bytes.Length>0&&bytes.Length<=256*1024*1024);
      a.bundleSha256=Hash(bytes);a.compiled=true;
     }catch(Exception){if(a.errors==0)a.errors=1;}
    }
    rc=0;
   }catch(Exception){}finally{
    File.WriteAllText(Path.Combine(output,"gt-native-editor.json"),JsonUtility.ToJson(r,true));
    Debug.Log("GT_P05_SIXTEENTH_COMPILER_DIFFERENTIAL_EDITOR arms="+r.arms.Count+" compiled="+r.arms.Count(x=>x.compiled));
    EditorApplication.Exit(rc);
   }
  }
 }
}
