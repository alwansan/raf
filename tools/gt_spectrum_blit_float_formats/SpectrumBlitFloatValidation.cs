using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class SpectrumBlitFloatValidation
{
    const int Size=8;
    static readonly Color Input=new Color(.375f,-.5f,2f,.625f);
    static readonly Color[] Sentinels={
        new Color(-.125f,.25f,.5f,.75f),
        new Color(.75f,-.25f,1.25f,.5f),
        new Color(1.5f,.125f,-.75f,.25f)
    };
    [Serializable] public class Row {
        public int swap,pass,before_active,after_active,camera_before,camera_after;
        public bool main_camera_before,main_camera_after;
        public string mode;
        public string[] pre,post;
    }
    [Serializable] public class Report {
        public string run_id,format,unity,backend,renderer,context,source_format,witness_format;
        public string[] target_graphics_formats;
        public bool authored_only,completed,linear,source_linear,source_no_mips;
        public int size,source_mips,depth;
        public string source_sample;
        public Row[] rows;
    }
    static void Require(bool ok,string why) { if(!ok) throw new InvalidOperationException(why); }
    static string Arg(string name) {
        var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,name);
        Require(i>=0&&i+1<args.Length,"missing_"+name);return args[i+1];
    }
    static RenderTexture Target(RenderTextureFormat format) {
        Require(SystemInfo.SupportsRenderTextureFormat(format),"unsupported_"+format);
        var t=new RenderTexture(Size,Size,0,format,RenderTextureReadWrite.Linear);
        t.useMipMap=false;t.autoGenerateMips=false;t.antiAliasing=1;t.filterMode=FilterMode.Point;
        t.wrapMode=TextureWrapMode.Clamp;
        Require(t.Create()&&t.IsCreated()&&t.format==format&&!t.sRGB&&t.depth==0&&!t.useMipMap,
            "target_format_or_settings_"+format);
        return t;
    }
    static Texture2D Solid(Color value) {
        var t=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        var data=new Color[Size*Size];for(int i=0;i<data.Length;i++)data[i]=value;
        t.SetPixels(data);t.Apply(false,false);return t;
    }
    static int Identity(RenderTexture t,RenderTexture[] targets) {
        if(t==null)return -1;
        for(int i=0;i<targets.Length;i++)if(t==targets[i])return i;
        return -2;
    }
    static void Persist(string path,string contents) {
        var bytes=System.Text.Encoding.UTF8.GetBytes(contents);
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read)){
            f.Write(bytes,0,bytes.Length);f.Flush(true);
        }
    }
    // Read a source-format texture through an independently calibrated float sample
    // target. Do not rely on undocumented RG-to-RGBA ReadPixels conversion.
    static string Sample(Texture texture,RenderTexture witness,Material mat) {
        var old=RenderTexture.active;bool oldSRGB=GL.sRGBWrite;
        var read=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try {
            GL.sRGBWrite=false;
            Graphics.Blit(texture,witness,mat,0);
            RenderTexture.active=witness;
            read.ReadPixels(new Rect(0,0,Size,Size),0,0,false);
            read.Apply(false,false);
            var values=read.GetPixels();
            Require(values.Length==Size*Size,"pixel_count");
            using(var data=new MemoryStream())using(var writer=new BinaryWriter(data)) {
                foreach(var c in values){writer.Write(c.r);writer.Write(c.g);writer.Write(c.b);writer.Write(c.a);}
                writer.Flush();return Convert.ToBase64String(data.ToArray());
            }
        }finally{RenderTexture.active=old;GL.sRGBWrite=oldSRGB;UnityEngine.Object.DestroyImmediate(read);}
    }
    static string[] Capture(RenderTexture[] targets,RenderTexture witness,Material mat) {
        var a=new string[targets.Length];for(int i=0;i<a.Length;i++)a[i]=Sample(targets[i],witness,mat);
        return a;
    }
    public static void Run() {
        int code=1;var targets=new RenderTexture[3];var seeds=new Texture2D[3];
        RenderTexture witness=null;Texture2D source=null;Material mat=null;GameObject camObject=null;Camera cam=null;
        var old=RenderTexture.active;bool oldSRGB=GL.sRGBWrite;
        try{
            Require(Application.unityVersion=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan
                &&QualitySettings.activeColorSpace==ColorSpace.Linear,"editor_context");
            string fmt=Arg("-gtSpectrumFormat");string output=Arg("-gtSpectrumReport");
            Require(fmt=="RGFloat"||fmt=="RGHalf"||fmt=="ARGBHalf"||fmt=="ARGBFloat","format_allowlist");
            var format=(RenderTextureFormat)Enum.Parse(typeof(RenderTextureFormat),fmt);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            camObject=new GameObject("Authored diagnostic main camera");camObject.tag="MainCamera";
            cam=camObject.AddComponent<Camera>();cam.enabled=true;cam.clearFlags=CameraClearFlags.Nothing;cam.cullingMask=0;
            for(int i=0;i<3;i++){targets[i]=Target(format);seeds[i]=Solid(Sentinels[i]);}
            witness=Target(RenderTextureFormat.ARGBFloat);source=Solid(Input);
            Require(source.format==TextureFormat.RGBAFloat&&source.mipmapCount==1,"source_texture_format");
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/SpectrumBlitFloat.shader");
            Require(shader!=null&&shader.isSupported,"authored_shader_support");mat=new Material(shader);
            Require(mat.passCount==7,"authored_seven_pass_indices");
            var report=new Report{
                run_id=Arg("-gtSpectrumRunId"),format=fmt,unity=Application.unityVersion,
                backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName,
                context="authored_outside_camera_render_float_sample_witness",authored_only=true,
                linear=true,source_linear=!UnityEngine.Experimental.Rendering.GraphicsFormatUtility.IsSRGBFormat(source.graphicsFormat),
                source_no_mips=source.mipmapCount==1,source_mips=source.mipmapCount,source_format=source.format.ToString(),
                witness_format=witness.graphicsFormat.ToString(),target_graphics_formats=Array.ConvertAll(targets,t=>t.graphicsFormat.ToString()),
                depth=targets[0].depth,size=Size,completed=false,source_sample=Sample(source,witness,mat)
            };
            var rows=new List<Row>();
            foreach(int swap in new[]{0,1})foreach(int pass in new[]{2,5})foreach(string mode in new[]{"explicit_active","implicit"}) {
                int a=swap,c=1-swap;cam.targetTexture=targets[c];GL.sRGBWrite=false;
                for(int i=0;i<3;i++)Graphics.Blit(seeds[i],targets[i],mat,0);
                RenderTexture.active=targets[a];GL.sRGBWrite=false;
                var row=new Row{swap=swap,pass=pass,mode=mode,pre=Capture(targets,witness,mat),
                    before_active=Identity(RenderTexture.active,targets),camera_before=Identity(cam.targetTexture,targets),
                    main_camera_before=Camera.main==cam};
                Require(row.before_active==a&&row.camera_before==c&&row.main_camera_before,"role_precondition");
                Debug.Log("GT_SPECTRUM_FLOAT_PHASE "+fmt+" "+swap+" "+pass+" "+mode+" pre_blit");
                if(mode=="implicit")Graphics.Blit(source,mat,pass);else Graphics.Blit(source,targets[a],mat,pass);
                row.after_active=Identity(RenderTexture.active,targets);row.camera_after=Identity(cam.targetTexture,targets);
                row.main_camera_after=Camera.main==cam;row.post=Capture(targets,witness,mat);
                rows.Add(row);report.rows=new[]{row};
                Persist(Path.Combine(Path.GetDirectoryName(output),fmt+"-"+swap+"-"+pass+"-"+mode+".json"),JsonUtility.ToJson(report,true));
            }
            report.completed=true;report.rows=rows.ToArray();Persist(output,JsonUtility.ToJson(report,true));code=0;
        }catch(Exception ex){Debug.LogError("GT_SPECTRUM_FLOAT_FAILURE "+ex);}
        finally{
            if(cam!=null)cam.targetTexture=null;RenderTexture.active=old;GL.sRGBWrite=oldSRGB;
            if(camObject!=null)UnityEngine.Object.DestroyImmediate(camObject);
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
            if(source!=null)UnityEngine.Object.DestroyImmediate(source);
            foreach(var t in seeds)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            foreach(var t in targets)if(t!=null){t.Release();UnityEngine.Object.DestroyImmediate(t);}
            if(witness!=null){witness.Release();UnityEngine.Object.DestroyImmediate(witness);}
            EditorApplication.Exit(code);
        }
    }
}
