// Authored-only independent texture sample grid and exact load witness.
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
    [Serializable] sealed class Row {
        public int seed,mode,index,quality,anisoA,anisoB,filterA,filterB;
        public float u,v;
        public bool finite;
        public float[] actual;
    }
    [Serializable] sealed class Upload {
        public int seed,texture,pixel;
        public float[] actual;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,cleanup,shaderFound,supported,propertyNames,floatTextureSupported;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,compileErrors,initialQuality,initialAnisoA,initialAnisoB;
        public bool qualityRestored;
        public List<Row> rows=new List<Row>();
        public List<Upload> uploads=new List<Upload>();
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
    static float[] Channels(Vector4 v){return new[]{v.x,v.y,v.z,v.w};}
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static void Draw(Report r){
        Material m=null;RenderTexture target=null;Texture2D read=null;var old=RenderTexture.active;
        var tex=new Texture2D[2];var oldQuality=QualitySettings.anisotropicFiltering;
        try{
            r.phase="import";
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/SamplerAnisoProbe.shader");
            r.shaderFound=sh!=null;Need(r.shaderFound);r.supported=sh.isSupported;r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;Need(r.supported&&r.compileErrors==0);
            m=new Material(sh);Need(m.passCount==1);
            r.propertyNames=m.HasProperty("_GTAuthoredTexA")&&m.HasProperty("_GTAuthoredTexB")&&m.HasProperty("_ProbeUV")&&m.HasProperty("_ProbeMode");Need(r.propertyNames);
            r.floatTextureSupported=SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat);Need(r.floatTextureSupported);
            for(int i=0;i<2;i++){
                tex[i]=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);tex[i].wrapMode=TextureWrapMode.Clamp;
            }
            r.initialQuality=(int)oldQuality;r.initialAnisoA=tex[0].anisoLevel;r.initialAnisoB=tex[1].anisoLevel;
            target=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(target.Create());
            read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
            var centers=new[]{new Vector2(.25f,.25f),new Vector2(.75f,.25f),new Vector2(.25f,.75f),new Vector2(.75f,.75f)};
            var grid=new[]{new Vector2(.25f,.25f),new Vector2(.375f,.375f),new Vector2(.625f,.625f),new Vector2(.75f,.75f),new Vector2(.375f,.625f),new Vector2(.625f,.375f),new Vector2(.25f,.75f),new Vector2(.75f,.25f)};
            r.phase="draw";
            foreach(int k in new[]{0,7}){
                for(int i=0;i<2;i++){
                    tex[i].SetPixels(Pixels(i,k));tex[i].Apply(false,false);
                    var got=tex[i].GetPixels();Need(got.Length==4);
                    for(int j=0;j<4;j++){var z=Channels(got[j]);Need(z.All(Finite));r.uploads.Add(new Upload{seed=k,texture=i,pixel=j,actual=z});}
                }
                m.SetTexture("_GTAuthoredTexA",tex[0]);m.SetTexture("_GTAuthoredTexB",tex[1]);
                for(int mode=0;mode<8;mode++){
                    var uv=grid;
                    QualitySettings.anisotropicFiltering=mode==0||mode==7?oldQuality:
                        mode==1||mode==5||mode==6?AnisotropicFiltering.Disable:
                        mode==4?AnisotropicFiltering.ForceEnable:AnisotropicFiltering.Enable;
                    int level=mode==0||mode==7?-1:mode==3||mode==4?8:1;
                    tex[0].anisoLevel=level<0?r.initialAnisoA:level;
                    tex[1].anisoLevel=level<0?r.initialAnisoB:level;
                    tex[0].filterMode=tex[1].filterMode=mode==5||mode==6?FilterMode.Point:FilterMode.Bilinear;
                    m.SetFloat("_ProbeMode",mode==5?1f:mode==6?2f:0f);
                    for(int j=0;j<uv.Length;j++){
                        m.SetVector("_ProbeUV",new Vector4(uv[j].x,uv[j].y,0,0));
                        RenderTexture.active=target;GL.Clear(false,true,new Color(-99,-99,-99,-99));Graphics.Blit(null,target,m,0);
                        RenderTexture.active=target;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
                        var z=Channels(read.GetPixel(0,0));bool finite=z.All(Finite);
                        r.rows.Add(new Row{seed=k,mode=mode,index=j,u=uv[j].x,v=uv[j].y,quality=(int)QualitySettings.anisotropicFiltering,anisoA=tex[0].anisoLevel,anisoB=tex[1].anisoLevel,filterA=(int)tex[0].filterMode,filterB=(int)tex[1].filterMode,finite=finite,actual=z.Select(x=>Finite(x)?x:-999f).ToArray()});
                    }
                }
            }
            r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;r.phase="complete";
        }catch(Exception){}finally{
            QualitySettings.anisotropicFiltering=oldQuality;r.qualityRestored=QualitySettings.anisotropicFiltering==oldQuality;
            RenderTexture.active=old;
            if(m!=null)UnityEngine.Object.DestroyImmediate(m);
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
            foreach(var t in tex)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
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
            if(r.phase=="complete"&&r.qualityRestored)PointResourceDrawProbe.Run();
        }catch(Exception){}finally{
            if(before!=null)try{var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup&&r.qualityRestored?0:1);}
        }
    }
}
