using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class SpectrumRasterIsolation
{
    const int Size=8;
    static readonly Color Seed=new Color(.125f,-.25f,.75f,.5f);
    [Serializable] public class Row {
        public int pass; public string arm; public bool supported;public int shader_errors;
        public string pre,post;
    }
    [Serializable] public class Report {
        public string run_id,unity,backend,renderer; public int variant;public bool completed; public Row[] rows;
    }
    static void Require(bool value,string reason){if(!value)throw new InvalidOperationException(reason);}
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Require(i>=0&&i+1<a.Length,"arg");return a[i+1];}
    static string Read(RenderTexture t){
        var old=RenderTexture.active;var read=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try{
            RenderTexture.active=t;read.ReadPixels(new Rect(0,0,Size,Size),0,0,false);read.Apply(false,false);
            var values=read.GetPixels();Require(values.Length==Size*Size,"readback");
            using(var ms=new MemoryStream())using(var bw=new BinaryWriter(ms)){
                foreach(var c in values){bw.Write(c.r);bw.Write(c.g);bw.Write(c.b);bw.Write(c.a);}
                bw.Flush();return Convert.ToBase64String(ms.ToArray());
            }
        }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}
    }
    public static void Run(){
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName};
        var rows=new List<Row>();int code=1;RenderTexture target=null;Texture2D src=null;
        var old=RenderTexture.active;bool oldSRGB=GL.sRGBWrite;
        try{
            Require(report.variant==0||report.variant==1,"variant");
            Require(report.unity=="2021.3.45f2"&&report.backend=="Vulkan"&&QualitySettings.activeColorSpace==ColorSpace.Linear,"context");
            target=new RenderTexture(Size,Size,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            target.useMipMap=false;target.autoGenerateMips=false;target.filterMode=FilterMode.Point;
            Require(target.Create()&&target.IsCreated()&&target.format==RenderTextureFormat.ARGBFloat&&!target.sRGB,"rt");
            src=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
            var values=new Color[Size*Size];for(int i=0;i<values.Length;i++)values[i]=new Color(.375f,-.5f,2f,.625f);
            src.SetPixels(values);src.Apply(false,false);
            foreach(int pass in new[]{2,5})foreach(string arm in new[]{"authored_neutral","authored_source","source_neutral","source_source"}){
                string path="Assets/Raster-"+pass+"-"+arm+".shader";
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);Require(shader!=null,"shader_missing");
                var row=new Row{pass=pass,arm=arm,supported=shader.isSupported};
                row.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
                if(!row.supported||row.shader_errors!=0||ShaderUtil.ShaderHasError(shader)){
                    rows.Add(row);continue;
                }
                var mat=new Material(shader);
                try{
                    Require(mat.passCount==1,"pass_count");
                    RenderTexture.active=target;GL.sRGBWrite=false;GL.Clear(false,true,Seed);
                    row.pre=Read(target);
                    Graphics.Blit(src,target,mat,0);
                    row.post=Read(target);
                    row.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
                    if(ShaderUtil.ShaderHasError(shader)&&row.shader_errors==0)row.shader_errors=1;
                    rows.Add(row);
                }finally{UnityEngine.Object.DestroyImmediate(mat);}
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_RASTER_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();
            File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=old;GL.sRGBWrite=oldSRGB;
            if(src!=null)UnityEngine.Object.DestroyImmediate(src);
            if(target!=null){target.Release();UnityEngine.Object.DestroyImmediate(target);}
            EditorApplication.Exit(code);
        }
    }
}
