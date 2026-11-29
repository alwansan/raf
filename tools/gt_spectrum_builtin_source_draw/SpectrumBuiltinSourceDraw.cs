using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class SpectrumBuiltinSourceDraw
{
    const int Size=8;
    static readonly Color[] Inputs={new Color(.375f,-.5f,2f,.625f),new Color(1.25f,.75f,-.25f,.5f)};
    static readonly Color Seed=new Color(.125f,-.25f,.75f,.5f);
    static readonly Color CameraSeed=new Color(-.75f,.5f,.25f,1f);
    [Serializable] public class Row {
        public string format,mode,active_before,camera_before,active_after,camera_after;
        public int pass,input;
        public string[] pre,post;
    }
    [Serializable] public class Report {
        public string run_id,unity,backend,context,renderer;
        public int variant,shader_pass_count,declared_texture_properties,bound_texture_properties,shader_errors;
        public bool completed,source_candidate_supported;
        public string calibration;
        public Row[] rows;
    }
    static void Require(bool v,string why){if(!v)throw new InvalidOperationException(why);}
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Require(i>=0&&i+1<a.Length,"missing_arg");return a[i+1];}
    static Texture2D Solid(Color c){
        var t=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        var values=new Color[Size*Size];for(int i=0;i<values.Length;i++)values[i]=c;t.SetPixels(values);t.Apply(false,false);return t;
    }
    static RenderTexture Target(RenderTextureFormat fmt){
        Require(SystemInfo.SupportsRenderTextureFormat(fmt),"rt_support");
        var t=new RenderTexture(Size,Size,0,fmt,RenderTextureReadWrite.Linear);t.useMipMap=false;t.autoGenerateMips=false;
        t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;t.antiAliasing=1;
        Require(t.Create()&&t.IsCreated()&&t.format==fmt&&!t.sRGB&&t.depth==0,"rt_identity");return t;
    }
    static string Sample(Texture tex,RenderTexture witness,Material calibration){
        var old=RenderTexture.active;bool srgb=GL.sRGBWrite;var read=new Texture2D(Size,Size,TextureFormat.RGBAFloat,false,true);
        try{
            GL.sRGBWrite=false;Graphics.Blit(tex,witness,calibration,0);RenderTexture.active=witness;
            read.ReadPixels(new Rect(0,0,Size,Size),0,0,false);read.Apply(false,false);
            var colors=read.GetPixels();Require(colors.Length==Size*Size,"readback_size");
            using(var ms=new MemoryStream())using(var bw=new BinaryWriter(ms)){
                foreach(var c in colors){bw.Write(c.r);bw.Write(c.g);bw.Write(c.b);bw.Write(c.a);}
                bw.Flush();return Convert.ToBase64String(ms.ToArray());
            }
        }finally{RenderTexture.active=old;GL.sRGBWrite=srgb;UnityEngine.Object.DestroyImmediate(read);}
    }
    static string Id(RenderTexture rt,RenderTexture active,RenderTexture camera){
        return rt==null?"null":rt==active?"active":rt==camera?"camera":"other";
    }
    static void Persist(string path,string text){
        byte[] bytes=System.Text.Encoding.UTF8.GetBytes(text);
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read)){f.Write(bytes,0,bytes.Length);f.Flush(true);}
    }
    public static void Run(){
        int code=1;Material original=null,control=null;Texture2D seed=null,cameraSeed=null;
        var inputs=new Texture2D[2];RenderTexture witness=null;GameObject go=null;Camera camera=null;
        RenderTexture previous=RenderTexture.active;bool previousSRGB=GL.sRGBWrite;
        string output=Arg("-gtSpectrumReport");
        var report=new Report{run_id=Arg("-gtSpectrumRunId"),unity=Application.unityVersion,
            backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName,
            context="private_fixed_variant_builtin_vertex_authored_inputs",
            variant=int.Parse(Arg("-gtSpectrumVariant")),rows=new Row[0]};
        var rows=new List<Row>();
        try{
            Require(report.variant==0||report.variant==1,"variant");
            Require(Application.unityVersion=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan
                &&QualitySettings.activeColorSpace==ColorSpace.Linear,"context");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            go=new GameObject("Diagnostic main camera");go.tag="MainCamera";camera=go.AddComponent<Camera>();
            camera.enabled=true;camera.clearFlags=CameraClearFlags.Nothing;camera.cullingMask=0;
            const string path="Assets/GTBuiltinSourceDraw.shader";
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
            var witnessShader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/SpectrumBlitFloat.shader");
            Require(shader!=null&&witnessShader!=null&&witnessShader.isSupported,"shader_import");
            report.source_candidate_supported=shader.isSupported;
            Require(report.source_candidate_supported&&!ShaderUtil.ShaderHasError(shader),"candidate_shader_support");
            original=new Material(shader);control=new Material(witnessShader);
            report.shader_pass_count=original.passCount;Require(original.passCount==7&&control.passCount==7,"pass_count");
            var textureIds=new List<int>();
            for(int i=0;i<shader.GetPropertyCount();i++){
                if(shader.GetPropertyType(i)!=ShaderPropertyType.Texture)continue;
                report.declared_texture_properties++;
                Require(shader.GetPropertyTextureDimension(i)==TextureDimension.Tex2D,"non_2d_texture_property");
                textureIds.Add(shader.GetPropertyNameId(i));
            }
            Require(report.declared_texture_properties==2,"expected_original_texture_properties");
            witness=Target(RenderTextureFormat.ARGBFloat);seed=Solid(Seed);cameraSeed=Solid(CameraSeed);
            for(int i=0;i<inputs.Length;i++)inputs[i]=Solid(Inputs[i]);
            report.calibration=Sample(inputs[0],witness,control);
            foreach(var fmt in new[]{RenderTextureFormat.RGFloat,RenderTextureFormat.ARGBFloat}){
                var active=Target(fmt);var camTarget=Target(fmt);
                try{
                    camera.targetTexture=camTarget;
                    foreach(int pass in new[]{2,5})foreach(int input in new[]{0,1})foreach(string mode in new[]{"explicit","implicit"}){
                        // Bind both declared source texture slots, with authored values only.
                        int bound=0;foreach(int id in textureIds){original.SetTexture(id,inputs[input]);if(original.GetTexture(id)==inputs[input])bound++;}
                        Require(bound==textureIds.Count,"texture_binding");report.bound_texture_properties=bound;
                        GL.sRGBWrite=false;Graphics.Blit(seed,active,control,0);Graphics.Blit(cameraSeed,camTarget,control,0);
                        RenderTexture.active=active;GL.sRGBWrite=false;
                        var row=new Row{format=fmt.ToString(),pass=pass,input=input,mode=mode,
                            pre=new[]{Sample(active,witness,control),Sample(camTarget,witness,control)},
                            active_before=Id(RenderTexture.active,active,camTarget),camera_before=Id(camera.targetTexture,active,camTarget)};
                        Require(Camera.main==camera&&row.active_before=="active"&&row.camera_before=="camera","role_precondition");
                        Debug.Log("GT_BUILTIN_SOURCE_DRAW_PHASE "+report.variant+" "+fmt+" "+pass+" "+input+" "+mode+" pre");
                        if(mode=="explicit")Graphics.Blit(inputs[input],active,original,pass);else Graphics.Blit(inputs[input],original,pass);
                        row.active_after=Id(RenderTexture.active,active,camTarget);row.camera_after=Id(camera.targetTexture,active,camTarget);
                        row.post=new[]{Sample(active,witness,control),Sample(camTarget,witness,control)};
                        rows.Add(row);report.rows=new[]{row};
                        Persist(Path.Combine(Path.GetDirectoryName(output),fmt+"-"+pass+"-"+input+"-"+mode+".json"),JsonUtility.ToJson(report));
                    }
                }finally{
                    camera.targetTexture=null;RenderTexture.active=previous;active.Release();camTarget.Release();
                    UnityEngine.Object.DestroyImmediate(active);UnityEngine.Object.DestroyImmediate(camTarget);
                }
            }
            report.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");
            Require(report.shader_errors==0&&!ShaderUtil.ShaderHasError(shader),"post_draw_shader_errors");
            report.completed=true;code=0;
        }catch(Exception ex){Debug.LogError("GT_BUILTIN_SOURCE_DRAW_FAILURE "+ex.GetType().Name);}
        finally{
            report.rows=rows.ToArray();Persist(output,JsonUtility.ToJson(report,true));
            if(camera!=null)camera.targetTexture=null;RenderTexture.active=previous;GL.sRGBWrite=previousSRGB;
            if(go!=null)UnityEngine.Object.DestroyImmediate(go);
            if(original!=null)UnityEngine.Object.DestroyImmediate(original);if(control!=null)UnityEngine.Object.DestroyImmediate(control);
            if(seed!=null)UnityEngine.Object.DestroyImmediate(seed);if(cameraSeed!=null)UnityEngine.Object.DestroyImmediate(cameraSeed);
            foreach(var t in inputs)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
            if(witness!=null){witness.Release();UnityEngine.Object.DestroyImmediate(witness);}
            EditorApplication.Exit(code);
        }
    }
}
