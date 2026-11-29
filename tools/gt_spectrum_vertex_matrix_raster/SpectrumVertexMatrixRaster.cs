using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class SpectrumVertexMatrixRaster {
    const int Size=8;
    static readonly Color Seed=new Color(.125f,-.25f,.75f,.5f);
    [Serializable] public class Matrix {public int offset;public bool builtin;}
    [Serializable] public class Bank {public string name;public int count;public Matrix[] matrices;}
    [Serializable] public class Pass {public int pass;public Bank[] banks;}
    [Serializable] public class Spec {public Pass[] passes;}
    [Serializable] public class Row {public int pass,omitted_bank;public string mode,pre,post;public bool supported;}
    [Serializable] public class Report {public string run_id,unity,backend,renderer;public int variant;public bool completed;public Row[] rows;}
    static void Need(bool v,string why){if(!v)throw new InvalidOperationException(why);}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length,"arg");return a[i+1];}
    static string Read(RenderTexture t){
        var old=RenderTexture.active;var tex=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try{RenderTexture.active=t;tex.ReadPixels(new Rect(0,0,Size,Size),0,0,false);tex.Apply(false,false);
            var v=tex.GetPixels();Need(v.Length==Size*Size,"readback");
            using(var m=new MemoryStream())using(var w=new BinaryWriter(m)){
                foreach(var c in v){w.Write(c.r);w.Write(c.g);w.Write(c.b);w.Write(c.a);}w.Flush();return Convert.ToBase64String(m.ToArray());
            }
        }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(tex);}
    }
    static void Draw(List<Row> rows,Pass p,RenderTexture rt,Texture2D src,string mode,int omit){
        string arm=mode=="authored_control"?"authored_source":"source_source";
        var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Matrix-"+p.pass+"-"+arm+".shader");
        Need(shader!=null,"shader");
        var row=new Row{pass=p.pass,mode=mode,omitted_bank=omit,supported=shader.isSupported&&!ShaderUtil.ShaderHasError(shader)};
        if(!row.supported){rows.Add(row);return;}
        var mat=new Material(shader);var buffers=new ComputeBuffer[p.banks.Length];
        try{
            Need(mat.passCount==1,"pass_count");
            if(mode!="default"&&mode!="authored_control")for(int b=0;b<p.banks.Length;b++){
                var bank=p.banks[b];Need(bank.count>0&&bank.count<=64,"bank_count");
                var values=new Vector4[bank.count];
                foreach(var m in bank.matrices){
                    Need(m.offset>=0&&m.offset+4<=values.Length,"matrix_span");
                    if(mode=="zero"||b==omit||(mode=="builtin_identity"&&!m.builtin))continue;
                    values[m.offset]=new Vector4(1,0,0,0);
                    values[m.offset+1]=new Vector4(0,1,0,0);
                    values[m.offset+2]=new Vector4(0,0,1,0);
                    values[m.offset+3]=new Vector4(0,0,0,1);
                }
                buffers[b]=new ComputeBuffer(bank.count,16,ComputeBufferType.Constant);buffers[b].SetData(values);
                mat.SetConstantBuffer(bank.name,buffers[b],0,bank.count*16);
            }
            RenderTexture.active=rt;GL.sRGBWrite=false;GL.Clear(false,true,Seed);
            row.pre=Read(rt);Graphics.Blit(src,rt,mat,0);row.post=Read(rt);
            row.supported=!ShaderUtil.ShaderHasError(shader);rows.Add(row);
        }finally{UnityEngine.Object.DestroyImmediate(mat);foreach(var b in buffers)if(b!=null)b.Release();}
    }
    public static void Run(){
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName};
        var rows=new List<Row>();int code=1;RenderTexture rt=null;Texture2D src=null;
        var prev=RenderTexture.active;bool srgb=GL.sRGBWrite;
        try{
            Need(report.unity=="2021.3.45f2"&&report.backend=="Vulkan"&&QualitySettings.activeColorSpace==ColorSpace.Linear,"context");
            var spec=JsonUtility.FromJson<Spec>(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName,"GTMatrixPrivate.json")));
            Need(spec.passes.Length==2&&spec.passes[0].pass==2&&spec.passes[1].pass==5,"passes");
            rt=new RenderTexture(Size,Size,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            rt.useMipMap=false;rt.autoGenerateMips=false;Need(rt.Create()&&rt.IsCreated()&&!rt.sRGB,"rt");
            src=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);src.SetPixel(0,0,Color.white);src.Apply();
            foreach(var p in spec.passes){
                foreach(string mode in new[]{"authored_control","default","zero","all_identity","builtin_identity"})Draw(rows,p,rt,src,mode,-1);
                for(int b=0;b<p.banks.Length;b++)Draw(rows,p,rt,src,"omit_bank",b);
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_MATRIX_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=prev;GL.sRGBWrite=srgb;if(src!=null)UnityEngine.Object.DestroyImmediate(src);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}EditorApplication.Exit(code);
        }
    }
}
