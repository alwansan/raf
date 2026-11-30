using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Private diagnostic only: explicit mesh draw is not the game's Blit overload.
public static class SpectrumMrtRaster {
    const int Size=8;
    static readonly Color[] Input={new Color(.375f,-.5f,2f,.625f),new Color(1.25f,.75f,-.25f,.5f)};
    [Serializable] public class Member {public int offset,count;public bool has_default;public float[] defaults;}
    [Serializable] public class Bank {public string name;public int count;public Member[] members;}
    [Serializable] public class Pass {public int pass;public Bank[] banks;}
    [Serializable] public class Spec {public string[] properties;public Pass[] passes;}
    [Serializable] public class Row {
        public string kind,pre,post;
        public int pass,mode,mask,order,physical,attachment_count;
        public bool supported;
    }
    [Serializable] public class Report {
        public string run_id,unity,backend,renderer;
        public int variant,supported_target_count;
        public bool completed;
        public Row[] rows;
    }
    static void Need(bool ok,string why){if(!ok)throw new InvalidOperationException(why);}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length,"arg");return a[i+1];}
    static Color Seed(int physical){float x=-11-4*physical;return new Color(x,x-1,x-2,x-3);}
    static Texture2D Solid(Color c){
        var t=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        t.SetPixels(Enumerable.Repeat(c,Size*Size).ToArray());t.Apply(false,false);return t;
    }
    static string Read(RenderTexture t){
        var old=RenderTexture.active;var tex=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try{
            RenderTexture.active=t;tex.ReadPixels(new Rect(0,0,Size,Size),0,0,false);tex.Apply(false,false);
            var v=tex.GetPixels();Need(v.Length==Size*Size,"readback");
            using(var m=new MemoryStream())using(var w=new BinaryWriter(m)){
                foreach(var c in v){w.Write(c.r);w.Write(c.g);w.Write(c.b);w.Write(c.a);}
                w.Flush();return Convert.ToBase64String(m.ToArray());
            }
        }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(tex);}
    }
    static Vector4 Pattern(int k){float v=.25f+k*.015625f;return new Vector4(v,v+.03125f,v+.0625f,v+.09375f);}
    static void SetLane(Vector4[] data,int lane,float value){
        Need(lane>=0&&lane<data.Length*4,"lane");var v=data[lane/4];v[lane%4]=value;data[lane/4]=v;
    }
    static Vector4[] Values(Bank bank,int mode){
        var data=new Vector4[bank.count];
        if(mode==3){for(int i=0;i<data.Length;i++)data[i]=Pattern(i);return data;}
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
    static IEnumerable<int> Modes(Bank bank){
        Need(bank.members.Length==4,"source_members");
        var member=bank.members[2];
        Need(member.count>=1&&member.count<=16&&member.offset>=0&&member.offset+member.count<=bank.count*4,"selected_member_geometry");
        yield return 2;yield return 3;yield return 6;
        for(int background=0;background<2;background++)
            for(int lane=0;lane<member.count;lane++)
                for(int choice=0;choice<3;choice++)
                    yield return 1000+background*100+lane*3+choice;
    }
    static Vector4[] SweepValues(Bank bank,int mode){
        if(mode<1000){Need(mode==2||mode==3||mode==6,"anchor");return Values(bank,mode);}
        int code=mode-1000,background=code/100,lane=(code%100)/3,choice=(code%100)%3;
        var member=bank.members[2];
        Need(background>=0&&background<=1&&lane>=0&&lane<member.count,"sweep_mode");
        var data=Values(bank,background==0?2:3);
        SetLane(data,member.offset+lane,choice==0?0f:choice==1?.5f:-.5f);
        return data;
    }
    static Shader Load(string path){
        var s=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(s!=null,"shader");return s;
    }
    static bool Supported(Shader s){return s.isSupported&&!ShaderUtil.ShaderHasError(s);}
    static int[] Binding(int pass,int order){
        Need((pass==2||pass==5)&&(order==0||order==1),"binding");
        if(pass==2)return order==0?new[]{0,1,2}:new[]{2,0,1};
        return order==0?new[]{0,1}:new[]{1,0};
    }
    static Mesh Quad(){
        var mesh=new Mesh();
        mesh.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,1,.5f),
                            new Vector3(1,1,.5f),new Vector3(1,-1,.5f)};
        mesh.uv=new[]{new Vector2(0,0),new Vector2(0,1),new Vector2(1,1),new Vector2(1,0)};
        mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateBounds();return mesh;
    }
    static void Draw(List<Row> rows,RenderTexture[] color,RenderTexture depth,Mesh mesh,Material mat,
                     string kind,int pass,int mode,int mask,int order,int shaderPass){
        int[] ids=Binding(pass,order);
        for(int i=0;i<3;i++){RenderTexture.active=color[i];GL.sRGBWrite=false;GL.Clear(false,true,Seed(i));}
        string[] pre=color.Select(Read).ToArray();
        bool supported=mat==null||Supported(mat.shader);
        if(supported){
            var cmd=new CommandBuffer{name="GT private MRT witness"};
            try{
                var attachments=ids.Select(i=>new RenderTargetIdentifier(color[i])).ToArray();
                cmd.SetRenderTarget(attachments,new RenderTargetIdentifier(depth));
                cmd.SetViewport(new Rect(0,0,Size,Size));
                cmd.ClearRenderTarget(true,false,Color.clear,1f);
                cmd.SetViewProjectionMatrices(Matrix4x4.identity,Matrix4x4.identity);
                if(mat!=null)cmd.DrawMesh(mesh,Matrix4x4.identity,mat,0,shaderPass);
                Graphics.ExecuteCommandBuffer(cmd);
            }finally{cmd.Release();}
            supported=mat==null||Supported(mat.shader);
        }
        for(int i=0;i<3;i++)rows.Add(new Row{kind=kind,pass=pass,mode=mode,mask=mask,order=order,
            physical=i,attachment_count=ids.Length,supported=supported,pre=pre[i],post=Read(color[i])});
    }
    public static void Run(){
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),variant=int.Parse(Arg("-gtSpectrumVariant")),
            unity=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName,
            supported_target_count=SystemInfo.supportedRenderTargetCount};
        var rows=new List<Row>();int code=1;
        var color=new RenderTexture[3];RenderTexture depth=null;Mesh mesh=null;Material control=null;
        var tex=new Texture2D[2];var previous=RenderTexture.active;bool srgb=GL.sRGBWrite;
        try{
            Need(report.unity=="2021.3.45f2"&&report.backend=="Vulkan"&&QualitySettings.activeColorSpace==ColorSpace.Linear
                &&report.supported_target_count>=3&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat),"context");
            var spec=JsonUtility.FromJson<Spec>(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName,"GTFragmentPrivate.json")));
            Need(spec.properties.Length==2&&spec.properties.Distinct().Count()==2&&spec.passes.Select(p=>p.pass).SequenceEqual(new[]{2,5}),"spec");
            var source=Load("Assets/GTBuiltinSourceDraw.shader");Need(Supported(source),"source");
            foreach(string p in spec.properties){
                int index=source.FindPropertyIndex(p);
                Need(index>=0&&source.GetPropertyType(index)==ShaderPropertyType.Texture&&source.GetPropertyTextureDimension(index)==TextureDimension.Tex2D,"source_property");
            }
            control=new Material(Load("Assets/MrtControl.shader"));Need(control.passCount==2&&Supported(control.shader),"control");
            mesh=Quad();
            for(int i=0;i<3;i++){
                color[i]=new RenderTexture(Size,Size,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
                color[i].useMipMap=false;color[i].autoGenerateMips=false;
                Need(color[i].Create()&&color[i].IsCreated()&&!color[i].sRGB,"color");
            }
            depth=new RenderTexture(Size,Size,24,RenderTextureFormat.Depth);
            depth.useMipMap=false;depth.autoGenerateMips=false;Need(depth.Create()&&depth.IsCreated(),"depth");
            for(int i=0;i<2;i++)tex[i]=Solid(Input[i]);
            // Both binding orders, both cardinalities, explicit no-draw and authored MRT positive controls.
            foreach(int p in new[]{2,5})for(int order=0;order<2;order++){
                Draw(rows,color,depth,mesh,null,"negative",p,-1,-1,order,-1);
                Draw(rows,color,depth,mesh,control,"calibration",p,-1,-1,order,p==2?1:0);
            }
            foreach(var p in spec.passes){
                Need(p.banks.Length==1,"one_bank");var bank=p.banks[0];
                Need(bank.count>0&&bank.count<=64&&bank.members.Length<=32,"bank");
                using(var buffer=new ComputeBuffer(bank.count,16,ComputeBufferType.Constant)){
                    foreach(int mode in Modes(bank)){
                        buffer.SetData(SweepValues(bank,mode));
                        foreach(int mask in new[]{0,3}){
                            var mat=new Material(source);
                            try{
                                Need(mat.passCount==7,"source_pass_count");
                                mat.SetTexture(spec.properties[0],tex[mask&1]);mat.SetTexture(spec.properties[1],tex[(mask>>1)&1]);
                                mat.SetConstantBuffer(bank.name,buffer,0,bank.count*16);
                                for(int order=0;order<2;order++)Draw(rows,color,depth,mesh,mat,"source",p.pass,mode,mask,order,p.pass);
                            }finally{UnityEngine.Object.DestroyImmediate(mat);}
                        }
                    }
                }
            }
            report.completed=true;code=0;
        }catch(Exception e){Debug.LogError("GT_MRT_FAILURE "+e.GetType().Name);}
        finally{
            report.rows=rows.ToArray();File.WriteAllText(Arg("-gtSpectrumReport"),JsonUtility.ToJson(report,true));
            RenderTexture.active=previous;GL.sRGBWrite=srgb;
            foreach(var t in tex)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            foreach(var t in color)if(t!=null){t.Release();UnityEngine.Object.DestroyImmediate(t);}
            if(depth!=null){depth.Release();UnityEngine.Object.DestroyImmediate(depth);}
            if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);
            if(control!=null)UnityEngine.Object.DestroyImmediate(control);
            EditorApplication.Exit(code);
        }
    }
}
