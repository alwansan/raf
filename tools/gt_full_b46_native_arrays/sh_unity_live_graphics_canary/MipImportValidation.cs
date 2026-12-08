// Authored Unity editor-only explicit RenderTexture binding calibration.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Side=8;
    static readonly Color Clear=new Color(-1,-2,-3,-4);
    static readonly Vector4 Base=new Vector4(.125f,.25f,.5f,.75f);
    [Serializable] sealed class Case {
        public int index,slot0,slot1;
        public bool draw,readA,readB;
    }
    [Serializable] sealed class Result {
        public string runId,phase="guard";
        public bool guardVerified,vulkan,softwareDevice,linear,shaderImported,shaderNoError,floatFormatExact,mrtSupported,activeRestored;
        public int failureStage;
        public Case[] cases=new Case[10];
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("GT Unity attachment canary");}
    static string Arg(string k){
        var args=Environment.GetCommandLineArgs();var i=Enumerable.Range(0,args.Length).Where(n=>args[n]==k).ToArray();
        Need(i.Length==1&&i[0]+1<args.Length);return args[i[0]+1];
    }
    static void Save(Result r){File.WriteAllText(Path.Combine(Priv,"unity-attachment-result.json"),JsonUtility.ToJson(r,true));}
    static RenderTexture Target(){
        var t=new RenderTexture(Side,Side,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
        t.antiAliasing=1;t.useMipMap=false;t.autoGenerateMips=false;t.filterMode=FilterMode.Point;
        Need(t.Create()&&t.IsCreated()&&t.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat&&!t.sRGB&&t.antiAliasing==1);
        return t;
    }
    static RenderTexture Depth(){
        var t=new RenderTexture(Side,Side,24,RenderTextureFormat.Depth,RenderTextureReadWrite.Linear);
        t.antiAliasing=1;t.useMipMap=false;t.autoGenerateMips=false;
        Need(t.Create()&&t.IsCreated());return t;
    }
    static void Dump(RenderTexture rt,Texture2D cpu,string path){
        var saved=RenderTexture.active;
        try{
            RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,Side,Side),0,0,false);cpu.Apply(false,false);
            byte[] raw=cpu.GetRawTextureData();
            Need(raw!=null&&raw.Length==Side*Side*16);
            using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write))f.Write(raw,0,raw.Length);
        }finally{RenderTexture.active=saved;}
    }
    static void Bind(CommandBuffer cmd,RenderTexture[] targets,RenderTexture depth,int slot0,int slot1) {
        Need(slot0>=0&&slot0<2&&(slot1==-1||slot1>=0&&slot1<2&&slot0!=slot1));
        var colors=slot1==-1
            ?new[]{new RenderTargetIdentifier(targets[slot0])}
            :new[]{new RenderTargetIdentifier(targets[slot0]),new RenderTargetIdentifier(targets[slot1])};
        var load=Enumerable.Repeat(RenderBufferLoadAction.Load,colors.Length).ToArray();
        var store=Enumerable.Repeat(RenderBufferStoreAction.Store,colors.Length).ToArray();
        var binding=new RenderTargetBinding(colors,load,store,new RenderTargetIdentifier(depth),
            RenderBufferLoadAction.DontCare,RenderBufferStoreAction.DontCare);
        cmd.SetRenderTarget(binding);
        cmd.SetViewport(new Rect(0,0,Side,Side));
    }
    static void DrawCase(Result r,Material mat,RenderTexture[] targets,RenderTexture depth,Texture2D cpu,
                         int index,int slot0,int slot1,Vector4 value,bool draw){
        var row=new Case{index=index,slot0=slot0,slot1=slot1,draw=draw};r.cases[index]=row;
        var cmd=new CommandBuffer{name="GT authored explicit attachment"};
        string cap=Path.Combine(Priv,"vktrace"),marker=Path.Combine(cap,"capture.marker");
        Need(Directory.Exists(cap)&&!File.Exists(marker)&&!File.Exists(marker+".tmp"));
        try{
            // Independently clear both physical images, not just the bound output.
            foreach(var t in targets){
                cmd.SetRenderTarget(new RenderTargetIdentifier(t),RenderBufferLoadAction.DontCare,RenderBufferStoreAction.Store);
                cmd.ClearRenderTarget(false,true,Clear);
            }
            Bind(cmd,targets,depth,slot0,slot1);
            if(draw){
                var block=new MaterialPropertyBlock();block.SetVector("_GTValue",value);
                cmd.DrawProcedural(Matrix4x4.identity,mat,0,MeshTopology.Triangles,3,1,block);
            }
            File.WriteAllText(marker+".tmp","case-"+index+"\n");File.Move(marker+".tmp",marker);
            Graphics.ExecuteCommandBuffer(cmd);
            string dir=Path.Combine(Priv,"raw");
            Dump(targets[0],cpu,Path.Combine(dir,"case-"+index+"-a.bin"));row.readA=true;
            Dump(targets[1],cpu,Path.Combine(dir,"case-"+index+"-b.bin"));row.readB=true;
        }finally{if(File.Exists(marker))File.Delete(marker);if(File.Exists(marker+".tmp"))File.Delete(marker+".tmp");cmd.Release();}
    }
    static void Cases(Shader shader,Result r){
        RenderTexture saved=RenderTexture.active;
        RenderTexture a=null,b=null,d=null;Texture2D cpu=null;Material mat=null;
        try{
            r.failureStage=3;
            a=Target();b=Target();d=Depth();cpu=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            r.floatFormatExact=cpu.format==TextureFormat.RGBAFloat&&a.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat&&
                b.graphicsFormat==a.graphicsFormat&&!a.sRGB&&!b.sRGB;Need(r.floatFormatExact);
            mat=new Material(shader);Need(mat.passCount==1&&mat.HasProperty("_GTValue"));
            string raw=Path.Combine(Priv,"raw");Need(!Directory.Exists(raw));Directory.CreateDirectory(raw);
            var targets=new[]{a,b};
            r.failureStage=4;DrawCase(r,mat,targets,d,cpu,0,0,1,Base,false);
            r.failureStage=5;DrawCase(r,mat,targets,d,cpu,1,0,1,Base,true);
            for(int lane=0;lane<4;lane++){
                Vector4 v=Base;v[lane]+=.0625f;
                r.failureStage=6+lane;DrawCase(r,mat,targets,d,cpu,2+lane,0,1,v,true);
            }
            r.failureStage=10;DrawCase(r,mat,targets,d,cpu,6,0,1,Base,true);
            r.failureStage=11;DrawCase(r,mat,targets,d,cpu,7,1,0,Base,true);
            // Unity's public API has no explicit hole at color slot zero here:
            // bind B or A alone at slot zero, leave the other physical image clear.
            r.failureStage=12;DrawCase(r,mat,targets,d,cpu,8,1,-1,Base,true);
            r.failureStage=13;DrawCase(r,mat,targets,d,cpu,9,0,-1,Base,true);
        }finally{
            RenderTexture.active=saved;
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
            if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);
            foreach(var t in new[]{a,b,d})if(t!=null){t.Release();UnityEngine.Object.DestroyImmediate(t);}
            r.activeRestored=RenderTexture.active==saved;
        }
    }
    public static void Run(){
        var r=new Result();int rc=1;
        try{
            r.failureStage=1;r.runId=Arg("-gtMipRunId");
            Need(Arg("-gtMipPrivate")==Priv&&Application.unityVersion=="2021.3.45f2"&&
                Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&
                File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.failureStage=2;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            r.softwareDevice=SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0;
            r.linear=PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear;
            r.mrtSupported=SystemInfo.supportedRenderTargetCount>=2&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat);
            Need(r.vulkan&&r.softwareDevice&&r.linear&&r.mrtSupported);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/AttachmentCanary.shader");
            r.shaderImported=sh!=null&&sh.isSupported;Need(r.shaderImported);
            r.phase="draw";Save(r);Cases(sh,r);
            r.shaderNoError=!ShaderUtil.ShaderHasError(sh);Need(r.shaderNoError&&r.activeRestored);
            r.phase="complete";r.failureStage=0;rc=0;
        }catch(Exception){r.phase="blocked";}
        finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
