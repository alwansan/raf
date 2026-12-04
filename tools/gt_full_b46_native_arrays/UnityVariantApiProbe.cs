// Source-free API calibration; private binary blobs are never published.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row {
        public int target,route,stage,external,preprocessLength,markerCount,byteCount,errors;
        public bool preprocessSuccess,markerExact,compileSuccess,exception;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,editorVulkan,shaderScope;
        public List<Row> rows=new List<Row>();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_api_calibration");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};
        try{
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.editorVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.editorVulkan);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/UnityVariantApiProbe.shader");
            Need(shader!=null&&!ShaderUtil.ShaderHasError(shader)&&shader.isSupported);
            var data=ShaderUtil.GetShaderData(shader);Need(data.SerializedSubshaderCount==1);
            var sub=data.GetSerializedSubshader(0);Need(sub!=null&&sub.PassCount==1);
            var pass=sub.GetPass(0);Need(pass!=null&&shader.keywordSpace.FindKeyword("GT_API_ALTERNATE").isValid);
            r.shaderScope=true;r.phase="observations";
            for(int t=0;t<2;t++)for(int k=0;k<2;k++)for(int s=0;s<2;s++)for(int e=0;e<2;e++){
                var q=new Row{target=t,route=k,stage=s,external=e};r.rows.Add(q);
                var target=t==0?BuildTarget.Android:BuildTarget.StandaloneLinux64;
                var stage=s==0?ShaderType.Vertex:ShaderType.Fragment;
                var keys=k==0?new string[0]:new[]{"GT_API_ALTERNATE"};
                try{
                    var pp=pass.PreprocessVariant(stage,keys,ShaderCompilerPlatform.Vulkan,target,true);
                    q.preprocessSuccess=pp.Success;
                    var text=pp.PreprocessedCode??"";Need(text.Length<=1024*1024);q.preprocessLength=text.Length;
                    var matches=Regex.Matches(text,@"\bgt_api_marker_[01]\b").Cast<Match>().Select(x=>x.Value).Distinct().ToArray();
                    q.markerCount=matches.Length;q.markerExact=matches.Length==1&&matches[0]=="gt_api_marker_"+k;
                    q.errors+=pp.Messages==null?0:pp.Messages.Count(m=>m.severity==ShaderCompilerMessageSeverity.Error);
                    var v=pass.CompileVariant(stage,keys,ShaderCompilerPlatform.Vulkan,target,e==1);
                    q.compileSuccess=v.Success;
                    q.errors+=v.Messages==null?0:v.Messages.Count(m=>m.severity==ShaderCompilerMessageSeverity.Error);
                    var bytes=v.ShaderData??new byte[0];Need(bytes.Length<=16*1024*1024);q.byteCount=bytes.Length;
                    if(bytes.Length>0)File.WriteAllBytes(Path.Combine(Priv,"api-"+t+k+s+e+".bin"),bytes);
                }catch(Exception){q.exception=true;}
            }
            r.phase="complete";
        }catch(Exception){}finally{
            try{File.WriteAllText(Path.Combine(Priv,"api-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"?0:2);}
        }
    }
}
