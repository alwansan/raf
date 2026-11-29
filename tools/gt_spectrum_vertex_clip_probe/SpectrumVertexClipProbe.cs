using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class SpectrumVertexClipProbe {
    const int Size=8;
    static readonly Color Seed=new Color(-11,-12,-13,-14);
    [Serializable] public class Member {public string name;public int count,offset;}
    [Serializable] public class Bank {public string name;public int count,register;public Member[] members;}
    [Serializable] public class Witness {public string shader;public int bank,offset;}
    [Serializable] public class Pass {public int pass;public string shader;public Bank[] buffers;public Witness[] witnesses;}
    [Serializable] public class Spec {public Pass[] passes;}
    [Serializable] public class Row {
        public int pass,bank,offset,input;public string kind,mode,pre,post;public bool supported;
    }
    [Serializable] public class Report {
        public string run_id,unity,backend,renderer;public int variant;public bool completed;public Row[] rows;
        public int[] witness_counts;
    }
    static void Need(bool ok,string why){if(!ok)throw new InvalidOperationException(why);}
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length,"arg");return a[i+1];}
    static string Read(RenderTexture t){
        var prev=RenderTexture.active;var tex=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try {
            RenderTexture.active=t;tex.ReadPixels(new Rect(0,0,Size,Size),0,0,false);tex.Apply(false,false);
            using(var ms=new MemoryStream())using(var bw=new BinaryWriter(ms)){
                foreach(var c in tex.GetPixels()){bw.Write(c.r);bw.Write(c.g);bw.Write(c.b);bw.Write(c.a);}
                bw.Flush();return Convert.ToBase64String(ms.ToArray());
            }
        }finally{RenderTexture.active=prev;UnityEngine.Object.DestroyImmediate(tex);}
    }
    static Vector4 Pattern(int bank,int slot){float v=1+bank*2+slot*.25f;return new Vector4(v,v+.0625f,v+.125f,v+.1875f);}
    static void Draw(List<Row> rows,Pass p,RenderTexture rt,Texture2D src,string shaderPath,
                     string kind,string mode,int bank,int slot,int input,ComputeBuffer[] buffers){
        var shader=AssetDatabase.LoadAssetAtPath<Shader>(shaderPath);Need(shader!=null,"shader_asset");
        var row=new Row{pass=p.pass,bank=bank,offset=slot,input=input,kind=kind,mode=mode,
            supported=shader.isSupported&&!ShaderUtil.ShaderHasError(shader)};
        if(!row.supported){rows.Add(row);return;}
        var mat=new Material(shader);
        try{
            Need(mat.passCount==1,"one_pass");
            mat.SetVector("GTProbeInput",input==0?new Vector4(.25f,.5f,.75f,1f):new Vector4(-.5f,1.25f,.25f,1f));
            if(mode=="bound")for(int i=0;i<buffers.Length;i++)
                mat.SetConstantBuffer(p.buffers[i].name,buffers[i],0,p.buffers[i].count*16);
            RenderTexture.active=rt;GL.sRGBWrite=false;GL.Clear(false,true,Seed);
            row.pre=Read(rt);Graphics.Blit(src,rt,mat,0);row.post=Read(rt);
            row.supported=!ShaderUtil.ShaderHasError(shader);rows.Add(row);
        }finally{UnityEngine.Object.DestroyImmediate(mat);}
    }
    public static void Run(){
        var rows=new List<Row>();var counts=new List<int>();int code=1;
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName};
        RenderTexture rt=null;Texture2D src=null;var old=RenderTexture.active;bool oldSRGB=GL.sRGBWrite;
        try{
            Need(report.unity=="2021.3.45f2"&&report.backend=="Vulkan"&&QualitySettings.activeColorSpace==ColorSpace.Linear,"context");
            string root=Directory.GetParent(Application.dataPath).FullName;
            var spec=JsonUtility.FromJson<Spec>(File.ReadAllText(Path.Combine(root,"GTClipPrivate.json")));
            Need(spec.passes.Length==2&&spec.passes[0].pass==2&&spec.passes[1].pass==5,"spec");
            rt=new RenderTexture(Size,Size,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            rt.useMipMap=false;rt.autoGenerateMips=false;Need(rt.Create()&&rt.IsCreated()&&!rt.sRGB,"rt");
            src=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);src.SetPixel(0,0,Color.white);src.Apply();
            foreach(var p in spec.passes){
                counts.Add(p.witnesses.Length);
                var buffers=new ComputeBuffer[p.buffers.Length];
                try{
                    for(int b=0;b<buffers.Length;b++){
                        int n=p.buffers[b].count;Need(n>0&&n<=64,"buffer_size");
                        buffers[b]=new ComputeBuffer(n,16,ComputeBufferType.Constant);
                        var data=new Vector4[n];for(int k=0;k<n;k++)data[k]=Pattern(b,k);buffers[b].SetData(data);
                    }
                    foreach(var w in p.witnesses)
                        Draw(rows,p,rt,src,w.shader,"bank","bound",w.bank,w.offset,0,buffers);
                    foreach(int input in new[]{0,1})foreach(string mode in new[]{"default","bound"})
                        Draw(rows,p,rt,src,p.shader,"position",mode,-1,-1,input,buffers);
                }finally{foreach(var b in buffers)if(b!=null)b.Release();}
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_CLIP_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();report.witness_counts=counts.ToArray();
            File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=old;GL.sRGBWrite=oldSRGB;
            if(src!=null)UnityEngine.Object.DestroyImmediate(src);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            EditorApplication.Exit(code);
        }
    }
}
