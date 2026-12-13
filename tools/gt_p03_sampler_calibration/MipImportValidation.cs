#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Source-free fixture: same dimensions and shader witness as the actual P03 diagnostic.
public static class MipImportValidation {
    [Serializable] sealed class Safe {
        public string status="INCONCLUSIVE",phase="admission",unityVersion,graphicsBackend,failureType;
        public bool linear,softwareVulkan,qualityRestored,baselineRepeated,authoredOnly;
        public int draws,readbacks,arms,settingsChecks,layers=2,mips=11,width=1024;
        public long bytes;
    }
    static void Need(bool b,string code){if(!b)throw new InvalidOperationException(code);}
    static Color32 Pixel(int l,int m,int x,int y){
        return new Color32((byte)((19+37*m+83*l+17*x+3*y)&255),
            (byte)((7+19*m+59*l+5*x+31*y)&255),
            (byte)((41+61*m+11*l+13*x+9*y)&255),
            (byte)((97+43*m+71*l+7*x+23*y)&255));
    }
    static Texture2DArray Build(){
        var t=new Texture2DArray(1024,1024,2,TextureFormat.RGBA32,true,true);
        try{
            Need(t.mipmapCount==11&&t.depth==2&&t.graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,"TextureShape");
            for(int l=0;l<2;l++)for(int m=0;m<11;m++){
                int n=1024>>m;var p=new Color32[n*n];
                for(int y=0;y<n;y++)for(int x=0;x<n;x++)p[y*n+x]=Pixel(l,m,x,y);
                t.SetPixels32(p,l,m);
            }
            t.Apply(false,false);
            return t;
        }catch{UnityEngine.Object.DestroyImmediate(t);throw;}
    }
    static byte[] Draw(Material mat,Texture2DArray tex,RenderTexture target,Texture2D read,Safe q){
        mat.SetTexture("_GTArray",tex);mat.SetInt("_GTWrapU",(int)tex.wrapModeU);mat.SetInt("_GTWrapV",(int)tex.wrapModeV);
        Need(mat.GetTexture("_GTArray")==tex&&mat.GetInt("_GTWrapU")==(int)tex.wrapModeU&&mat.GetInt("_GTWrapV")==(int)tex.wrapModeV,"Binding");
        var prev=RenderTexture.active;
        try{
            Graphics.Blit(null,target,mat,0);q.draws++;
            RenderTexture.active=target;read.ReadPixels(new Rect(0,0,73,22),0,0,false);read.Apply(false,false);
            byte[] b=read.GetRawTextureData<byte>().ToArray();
            Need(b.Length==73*22*16,"Readback");
            q.bytes+=b.Length;q.readbacks++;return b;
        }finally{RenderTexture.active=prev;}
    }
    static void Execute(Safe q,string output){
        q.unityVersion=Application.unityVersion;q.graphicsBackend=SystemInfo.graphicsDeviceType.ToString();
        q.softwareVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&
            (SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||SystemInfo.graphicsDeviceName.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0);
        q.linear=PlayerSettings.colorSpace==ColorSpace.Linear&&QualitySettings.activeColorSpace==ColorSpace.Linear;
        Need(q.unityVersion=="2021.3.45f2"&&q.softwareVulkan&&q.linear&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.StandaloneLinux64,"Environment");
        Need(SystemInfo.supports2DArrayTextures&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat),"Capabilities");
        q.authoredOnly=true;
        var prevQuality=QualitySettings.anisotropicFiltering;
        Texture2DArray tex=null;RenderTexture target=null;Texture2D read=null;
        var mats=new Material[3];byte[] baseline=null;
        string[] names={"clamp","repeat","mixed","bias_plus","bias_minus","aniso","inline_clamp","inline_repeat","inline_stress","clamp_reset"};
        int[] u={1,0,0,1,1,1,1,0,1,1},v={1,0,1,1,1,1,1,0,1,1};
        int[] bias={0,0,0,1,-1,0,0,0,1,0},aniso={1,1,1,1,1,16,1,1,16,1},shader={0,0,0,0,0,0,1,2,1,0};
        try{
            q.phase="shader";
            string[] paths={"Assets/GTOriginalArraySample.shader","Assets/GTInlineClamp.shader","Assets/GTInlineRepeat.shader"};
            for(int i=0;i<3;i++){
                var s=AssetDatabase.LoadAssetAtPath<Shader>(paths[i]);
                Need(s!=null&&s.isSupported&&!ShaderUtil.ShaderHasError(s),"Shader");
                mats[i]=new Material(s);Need(mats[i].passCount==1&&mats[i].HasProperty("_GTArray"),"ShaderBinding");
            }
            q.phase="fixture";tex=Build();
            target=new RenderTexture(73,22,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            target.useMipMap=false;target.autoGenerateMips=false;target.antiAliasing=1;Need(target.Create(),"Target");
            read=new Texture2D(73,22,TextureFormat.RGBAFloat,false,true);
            q.phase="draw";
            for(int i=0;i<names.Length;i++){
                var quality=aniso[i]>1?AnisotropicFiltering.ForceEnable:AnisotropicFiltering.Disable;
                QualitySettings.anisotropicFiltering=quality;
                tex.filterMode=FilterMode.Bilinear;tex.wrapModeU=(TextureWrapMode)u[i];tex.wrapModeV=(TextureWrapMode)v[i];
                tex.wrapModeW=TextureWrapMode.Clamp;tex.anisoLevel=aniso[i];tex.mipMapBias=bias[i];
                Need(tex.filterMode==FilterMode.Bilinear&&(int)tex.wrapModeU==u[i]&&(int)tex.wrapModeV==v[i]&&tex.anisoLevel==aniso[i]&&tex.mipMapBias==bias[i]&&QualitySettings.anisotropicFiltering==quality,"Settings");
                q.settingsChecks++;
                var a=Draw(mats[shader[i]],tex,target,read,q);var b=Draw(mats[shader[i]],tex,target,read,q);
                Need(a.SequenceEqual(b),"Repeat");
                File.WriteAllBytes(Path.Combine(output,names[i]+".a"),a);
                File.WriteAllBytes(Path.Combine(output,names[i]+".a2"),b);
                if(i==0)baseline=a;
                if(i==names.Length-1)q.baselineRepeated=baseline.SequenceEqual(a);
                q.arms++;
            }
        }finally{
            QualitySettings.anisotropicFiltering=prevQuality;q.qualityRestored=QualitySettings.anisotropicFiltering==prevQuality;
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            if(tex!=null)UnityEngine.Object.DestroyImmediate(tex);
            foreach(var m in mats)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
        }
        Need(q.qualityRestored&&q.arms==10&&q.settingsChecks==10&&q.draws==20&&q.readbacks==20&&q.bytes==20L*73*22*16,"Population");
        q.phase="complete";q.status="OBSERVED_P03_AUTHORED_SAMPLER_CALIBRATION";
    }
    public static void Run(){
        var q=new Safe();int exit=2;
        string output=Path.Combine(Directory.GetParent(Application.dataPath).FullName,"ProbeResults");
        try{Execute(q,output);exit=0;}catch(Exception e){q.failureType=e.GetType().Name;}
        File.WriteAllText(Path.Combine(output,"editor.json"),JsonUtility.ToJson(q,true));
        EditorApplication.Exit(exit);
    }
}
#endif
