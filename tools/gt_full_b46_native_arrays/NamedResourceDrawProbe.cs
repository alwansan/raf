// Authored-only texture/sampler/constant-buffer named binding draw witness.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Seeds=8, Modes=6;
    const float Tol=0.0005f;
    [Serializable] sealed class Row {
        public int mode,draws,finiteChannels,matchedChannels,vertexMatched,fragmentMatched,changedExpected,changedObserved,restoredChannels;
        public float maxError;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,cleanup,shaderFound,supported,propertyNames,constantBufferSupported,floatTextureSupported;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,compileErrors;
        public Row[] rows=Enumerable.Range(0,Modes).Select(i=>new Row{mode=i}).ToArray();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_resource_draw_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);
        var r=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())foreach(var p in files){Need(new FileInfo(p).Length<=1024*1024);r.Add(p,Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))));}
        return r;
    }
    static Color[] Pixels(int tex,int seed){
        return Enumerable.Range(0,4).Select(p=>new Color(
            0.09f+tex*0.39f+p*0.07f+seed*0.003f,
            0.14f+tex*0.32f+p*0.06f+seed*0.004f,
            0.18f+tex*0.26f+p*0.05f+seed*0.005f,
            0.23f+tex*0.21f+p*0.04f+seed*0.006f)).ToArray();
    }
    static Vector4 Tint(int n,int k){return new Vector4(0.29f+n*0.43f+k*0.004f,0.36f+n*0.35f+k*0.005f,0.43f+n*0.27f+k*0.006f,0.5f+n*0.19f+k*0.007f);}
    static Vector4 Sample(Color[] p,bool linear){
        if(!linear)return (Vector4)p[0];
        return 0.5625f*(Vector4)p[0]+0.1875f*(Vector4)p[1]+0.1875f*(Vector4)p[2]+0.0625f*(Vector4)p[3];
    }
    static Vector4 Expected(Color[][] p,Vector4[] t,int mode){
        int a=(mode==1||mode==3)?1:0,b=1-a,ca=(mode==2||mode==3)?1:0,cb=1-ca;
        bool reverse=mode==4;
        var x=Sample(p[a],(a==1)^reverse);var y=Sample(p[b],(b==1)^reverse);
        return new Vector4(x.x*t[ca].x,y.y*t[cb].y,x.z*t[ca].z,y.w*t[cb].w);
    }
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static void Draw(Report r){
        Material m=null;RenderTexture target=null;Texture2D read=null;var old=RenderTexture.active;
        var tex=new Texture2D[2];var buffers=new ComputeBuffer[2];
        try{
            r.phase="import";
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/NamedResourceDrawProbe.shader");
            r.shaderFound=sh!=null;Need(r.shaderFound);r.supported=sh.isSupported;r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;Need(r.supported&&r.compileErrors==0);
            m=new Material(sh);Need(m.passCount==1);
            r.propertyNames=m.HasProperty("_GTAuthoredTexA")&&m.HasProperty("_GTAuthoredTexB");Need(r.propertyNames);
            r.constantBufferSupported=SystemInfo.supportsComputeShaders;
            r.floatTextureSupported=SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat);
            Need(r.constantBufferSupported&&r.floatTextureSupported);
            for(int i=0;i<2;i++){
                tex[i]=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);tex[i].wrapMode=TextureWrapMode.Clamp;
                buffers[i]=new ComputeBuffer(1,16,ComputeBufferType.Constant);
            }
            target=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(target.Create());
            read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);r.phase="draw";
            for(int k=0;k<Seeds;k++){
                var p=new[]{Pixels(0,k),Pixels(1,k)};var tint=new[]{Tint(0,k),Tint(1,k)};
                for(int i=0;i<2;i++){tex[i].SetPixels(p[i]);tex[i].Apply(false,false);buffers[i].SetData(new[]{tint[i]});}
                Vector4 baseline=Expected(p,tint,0),actualBase=Vector4.zero;
                for(int mode=0;mode<Modes;mode++){
                    var q=r.rows[mode];bool reverse=mode==4;
                    tex[0].filterMode=reverse?FilterMode.Bilinear:FilterMode.Point;
                    tex[1].filterMode=reverse?FilterMode.Point:FilterMode.Bilinear;
                    int a=(mode==1||mode==3)?1:0,ca=(mode==2||mode==3)?1:0;
                    m.SetTexture("_GTAuthoredTexA",tex[a]);m.SetTexture("_GTAuthoredTexB",tex[1-a]);
                    m.SetConstantBuffer("GTAuthoredBlockA",buffers[ca],0,16);
                    m.SetConstantBuffer("GTAuthoredBlockB",buffers[1-ca],0,16);
                    Need(m.GetTexture("_GTAuthoredTexA")==tex[a]&&m.GetTexture("_GTAuthoredTexB")==tex[1-a]);
                    RenderTexture.active=target;GL.Clear(false,true,new Color(-99,-99,-99,-99));Graphics.Blit(null,target,m,0);
                    RenderTexture.active=target;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
                    Vector4 actual=read.GetPixel(0,0),want=Expected(p,tint,mode);
                    for(int c=0;c<4;c++){
                        if(!Finite(actual[c]))continue;
                        q.finiteChannels++;float err=Math.Abs(actual[c]-want[c]);q.maxError=Math.Max(q.maxError,err);
                        if(err<=Tol){q.matchedChannels++;if(c<2)q.vertexMatched++;else q.fragmentMatched++;}
                        if(mode>0&&mode<5&&Math.Abs(want[c]-baseline[c])>0.005f){
                            q.changedExpected++;if(err<=Tol&&Math.Abs(actual[c]-actualBase[c])>0.005f)q.changedObserved++;
                        }
                        if(mode==5&&err<=Tol&&Math.Abs(actual[c]-actualBase[c])<=Tol)q.restoredChannels++;
                    }
                    if(mode==0)actualBase=actual;q.draws++;
                }
            }
            r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;r.phase="complete";
        }catch(Exception){}finally{
            RenderTexture.active=old;
            if(m!=null)UnityEngine.Object.DestroyImmediate(m);
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
            foreach(var t in tex)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            foreach(var b in buffers)if(b!=null)b.Release();
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            before=Snapshot();Draw(r);
        }catch(Exception){}finally{
            if(before!=null)try{var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
}
