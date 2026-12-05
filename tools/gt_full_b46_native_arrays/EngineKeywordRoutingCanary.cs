// Authored source-free Unity keyword API and Vulkan pixel canary.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const string Local="GT_ROUTE_LOCAL_A", Global="GT_ROUTE_GLOBAL_B";
    static readonly string[] Public={"DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON"};
    static readonly string[] Authored={Local,Global};
    static readonly int[] EngineMasks={0,1,3,5,7,9,11,17,19,21};
    [Serializable] sealed class Row {
        public int pass,requestedMask,observedMask=-1,markerCount;
        public bool preprocessSuccess,markerComplete,markerExact,compileSuccess,nonemptyBinary,errors,exception;
    }
    [Serializable] sealed class Draw {
        public int requestedMask,observedMask=-1,pixels,pixelsExact;
        public bool completed,keywordStateExact,exception;
    }
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard";
        public bool sourceFree=true,guardVerified,vulkan,linear,shaderImported,shaderImportHasError,globalRestored;
        public int serializedPasses;
        public List<Row> rows=new List<Row>();
        public List<Draw> draws=new List<Draw>();
    }
    static void Need(bool v){if(!v)throw new InvalidOperationException("GT_engine_keyword_canary");}
    static string Arg(string k){
        var a=Environment.GetCommandLineArgs();var h=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(h.Length==1&&h[0]+1<a.Length);return a[h[0]+1];
    }
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"engine-keyword-result.json"),JsonUtility.ToJson(r,true));}
    static void Observe(ShaderData.Pass pass,int p,string[] names,int mask,Receipt r){
        var row=new Row{pass=p,requestedMask=mask};r.rows.Add(row);
        try{
            string[] keywords=names.Where((k,i)=>(mask&(1<<i))!=0).ToArray();
            var pp=pass.PreprocessVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,true);
            row.preprocessSuccess=pp.Success;
            row.errors=pp.Messages!=null&&pp.Messages.Any(x=>x.severity==ShaderCompilerMessageSeverity.Error);
            var t=pp.PreprocessedCode??"";Need(t.Length<=8*1024*1024);
            var ms=Regex.Matches(t,@"\bgt_kw_bit_([0-4])_([01])\b").Cast<Match>().Select(x=>x.Value).Distinct().ToArray();
            row.markerCount=ms.Length;int got=0;bool complete=ms.Length==names.Length;
            for(int i=0;i<names.Length;i++){
                bool z=ms.Contains("gt_kw_bit_"+i+"_0"),o=ms.Contains("gt_kw_bit_"+i+"_1");
                complete&=z!=o;if(o)got|=1<<i;
            }
            row.markerComplete=pp.Success&&complete;
            if(row.markerComplete){row.observedMask=got;row.markerExact=got==mask;}
            var result=pass.CompileVariant(ShaderType.Vertex,keywords,ShaderCompilerPlatform.Vulkan,BuildTarget.Android,false);
            row.compileSuccess=result.Success;
            row.errors|=result.Messages!=null&&result.Messages.Any(x=>x.severity==ShaderCompilerMessageSeverity.Error);
            row.nonemptyBinary=result.ShaderData!=null&&result.ShaderData.Length>0&&result.ShaderData.Length<=8*1024*1024;
        }catch(Exception){row.exception=true;}finally{Save(r);}
    }
    static bool Channel(byte v,bool bit){return bit?v>=254:v<=1;}
    static void DrawCases(Shader sh,Receipt r){
        bool old=Shader.IsKeywordEnabled(Global);
        var oldRt=RenderTexture.active;Material m=null;RenderTexture rt=null;Texture2D cpu=null;
        try{
            m=new Material(sh);rt=new RenderTexture(4,4,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
            rt.filterMode=FilterMode.Point;Need(rt.Create());
            cpu=new Texture2D(4,4,TextureFormat.RGBA32,false,true);
            foreach(int mask in new[]{0,1,3,2,0}){
                var q=new Draw{requestedMask=mask};r.draws.Add(q);
                try{
                    if((mask&1)!=0)m.EnableKeyword(Local);else m.DisableKeyword(Local);
                    if((mask&2)!=0)Shader.EnableKeyword(Global);else Shader.DisableKeyword(Global);
                    q.keywordStateExact=m.IsKeywordEnabled(Local)==((mask&1)!=0)&&Shader.IsKeywordEnabled(Global)==((mask&2)!=0);
                    Graphics.Blit(Texture2D.blackTexture,rt,m,1);
                    RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,4,4),0,0,false);cpu.Apply(false,false);
                    var px=cpu.GetPixels32();q.pixels=px.Length;
                    foreach(var x in px)if(Channel(x.r,(mask&1)!=0)&&Channel(x.g,(mask&2)!=0)&&Channel(x.b,false)&&Channel(x.a,true))q.pixelsExact++;
                    if(px.Length==16){
                        int decoded=(px[0].r>=254?1:0)|(px[0].g>=254?2:0);
                        if(px.All(x=>Channel(x.r,(decoded&1)!=0)&&Channel(x.g,(decoded&2)!=0)&&Channel(x.b,false)&&Channel(x.a,true)))q.observedMask=decoded;
                    }
                    q.completed=true;
                }catch(Exception){q.exception=true;}finally{Save(r);}
            }
        }finally{
            RenderTexture.active=oldRt;
            if(old)Shader.EnableKeyword(Global);else Shader.DisableKeyword(Global);
            r.globalRestored=Shader.IsKeywordEnabled(Global)==old;
            if(m!=null)UnityEngine.Object.DestroyImmediate(m);
            if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
        }
    }
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            r.linear=(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1;Need(r.vulkan&&r.linear);
            r.phase="shader_import";Save(r);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/EngineKeywordRoutingCanary.shader");
            r.shaderImported=sh!=null;Need(r.shaderImported);
            r.shaderImportHasError=ShaderUtil.ShaderHasError(sh);
            var data=ShaderUtil.GetShaderData(sh);Need(data.SerializedSubshaderCount==1);
            var sub=data.GetSerializedSubshader(0);Need(sub!=null);r.serializedPasses=sub.PassCount;Need(r.serializedPasses==3);
            r.phase="compiler_routes";Save(r);
            for(int i=0;i<32;i++)Observe(sub.GetPass(0),0,Public,i,r);
            for(int i=0;i<4;i++)Observe(sub.GetPass(1),1,Authored,i,r);
            foreach(int i in EngineMasks)Observe(sub.GetPass(2),2,Public,i,r);
            r.phase="authored_runtime_pixels";Save(r);DrawCases(sh,r);
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
