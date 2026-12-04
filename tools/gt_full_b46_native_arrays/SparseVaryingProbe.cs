// Source-free sparse varying GPU witness. Separate shaders isolate compiler rejection.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row {
        public int mode,passes,compileErrors,samples,channels,mismatchChannels,otherDistinguished,alternateMatches;
        public float maxError;
        public bool shaderFound,supported,finite,complete;
        public string phase="not_entered";
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,cleanup;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles;
        public Row[] rows=Enumerable.Range(0,4).Select(i=>new Row{mode=i}).ToArray();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_sparse_varying_gate");}
    static string Arg(string k){
        var a=Environment.GetCommandLineArgs();var hits=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(hits.Length==1&&hits[0]+1<a.Length);return a[hits[0]+1];
    }
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);
        var r=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())foreach(var p in files){
            Need(new FileInfo(p).Length<=1024*1024);r.Add(p,Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))));
        }
        return r;
    }
    static float Error(Vector4 a,Vector4 b){
        float e=0;for(int i=0;i<4;i++)e=Math.Max(e,Math.Abs(a[i]-b[i]));return e;
    }
    static void Observe(Row q){
        Material mat=null;RenderTexture target=null;Texture2D read=null;var old=RenderTexture.active;
        try{
            q.phase="import";
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/SparseVarying"+q.mode+".shader");
            q.shaderFound=shader!=null;
            if(shader==null)return;
            q.supported=shader.isSupported;
            q.compileErrors=ShaderUtil.ShaderHasError(shader)?1:0;
            if(!q.supported||q.compileErrors!=0)return;
            mat=new Material(shader);q.passes=mat.passCount;Need(q.passes==1);
            target=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            Need(target.Create());
            read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
            q.phase="draw_readback";q.finite=true;
            for(int k=0;k<16;k++){
                var a=new Vector4(0.05f+k*0.011f,0.21f+k*0.009f,0.32f-k*0.007f,0.45f+k*0.008f);
                var b=new Vector4(0.89f-k*0.012f,0.76f-k*0.009f,0.59f+k*0.006f,0.12f+k*0.005f);
                var want=q.mode==0?0.25f*a+0.75f*b:(q.mode==3?a:b);
                var alternative=q.mode==0?0.25f*b+0.75f*a:(q.mode==3?b:a);
                Need(Error(want,alternative)>0.1f);
                mat.SetVector("_First",a);mat.SetVector("_Second",b);
                RenderTexture.active=target;GL.Clear(false,true,new Color(-99,-99,-99,-99));
                Graphics.Blit(null,target,mat,0);
                RenderTexture.active=target;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
                Vector4 actual=read.GetPixel(0,0);
                bool finite=true;
                for(int c=0;c<4;c++){
                    float v=actual[c];
                    if(float.IsNaN(v)||float.IsInfinity(v)){finite=false;q.finite=false;q.mismatchChannels++;continue;}
                    float err=Math.Abs(v-want[c]);q.maxError=Math.Max(q.maxError,err);
                    if(err>0.0005f)q.mismatchChannels++;
                    q.channels++;
                }
                if(finite&&Error(actual,want)<=0.0005f&&Error(actual,alternative)>0.1f)q.otherDistinguished++;
                if(finite&&Error(actual,alternative)<=0.0005f)q.alternateMatches++;
                q.samples++;
            }
            q.compileErrors=ShaderUtil.ShaderHasError(shader)?1:0;
            q.phase="complete";q.complete=true;
        }catch(Exception){}finally{
            RenderTexture.active=old;
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            before=Snapshot();r.phase="observations";foreach(var q in r.rows)Observe(q);r.phase="complete";
        }catch(Exception){}finally{
            if(before!=null)try{
                var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));
                r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));
                r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);
                r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;
            }catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
}
