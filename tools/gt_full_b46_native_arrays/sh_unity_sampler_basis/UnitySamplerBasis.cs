// Authored-only, same-editor legacy reproduction followed by basis matrix.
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
        public int format,arm,mode,index,stage,quality,aniso,filter,wrap,mips,graphicsFormat;
        public float u,v;
        public float[] actual;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,cleanup,shaderFound,supported,legacyCompleted,qualityRestored;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,compileErrors,initialQuality;
        public int[] initialAniso=new int[2],textureFormats=new int[2];
        public List<Row> rows=new List<Row>();
    }
    static readonly Vector2[] Grid={
        new Vector2(.25f,.25f),new Vector2(.375f,.375f),new Vector2(.625f,.625f),
        new Vector2(.75f,.75f),new Vector2(.375f,.625f),new Vector2(.625f,.375f),
        new Vector2(.25f,.75f),new Vector2(.75f,.25f),new Vector2(.5f,.5f),
        new Vector2(.125f,.875f),new Vector2(.3125f,.6875f),new Vector2(.5f,.25f),new Vector2(.75f,.5f)};
    static readonly Color[] Basis={new Color(1,0,0,0),new Color(0,1,0,0),new Color(0,0,1,0),new Color(0,0,0,1)};
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_sampler_basis_gate");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);
        var r=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())foreach(var p in files){Need(new FileInfo(p).Length<=1024*1024);r.Add(p,Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))));}
        return r;
    }
    static float[] Channels(Color c){return new[]{c.r,c.g,c.b,c.a};}
    static bool Finite(float f){return !float.IsNaN(f)&&!float.IsInfinity(f);}
    static void Draw(Report r){
        Material mat=null;RenderTexture target=null;Texture2D read=null,tex=null;
        var previous=RenderTexture.active;var quality=QualitySettings.anisotropicFiltering;
        r.initialQuality=(int)quality;
        try{
            r.phase="import";
            var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/UnitySamplerBasis.shader");
            r.shaderFound=sh!=null;Need(r.shaderFound);r.supported=sh.isSupported;r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;Need(r.supported&&r.compileErrors==0);
            mat=new Material(sh);Need(mat.passCount==1&&mat.HasProperty("_GTBasis")&&mat.HasProperty("_ProbeUV")&&mat.HasProperty("_ProbeMode")&&mat.HasProperty("_ProbeStage"));
            Need(SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBA32)&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat));
            target=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(target.Create());
            read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
            r.phase="draw";
            for(int fmt=0;fmt<2;fmt++){
                QualitySettings.anisotropicFiltering=quality;
                tex=new Texture2D(2,2,fmt==0?TextureFormat.RGBAFloat:TextureFormat.RGBA32,false,true);
                tex.wrapMode=TextureWrapMode.Clamp;
                tex.SetPixels(Basis);tex.Apply(false,false);
                var upload=tex.GetPixels();Need(upload.Length==4&&upload.Select((p,i)=>Channels(p).SequenceEqual(Channels(Basis[i]))).All(x=>x));
                Need(tex.mipmapCount==1&&tex.width==2&&tex.height==2);
                Need(tex.graphicsFormat==(fmt==0?UnityEngine.Experimental.Rendering.GraphicsFormat.R32G32B32A32_SFloat:UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm));
                int initial=tex.anisoLevel;r.initialAniso[fmt]=initial;r.textureFormats[fmt]=(int)tex.graphicsFormat;
                mat.SetTexture("_GTBasis",tex);
                for(int arm=0;arm<8;arm++){
                    // Default -> Disable -> Default, Enable level1 -> level16 -> level1,
                    // ForceEnable level16 -> Default. No other authored resource changes.
                    var q=(arm==1)?AnisotropicFiltering.Disable:(arm>=3&&arm<=5)?AnisotropicFiltering.Enable:arm==6?AnisotropicFiltering.ForceEnable:quality;
                    int level=(arm==4||arm==6)?16:(arm==3||arm==5)?1:initial;
                    QualitySettings.anisotropicFiltering=q;
                    tex.anisoLevel=level;
                    Need(QualitySettings.anisotropicFiltering==q&&tex.anisoLevel==level);
                    for(int mode=0;mode<5;mode++){
                        // Inline point runs with a bilinear texture; inline linear with a point texture.
                        var filter=(mode==1||mode==2)?FilterMode.Bilinear:FilterMode.Point;
                        tex.filterMode=filter;Need(tex.filterMode==filter&&mat.GetTexture("_GTBasis")==tex);
                        mat.SetFloat("_ProbeMode",mode);
                        for(int index=0;index<Grid.Length;index++){
                            var uv=Grid[index];mat.SetVector("_ProbeUV",new Vector4(uv.x,uv.y,0,0));
                            for(int stage=0;stage<2;stage++){
                                mat.SetFloat("_ProbeStage",stage);
                                RenderTexture.active=target;GL.Clear(false,true,new Color(-99,-99,-99,-99));Graphics.Blit(null,target,mat,0);
                                RenderTexture.active=target;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
                                var value=Channels(read.GetPixel(0,0));Need(value.All(Finite));
                                r.rows.Add(new Row{format=fmt,arm=arm,mode=mode,index=index,stage=stage,quality=(int)QualitySettings.anisotropicFiltering,aniso=tex.anisoLevel,filter=(int)tex.filterMode,wrap=(int)tex.wrapMode,mips=tex.mipmapCount,graphicsFormat=(int)tex.graphicsFormat,u=uv.x,v=uv.y,actual=value});
                            }
                        }
                    }
                }
                UnityEngine.Object.DestroyImmediate(tex);tex=null;
            }
            r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;Need(r.compileErrors==0&&r.rows.Count==2080);r.phase="complete";
        }finally{
            QualitySettings.anisotropicFiltering=quality;r.qualityRestored=QualitySettings.anisotropicFiltering==quality;
            RenderTexture.active=previous;
            if(tex!=null)UnityEngine.Object.DestroyImmediate(tex);
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&r.projectColorSpace==1&&r.activeColorSpace==1);
            Need(SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0&&Environment.GetEnvironmentVariable("VK_ICD_FILENAMES")=="/usr/share/vulkan/icd.d/lvp_icd.x86_64.json");
            before=Snapshot();
            r.phase="legacy";LegacySamplerGrid.Run();
            r.legacyCompleted=File.Exists(Path.Combine(Priv,"legacy-result.json"));Need(r.legacyCompleted);
            Draw(r);
        }catch(Exception){}finally{
            if(before!=null)try{var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));r.changedFiles=after.Keys.Count(p=>before.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;}catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"basis-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup&&r.qualityRestored?0:1);}
        }
    }
}
