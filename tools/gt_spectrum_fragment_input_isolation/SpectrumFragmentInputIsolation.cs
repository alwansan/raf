using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class SpectrumFragmentInputIsolation {
    const int Size=8;
    static readonly Color Seed=new Color(-11,-12,-13,-14);
    static readonly Color[] Input={new Color(.375f,-.5f,2f,.625f),new Color(1.25f,.75f,-.25f,.5f)};
    [Serializable] public class Slot {public int offset;public string shader;}
    [Serializable] public class Bank {public string name;public int count;public Slot[] witnesses;}
    [Serializable] public class Pass {public int pass;public Bank[] banks;}
    [Serializable] public class Spec {public string[] properties;public Pass[] passes;}
    [Serializable] public class Row {
        public int pass,bank,offset,mask,property;
        public string kind,mode,pre,post;public bool supported;
    }
    [Serializable] public class Report {
        public string run_id,unity,backend,renderer;public int variant;
        public bool completed;public Row[] rows;
    }
    static void Need(bool ok,string why){if(!ok)throw new InvalidOperationException(why);}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length,"arg");return a[i+1];}
    static Texture2D Solid(Color c){
        var t=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        var v=new Color[Size*Size];for(int i=0;i<v.Length;i++)v[i]=c;t.SetPixels(v);t.Apply(false,false);return t;
    }
    static string Read(RenderTexture t){
        var old=RenderTexture.active;var tex=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try{RenderTexture.active=t;tex.ReadPixels(new Rect(0,0,Size,Size),0,0,false);tex.Apply(false,false);
            var v=tex.GetPixels();Need(v.Length==Size*Size,"readback");
            using(var m=new MemoryStream())using(var w=new BinaryWriter(m)){
                foreach(var c in v){w.Write(c.r);w.Write(c.g);w.Write(c.b);w.Write(c.a);}w.Flush();return Convert.ToBase64String(m.ToArray());
            }
        }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(tex);}
    }
    static Vector4 Pattern(int bank,int k){
        float v=.25f+bank*.25f+k*.015625f;return new Vector4(v,v+.03125f,v+.0625f,v+.09375f);
    }
    static Shader Load(string path){
        var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(shader!=null,"shader");return shader;
    }
    static bool Supported(Shader s){return s.isSupported&&!ShaderUtil.ShaderHasError(s);}
    static void Draw(List<Row> rows,RenderTexture rt,Texture src,Material mat,Row row,int pass){
        row.supported=Supported(mat.shader);
        if(row.supported){
            RenderTexture.active=rt;GL.sRGBWrite=false;GL.Clear(false,true,Seed);
            row.pre=Read(rt);Graphics.Blit(src,rt,mat,pass);row.post=Read(rt);
            row.supported=Supported(mat.shader);
        }
        rows.Add(row);
    }
    static void RunTextureWitnesses(List<Row> rows,Spec spec,RenderTexture rt,Texture2D[] tex){
        for(int prop=0;prop<2;prop++){
            var s=Load("Assets/FragmentTexture-"+prop+".shader");
            for(int mask=0;mask<8;mask++){
                var mat=new Material(s);
                try{
                    int chosen=(mask>>(prop+1))&1;
                    mat.SetTexture(spec.properties[prop],tex[chosen]);
                    Need(mat.GetTexture(spec.properties[prop])==tex[chosen],"texture_witness_binding");
                    Draw(rows,rt,tex[mask&1],mat,new Row{kind="texture_witness",pass=-1,bank=-1,offset=-1,property=prop,mask=mask,mode="default"},0);
                }finally{UnityEngine.Object.DestroyImmediate(mat);}
            }
        }
    }
    public static void Run(){
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName};
        var rows=new List<Row>();int code=1;RenderTexture rt=null;var tex=new Texture2D[2];var previous=RenderTexture.active;bool srgb=GL.sRGBWrite;
        try{
            Need(report.unity=="2021.3.45f2"&&report.backend=="Vulkan"&&QualitySettings.activeColorSpace==ColorSpace.Linear,"context");
            var spec=JsonUtility.FromJson<Spec>(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName,"GTFragmentPrivate.json")));
            Need(spec.properties.Length==2&&spec.properties.Distinct().Count()==2&&spec.passes.Length==2,"spec");
            var shader=Load("Assets/GTBuiltinSourceDraw.shader");Need(Supported(shader),"source_candidate");
            foreach(string p in spec.properties){
                int index=shader.FindPropertyIndex(p);Need(index>=0&&shader.GetPropertyType(index)==ShaderPropertyType.Texture&&shader.GetPropertyTextureDimension(index)==TextureDimension.Tex2D,"source_property");
            }
            rt=new RenderTexture(Size,Size,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            rt.useMipMap=false;rt.autoGenerateMips=false;Need(rt.Create()&&rt.IsCreated()&&!rt.sRGB,"rt");
            for(int i=0;i<2;i++)tex[i]=Solid(Input[i]);
            RunTextureWitnesses(rows,spec,rt,tex);
            foreach(var p in spec.passes){
                var buffers=new ComputeBuffer[p.banks.Length];
                try{
                    for(int b=0;b<p.banks.Length;b++){
                        int n=p.banks[b].count;Need(n>0&&n<=64,"bank_count");
                        buffers[b]=new ComputeBuffer(n,16,ComputeBufferType.Constant);
                        var data=new Vector4[n];for(int k=0;k<n;k++)data[k]=Pattern(b,k);buffers[b].SetData(data);
                        foreach(var slot in p.banks[b].witnesses){
                            var mat=new Material(Load(slot.shader));
                            try{
                                mat.SetConstantBuffer(p.banks[b].name,buffers[b],0,n*16);
                                Draw(rows,rt,tex[0],mat,new Row{kind="cb_witness",pass=p.pass,bank=b,offset=slot.offset,property=-1,mask=-1,mode="bound"},0);
                            }finally{UnityEngine.Object.DestroyImmediate(mat);}
                        }
                    }
                    foreach(string mode in new[]{"default","bound"})for(int mask=0;mask<8;mask++){
                        var mat=new Material(shader);
                        try{
                            Need(mat.passCount==7,"source_pass_count");
                            for(int q=0;q<2;q++){
                                var value=tex[(mask>>(q+1))&1];mat.SetTexture(spec.properties[q],value);
                                Need(mat.GetTexture(spec.properties[q])==value,"source_texture_binding");
                            }
                            if(mode=="bound")for(int b=0;b<p.banks.Length;b++)
                                mat.SetConstantBuffer(p.banks[b].name,buffers[b],0,p.banks[b].count*16);
                            Draw(rows,rt,tex[mask&1],mat,new Row{kind="source_draw",pass=p.pass,bank=-1,offset=-1,property=-1,mask=mask,mode=mode},p.pass);
                        }finally{UnityEngine.Object.DestroyImmediate(mat);}
                    }
                }finally{foreach(var b in buffers)if(b!=null)b.Release();}
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_FRAGMENT_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=previous;GL.sRGBWrite=srgb;
            foreach(var t in tex)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            EditorApplication.Exit(code);
        }
    }
}
