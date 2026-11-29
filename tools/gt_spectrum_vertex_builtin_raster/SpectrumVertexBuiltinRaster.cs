using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class SpectrumVertexBuiltinRaster {
    static readonly Color Seed=new Color(.125f,-.25f,.75f,.5f);
    [Serializable] public class Row {public int pass,width,height;public string arm,pre,post;public bool supported;}
    [Serializable] public class Report {public string run_id,unity,backend,renderer;public int variant;public bool completed;public Row[] rows;}
    static void Need(bool v,string why){if(!v)throw new InvalidOperationException(why);}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length,"arg");return a[i+1];}
    static string Read(RenderTexture t){
        var old=RenderTexture.active;var tex=new Texture2D(t.width,t.height,TextureFormat.RGBAFloat,false,true);
        try{RenderTexture.active=t;tex.ReadPixels(new Rect(0,0,t.width,t.height),0,0,false);tex.Apply(false,false);
            var v=tex.GetPixels();Need(v.Length==t.width*t.height,"readback");
            using(var m=new MemoryStream())using(var w=new BinaryWriter(m)){
                foreach(var c in v){w.Write(c.r);w.Write(c.g);w.Write(c.b);w.Write(c.a);}w.Flush();return Convert.ToBase64String(m.ToArray());
            }
        }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(tex);}
    }
    public static void Run(){
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName};
        var rows=new List<Row>();int code=1;Texture2D src=null;var prev=RenderTexture.active;bool srgb=GL.sRGBWrite;
        try{
            Need(report.unity=="2021.3.45f2"&&report.backend=="Vulkan"&&QualitySettings.activeColorSpace==ColorSpace.Linear,"context");
            src=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);src.SetPixel(0,0,Color.white);src.Apply();
            foreach(var size in new[]{new Vector2Int(8,8),new Vector2Int(13,7)}){
                var rt=new RenderTexture(size.x,size.y,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
                try{
                    rt.useMipMap=false;rt.autoGenerateMips=false;Need(rt.Create()&&rt.IsCreated()&&!rt.sRGB,"rt");
                    foreach(int pass in new[]{2,5})foreach(string arm in new[]{"authored_control","default","semantic_only","builtin_columns","builtin_rows","semantic_builtin_columns","semantic_builtin_rows"}){
                        var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Builtin-"+pass+"-"+arm+".shader");Need(shader!=null,"shader");
                        var row=new Row{pass=pass,width=size.x,height=size.y,arm=arm,supported=shader.isSupported&&!ShaderUtil.ShaderHasError(shader)};
                        if(!row.supported){rows.Add(row);continue;}
                        var mat=new Material(shader);
                        try{
                            Need(mat.passCount==1,"pass_count");
                            RenderTexture.active=rt;GL.sRGBWrite=false;GL.Clear(false,true,Seed);
                            row.pre=Read(rt);Graphics.Blit(src,rt,mat,0);row.post=Read(rt);
                            row.supported=!ShaderUtil.ShaderHasError(shader);rows.Add(row);
                        }finally{UnityEngine.Object.DestroyImmediate(mat);}
                    }
                }finally{RenderTexture.active=prev;rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_BUILTIN_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=prev;GL.sRGBWrite=srgb;if(src!=null)UnityEngine.Object.DestroyImmediate(src);EditorApplication.Exit(code);
        }
    }
}
