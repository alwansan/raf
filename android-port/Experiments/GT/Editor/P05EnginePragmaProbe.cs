// Authored public-keyword compiler witnesses. No original shader program is imported.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
 public static class P05EnginePragmaProbe {
  [Serializable] sealed class PassRequest { public int index; public string[] names; public int[] paired,projected; }
  [Serializable] sealed class Requests { public PassRequest[] passes; }
  [Serializable] sealed class Row {
   public int passIndex,arm,mask,observedMask=-1;
   public bool preprocessSuccess,markerComplete,markerExact,compileSuccess,nonemptyBinary,errors,exception,importError;
  }
  [Serializable] sealed class Receipt {
   public string unityVersion,requestSha256;
   public bool androidVulkanOnly,complete;
   public List<Row> rows=new List<Row>();
  }
  static readonly HashSet<string> Public=new HashSet<string>("DIRECTIONAL POINT SPOT POINT_COOKIE DIRECTIONAL_COOKIE LIGHTPROBE_SH LIGHTMAP_ON DIRLIGHTMAP_COMBINED DYNAMICLIGHTMAP_ON LIGHTMAP_SHADOW_MIXING SHADOWS_SHADOWMASK SHADOWS_SCREEN SHADOWS_DEPTH SHADOWS_CUBE SHADOWS_SOFT VERTEXLIGHT_ON INSTANCING_ON UNITY_HDR_ON FOG_LINEAR FOG_EXP FOG_EXP2".Split(' '));
  static void Need(bool x){if(!x)throw new InvalidOperationException("P05PragmaProbeGuard");}
  public static void Run(){
   var r=new Receipt{unityVersion=Application.unityVersion};
   string root=Directory.GetParent(Application.dataPath).FullName;
   string output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);
   int rc=1;
   try{
    Need(r.unityVersion=="2021.3.45f2");
    byte[] bytes=File.ReadAllBytes(Path.Combine(root,"GTKeywordRequests.json"));Need(bytes.Length>0&&bytes.Length<=16384);
    using(var hash=SHA256.Create())r.requestSha256=BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    var req=JsonUtility.FromJson<Requests>(System.Text.Encoding.UTF8.GetString(bytes));
    Need(req!=null&&req.passes!=null&&req.passes.Length<=3&&req.passes.Select(x=>x.index).Distinct().Count()==req.passes.Length);
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
    r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
    Need(r.androidVulkanOnly);
    foreach(var p in req.passes){
     Need(p.index>=0&&p.index<3&&p.names!=null&&p.names.Length==new[]{5,5,3}[p.index]&&p.names.Distinct().Count()==p.names.Length&&p.names.All(x=>Public.Contains(x)));
     for(int arm=0;arm<2;arm++){
      string path="Assets/P05Pragma"+p.index+"_"+arm+".shader";
      AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
      var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(shader!=null);
      bool importError=ShaderUtil.ShaderHasError(shader);
      var data=ShaderUtil.GetShaderData(shader);Need(data.SerializedSubshaderCount==1);
      var sub=data.GetSerializedSubshader(0);Need(sub!=null&&sub.PassCount==1);
      var pass=sub.GetPass(0);
      for(int mask=0;mask<(1<<p.names.Length);mask++){
       var q=new Row{passIndex=p.index,arm=arm,mask=mask,importError=importError};r.rows.Add(q);
       try{
        string[] keywords=p.names.Where((k,i)=>(mask&(1<<i))!=0).ToArray();
        var pp=pass.PreprocessVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,true);
        q.preprocessSuccess=pp.Success;q.errors=pp.Messages!=null&&pp.Messages.Any(x=>x.severity==ShaderCompilerMessageSeverity.Error);
        string text=pp.PreprocessedCode??"";Need(text.Length<=8*1024*1024);
        var marks=Regex.Matches(text,@"\bgt_kw_bit_([0-4])_([01])\b").Cast<Match>().Select(x=>x.Value).Distinct().ToArray();
        int got=0;bool complete=marks.Length==p.names.Length;
        for(int i=0;i<p.names.Length;i++){bool z=marks.Contains("gt_kw_bit_"+i+"_0"),one=marks.Contains("gt_kw_bit_"+i+"_1");complete&=z!=one;if(one)got|=1<<i;}
        q.markerComplete=pp.Success&&complete;if(q.markerComplete){q.observedMask=got;q.markerExact=got==mask;}
        var c=pass.CompileVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,false);
        q.compileSuccess=c.Success;q.errors|=c.Messages!=null&&c.Messages.Any(x=>x.severity==ShaderCompilerMessageSeverity.Error);
        q.nonemptyBinary=c.ShaderData!=null&&c.ShaderData.Length>0&&c.ShaderData.Length<=8*1024*1024;
       }catch(Exception){q.exception=true;}
      }
     }
    }
    r.complete=true;rc=0;
   }catch(Exception){}finally{
    File.WriteAllText(Path.Combine(output,"gt-pragma-editor-private.json"),JsonUtility.ToJson(r,true));
    Debug.Log("GT_P05_ENGINE_PRAGMA_EDITOR rows="+r.rows.Count+" complete="+r.complete);
    EditorApplication.Exit(rc);
   }
  }
 }
}
