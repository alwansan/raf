#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT {
 public static class P05EighteenthRouteCompilerProbe {
  [Serializable] sealed class Spec { public int pass,route,arm; public string sha256; }
  [Serializable] sealed class Request { public Spec[] rows; }
  [Serializable] sealed class Row {
   public int pass,route,arm,errors,coordinateErrors,textureLodErrors,otherErrors;
   public string checkpoint="import",shaderSha256,bundleSha256;
   public bool compiled;
  }
  [Serializable] sealed class Report {
   public string unityVersion,requestSha256;
   public bool androidVulkanOnly,complete;
   public List<Row> rows=new List<Row>();
  }
  static void Need(bool b){if(!b)throw new InvalidOperationException("P05RouteCompilerGuard");}
  static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
  static string Stem(Spec s){return "route-"+s.pass+"-"+s.route+"-"+s.arm;}
  static void Errors(Shader sh,Row row){
   if(sh==null)return;
   var errors=ShaderUtil.GetShaderMessages(sh).Where(x=>x.severity.ToString()=="Error").ToArray();
   row.errors=errors.Length;
   row.coordinateErrors=errors.Count(x=>x.message.Contains("Expected Coordinate to be float scalar or vector"));
   row.textureLodErrors=errors.Count(x=>x.message.Contains("textureLod")&&x.message.Contains("no matching overloaded function"));
   row.otherErrors=row.errors-row.coordinateErrors-row.textureLodErrors;
  }
  public static void Run(){
   string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");
   Directory.CreateDirectory(output);var report=new Report{unityVersion=Application.unityVersion};int rc=2;
   try{
    Need(report.unityVersion=="2021.3.45f2");
    var raw=File.ReadAllBytes(Path.Combine(root,"GTRouteCompilerRequests.json"));Need(raw.Length>0&&raw.Length<1024*1024);
    report.requestSha256=Hash(raw);var req=JsonUtility.FromJson<Request>(System.Text.Encoding.UTF8.GetString(raw));
    Need(req!=null&&req.rows!=null&&req.rows.Length==42&&req.rows.Select(Stem).Distinct().Count()==42);
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
    report.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(report.androidVulkanOnly);
    foreach(var s in req.rows){
     Need(s.pass>=0&&s.pass<2&&s.route>=0&&s.route<(s.pass==0?8:13)&&s.arm>=0&&s.arm<2);
     string stem=Stem(s),path="Assets/"+stem+".shader";
     var row=new Row{pass=s.pass,route=s.route,arm=s.arm};report.rows.Add(row);Shader sh=null;
     try{
      row.shaderSha256=Hash(File.ReadAllBytes(Path.Combine(root,path)));Need(row.shaderSha256==s.sha256);
      AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
      sh=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(sh!=null&&sh.passCount==1);
      string mat="Assets/"+stem+".mat";AssetDatabase.CreateAsset(new Material(sh),mat);AssetDatabase.SaveAssets();
      string dest=Path.Combine(output,stem);Directory.CreateDirectory(dest);row.checkpoint="build";
      var result=BuildPipeline.BuildAssetBundles(dest,new[]{new AssetBundleBuild{assetBundleName=stem,assetNames=new[]{path,mat}}},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
      row.checkpoint="check";Errors(sh,row);
      Need(result!=null&&row.errors==0&&!ShaderUtil.ShaderHasError(sh));
      byte[] b=File.ReadAllBytes(Path.Combine(dest,stem));Need(b.Length>0&&b.Length<=64*1024*1024);
      row.bundleSha256=Hash(b);row.compiled=true;
     }catch(Exception){Errors(sh,row);}
    }
    report.complete=report.rows.Count==42;Need(report.complete);rc=0;
   }catch(Exception){}finally{
    File.WriteAllText(Path.Combine(output,"gt-route-compiler-editor.json"),JsonUtility.ToJson(report,true));
    Debug.Log("GT_P05_RANK18_ROUTE_COMPILER_EDITOR complete="+report.complete+" routes="+report.rows.Count+" compiled="+report.rows.Count(x=>x.compiled));EditorApplication.Exit(rc);
   }
  }
 }
}
#endif
