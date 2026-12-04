// Source-free numerical GPU witness for original packed sampler state words 84/85.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation
{
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row {
        public int textureDefault,stage,stateWord,samples,channels,mismatchChannels,filterDistinguishing,wrapDistinguishing;
        public float maxError;
        public bool finite,complete;
        public string phase="not_entered";
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,arraySupported,shaderSupported,cleanup;
        public int projectColorSpace,activeColorSpace,addedFiles,missingFiles,changedFiles,passCount;
        public Row[] rows=Enumerable.Range(0,8).Select(i=>new Row{textureDefault=i/4,stage=(i/2)%2,stateWord=84+i%2}).ToArray();
    }
    static readonly Vector2[] Queries={
        new Vector2(-0.125f,0.375f),new Vector2(1.125f,0.625f),
        new Vector2(0.375f,-0.125f),new Vector2(0.625f,1.125f),
        new Vector2(0.23f,0.37f),new Vector2(0.61f,0.71f),
        new Vector2(0.125f,0.125f),new Vector2(0.875f,0.875f)
    };
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_inline_sampler_gate");}
    static string Arg(string k){
        var a=Environment.GetCommandLineArgs();var hits=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();
        Need(hits.Length==1&&hits[0]+1<a.Length);return a[hits[0]+1];
    }
    static Dictionary<string,string> Snapshot(){
        var files=Directory.GetFiles(Application.dataPath,"*",SearchOption.AllDirectories);Need(files.Length<=128);
        var r=new Dictionary<string,string>(StringComparer.Ordinal);
        using(var sha=SHA256.Create())foreach(var p in files){Need(new FileInfo(p).Length<=1024*1024);r.Add(p,Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))));}
        return r;
    }
    static Color32 Texel(int x,int y,int l,int m){
        return new Color32((byte)(13+41*x+19*y+29*l+17*m),
                           (byte)(23+13*x+43*y+31*l+11*m),
                           (byte)(211-31*x-17*y-23*l-7*m),
                           (byte)(29+11*x+23*y+41*l+13*m));
    }
    static int Address(int x,int n,bool clamp){return clamp?Mathf.Clamp(x,0,n-1):((x%n)+n)%n;}
    static Vector4 Read(int x,int y,int l,int m,bool clamp){
        int n=4>>m;var c=Texel(Address(x,n,clamp),Address(y,n,clamp),l,m);
        return new Vector4(c.r/255f,c.g/255f,c.b/255f,c.a/255f);
    }
    static Vector4 Expected(Vector2 uv,int l,int m,bool linear,bool clamp){
        int n=4>>m;
        if(!linear)return Read(Mathf.FloorToInt(uv.x*n),Mathf.FloorToInt(uv.y*n),l,m,clamp);
        float x=uv.x*n-0.5f,y=uv.y*n-0.5f;int ix=Mathf.FloorToInt(x),iy=Mathf.FloorToInt(y);
        return Vector4.Lerp(Vector4.Lerp(Read(ix,iy,l,m,clamp),Read(ix+1,iy,l,m,clamp),x-ix),
                            Vector4.Lerp(Read(ix,iy+1,l,m,clamp),Read(ix+1,iy+1,l,m,clamp),x-ix),y-iy);
    }
    static float Error(Vector4 a,Vector4 b){float e=0;for(int i=0;i<4;i++)e=Math.Max(e,Math.Abs(a[i]-b[i]));return e;}
    static void Observe(Row row,Material material){
        Texture2DArray array=null;RenderTexture target=null;Texture2D read=null;
        var old=RenderTexture.active;
        try{
            row.phase="create";
            array=new Texture2DArray(4,4,2,TextureFormat.RGBA32,true,true);
            Need(array.mipmapCount==3);
            for(int l=0;l<2;l++)for(int m=0;m<3;m++){
                int n=4>>m;var pixels=new Color32[n*n];
                for(int y=0;y<n;y++)for(int x=0;x<n;x++)pixels[y*n+x]=Texel(x,y,l,m);
                array.SetPixelData<Color32>(pixels,m,l);
            }
            array.Apply(false,false);
            // Both defaults deliberately use Repeat. The named sampler must override
            // wrap independently of the texture; filter must remain independently exact.
            array.wrapMode=TextureWrapMode.Repeat;
            array.filterMode=row.textureDefault==0?FilterMode.Point:FilterMode.Trilinear;
            Need(array.wrapMode==TextureWrapMode.Repeat&&array.filterMode==(row.textureDefault==0?FilterMode.Point:FilterMode.Trilinear));
            target=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            Need(target.Create());
            read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
            material.SetTexture("_Input",array);
            bool linear=row.stateWord==85;
            material.SetInt("_UseLinear",linear?1:0);
            row.phase="draw_readback";row.finite=true;
            for(int l=0;l<2;l++)for(int m=0;m<2;m++)foreach(var uv in Queries){
                Vector4 want=Expected(uv,l,m,linear,true);
                Vector4 otherFilter=Expected(uv,l,m,!linear,true);
                Vector4 otherWrap=Expected(uv,l,m,linear,false);
                material.SetVector("_Query",new Vector4(uv.x,uv.y,l,m));
                RenderTexture.active=target;GL.Clear(false,true,new Color(-99,-99,-99,-99));
                Graphics.Blit(null,target,material,row.stage);
                RenderTexture.active=target;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
                Vector4 actual=read.GetPixel(0,0);
                for(int c=0;c<4;c++){
                    float v=actual[c];
                    if(float.IsNaN(v)||float.IsInfinity(v)){row.finite=false;row.mismatchChannels++;continue;}
                    float err=Math.Abs(v-want[c]);row.maxError=Math.Max(row.maxError,err);if(err>0.006f)row.mismatchChannels++;
                    row.channels++;
                }
                if(Error(want,otherFilter)>0.03f&&Error(actual,want)<=0.006f&&Error(actual,otherFilter)>0.025f)row.filterDistinguishing++;
                if(Error(want,otherWrap)>0.03f&&Error(actual,want)<=0.006f&&Error(actual,otherWrap)>0.025f)row.wrapDistinguishing++;
                row.samples++;
            }
            row.phase="complete";row.complete=true;
        }catch(Exception){}finally{
            RenderTexture.active=old;material.SetTexture("_Input",null);
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            if(read!=null)UnityEngine.Object.DestroyImmediate(read);
            if(array!=null)UnityEngine.Object.DestroyImmediate(array);
        }
    }
    public static void Run(){
        var r=new Report{unityVersion=Application.unityVersion};Dictionary<string,string> before=null;Material mat=null;
        try{
            r.runId=Arg("-gtMipRunId");Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase="environment";r.projectColorSpace=(int)PlayerSettings.colorSpace;r.activeColorSpace=(int)QualitySettings.activeColorSpace;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.arraySupported=SystemInfo.supports2DArrayTextures;
            Need(r.vulkan&&r.arraySupported&&r.projectColorSpace==1&&r.activeColorSpace==1);
            before=Snapshot();
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/InlineArraySamplerProbe.shader");
            r.shaderSupported=shader!=null&&shader.isSupported&&!ShaderUtil.ShaderHasError(shader);Need(r.shaderSupported);
            mat=new Material(shader);r.passCount=mat.passCount;Need(r.passCount==2);
            r.phase="observations";foreach(var row in r.rows)Observe(row,mat);r.phase="complete";
        }catch(Exception){}finally{
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
            if(before!=null)try{
                var after=Snapshot();r.addedFiles=after.Keys.Count(p=>!before.ContainsKey(p));r.missingFiles=before.Keys.Count(p=>!after.ContainsKey(p));
                r.changedFiles=before.Keys.Count(p=>after.ContainsKey(p)&&after[p]!=before[p]);r.cleanup=r.addedFiles==0&&r.missingFiles==0&&r.changedFiles==0;
            }catch(Exception){r.cleanup=false;}
            try{File.WriteAllText(Path.Combine(Priv,"gpu-result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);}
        }
    }
}
