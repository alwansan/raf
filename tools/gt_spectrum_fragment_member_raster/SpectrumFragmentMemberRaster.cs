using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class SpectrumFragmentMemberRaster {
    const int Size=8;
    static readonly Color Seed=new Color(-11,-12,-13,-14);
    static readonly Color[] Input={new Color(.375f,-.5f,2f,.625f),new Color(1.25f,.75f,-.25f,.5f)};
    [Serializable] public class Slot {public int offset;public string shader;}
    [Serializable] public class Member {public int offset,count;public bool has_default;public float[] defaults;}
    [Serializable] public class Bank {public string name;public int count;public Slot[] witnesses;public Member[] members;}
    [Serializable] public class Pass {public int pass;public Bank[] banks;}
    [Serializable] public class Spec {public string[] properties;public Pass[] passes;}
    [Serializable] public class Row {
        public int pass,bank,offset,mask,property,target_index;
        public string kind,mode,pre,post;public bool supported;
    }
    [Serializable] public class Report {
        public string run_id,unity,backend,renderer;public int variant,color_attachment_count;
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
        row.target_index=0; // This explicit Blit has exactly one color attachment.
        row.supported=Supported(mat.shader);
        if(row.supported){
            RenderTexture.active=rt;GL.sRGBWrite=false;GL.Clear(false,true,Seed);
            row.pre=Read(rt);Graphics.Blit(src,rt,mat,pass);row.post=Read(rt);
            row.supported=Supported(mat.shader);
        }
        rows.Add(row);
    }
    static void SetLane(Vector4[] data,int lane,float value){
        Need(lane>=0&&lane<data.Length*4,"lane");var v=data[lane/4];v[lane%4]=value;data[lane/4]=v;
    }
    static Vector4[] Values(Bank bank,int mode){
        var data=new Vector4[bank.count];
        if(mode==3){for(int i=0;i<data.Length;i++)data[i]=Pattern(0,i);return data;}
        if(mode>=2)foreach(var m in bank.members)if(m.has_default){
            Need(m.defaults.Length==m.count,"default_count");
            for(int i=0;i<m.count;i++)SetLane(data,m.offset+i,m.defaults[i]);
        }
        if(mode>=4){
            var m=bank.members[mode-4];
            for(int i=0;i<m.count;i++)SetLane(data,m.offset+i,(i%2==0?1f:-1f)*(.5f+i*.0625f));
        }
        return data;
    }
    public static void Run(){
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName,color_attachment_count=1};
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
            foreach(var p in spec.passes){
                Need(p.banks.Length==1,"one_bank");var bank=p.banks[0];
                Need(bank.count>0&&bank.count<=64&&bank.members.Length<=32,"bank");
                var buffer=new ComputeBuffer(bank.count,16,ComputeBufferType.Constant);
                try{
                    buffer.SetData(Values(bank,3));
                    foreach(var slot in bank.witnesses){
                        var mat=new Material(Load(slot.shader));
                        try{
                            Need(mat.passCount==7,"witness_pass_count");
                            mat.SetConstantBuffer(bank.name,buffer,0,bank.count*16);
                            Draw(rows,rt,tex[0],mat,new Row{kind="context_witness",pass=p.pass,bank=0,offset=slot.offset,property=-1,mask=-1,mode="3"},p.pass);
                        }finally{UnityEngine.Object.DestroyImmediate(mat);}
                    }
                    for(int mode=0;mode<4+bank.members.Length;mode++){
                        if(mode!=0)buffer.SetData(Values(bank,mode));
                        for(int mask=0;mask<4;mask++){
                            var mat=new Material(shader);
                            try{
                                Need(mat.passCount==7,"source_pass_count");
                                mat.SetTexture(spec.properties[0],tex[mask&1]);
                                mat.SetTexture(spec.properties[1],tex[(mask>>1)&1]);
                                if(mode!=0)mat.SetConstantBuffer(bank.name,buffer,0,bank.count*16);
                                Draw(rows,rt,tex[mask&1],mat,new Row{kind="source_draw",pass=p.pass,bank=-1,offset=-1,property=-1,mask=mask,mode=mode.ToString()},p.pass);
                            }finally{UnityEngine.Object.DestroyImmediate(mat);}
                        }
                    }
                }finally{buffer.Release();}
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_MEMBER_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=previous;GL.sRGBWrite=srgb;
            foreach(var t in tex)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            EditorApplication.Exit(code);
        }
    }
}
