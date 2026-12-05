// Authored source-free actual software Vulkan uniform upload witness.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Side=64;
    const float Tol=.0001f;
    static readonly string[] Public={"DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON"};
    static readonly Vector4[] MaterialValues={new Vector4(.125f,.25f,.375f,.5f),new Vector4(.625f,.75f,.875f,1)};
    static readonly Vector4[] GlobalValues={new Vector4(.75f,.5f,.25f,.125f),new Vector4(-.25f,.375f,.625f,.875f)};
    static readonly Vector3[] CameraPositions={new Vector3(0,0,-5),new Vector3(.5f,.25f,-4)};
    static readonly Vector3[] ObjectPositions={new Vector3(.25f,.5f,.75f),new Vector3(-.25f,.125f,.5f)};
    [Serializable] sealed class Region {
        public int lane,finitePixels,uniformPixels;
        public float[] value=new float[0];
    }
    [Serializable] sealed class Row {
        public int tag,context,arm,caseIndex,stage;
        public bool completed,exception,configExact,forward,keywordsExact,clearExact,cornerClear;
        public bool legacyClearObserved,legacyClearRgbExact,legacyClearAlphaExact,legacyClearAlphaOne,legacyClearUniform;
        public bool opaqueClearObserved,opaqueClearRgbExact,opaqueClearAlphaExact;
        public Region[] regions=new Region[0];
    }
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard";
        public bool sourceFree=true,guardVerified,vulkan,linear,shaderImportsExact,shaderNoErrors,settingsRestored,publicKeywordsUnchanged;
        public List<Row> rows=new List<Row>();
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("GT_uniform_context_guard");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"uniform-context-result.json"),JsonUtility.ToJson(r,true));}
    static bool Finite(float x){return !float.IsNaN(x)&&!float.IsInfinity(x);}
    static bool Eq(Color a,Color b){return Enumerable.Range(0,4).All(i=>Finite(a[i])&&Finite(b[i])&&Math.Abs(a[i]-b[i])<=Tol);}
    static bool RgbEq(Color a,Color b){return Enumerable.Range(0,3).All(i=>Finite(a[i])&&Finite(b[i])&&Math.Abs(a[i]-b[i])<=Tol);}
    static bool AlphaEq(Color a,float b){return Finite(a.a)&&Math.Abs(a.a-b)<=Tol;}
    static Region ReadRegion(Color[] p,int lane){
        var q=new Region{lane=lane};int center=8+8*lane;Color v=p[32*Side+center];
        if(Enumerable.Range(0,4).All(k=>Finite(v[k])))q.value=new[]{v.r,v.g,v.b,v.a};
        for(int y=30;y<34;y++)for(int x=center-2;x<center+2;x++){
            var a=p[y*Side+x];if(Enumerable.Range(0,4).All(k=>Finite(a[k])))q.finitePixels++;
            if(Eq(a,v))q.uniformPixels++;
        }
        return q;
    }
    static bool Corner(Color[] p,Color clear){
        for(int y=2;y<6;y++)for(int x=2;x<6;x++)if(!Eq(p[y*Side+x],clear))return false;
        return true;
    }
    static Mesh Quad(){
        var m=new Mesh{name="Authored clip-space quad"};
        m.vertices=new[]{new Vector3(-.875f,-.5f,0),new Vector3(-.875f,.5f,0),new Vector3(.875f,.5f,0),new Vector3(.875f,-.5f,0)};
        m.uv=new[]{new Vector2(0,0),new Vector2(0,1),new Vector2(1,1),new Vector2(1,0)};
        m.triangles=new[]{0,1,2,0,2,3};m.RecalculateBounds();return m;
    }
    static Color[] Draw(Camera cam,MeshRenderer renderer,Mesh mesh,Material mat,int context,Matrix4x4 matrix,Texture2D cpu){
        var old=RenderTexture.active;CommandBuffer cb=null;
        try{
            renderer.enabled=mat!=null&&context==1;
            cam.cullingMask=context==1?1<<29:0;
            if(renderer.enabled)renderer.sharedMaterial=mat;
            if(mat!=null&&context==0){
                cb=new CommandBuffer{name="Authored direct uniform context"};cb.DrawMesh(mesh,matrix,mat,0,0);cam.AddCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);
            }
            cam.Render();RenderTexture.active=cam.targetTexture;
            cpu.ReadPixels(new Rect(0,0,Side,Side),0,0,false);cpu.Apply(false,false);var px=cpu.GetPixels();Need(px.Length==Side*Side);return px;
        }finally{if(cb!=null){cam.RemoveCommandBuffer(CameraEvent.BeforeForwardOpaque,cb);cb.Release();}RenderTexture.active=old;}
    }
    static void RunCases(Shader[] shaders,Receipt r){
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var oldRt=RenderTexture.active;var oldSun=RenderSettings.sun;var oldShadows=QualitySettings.shadows;
        var oldPixel=QualitySettings.pixelLightCount;var oldGlobal=Shader.GetGlobalVector("_GTGlobalVector");
        bool[] oldKeys=Public.Select(k=>Shader.IsKeywordEnabled(k)).ToArray();
        Camera cam=null;MeshRenderer renderer=null;Light sun=null;Mesh mesh=null;RenderTexture rt=null;Texture2D cpu=null;
        Material[] mats=new Material[2];
        try{
            QualitySettings.shadows=ShadowQuality.Disable;QualitySettings.pixelLightCount=1;
            mesh=Quad();
            var g=new GameObject("Authored uniform receiver");g.layer=29;g.AddComponent<MeshFilter>().sharedMesh=mesh;
            renderer=g.AddComponent<MeshRenderer>();renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=false;
            renderer.lightProbeUsage=LightProbeUsage.Off;renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;renderer.enabled=false;
            var l=new GameObject("Authored directional light");sun=l.AddComponent<Light>();sun.type=LightType.Directional;
            sun.cullingMask=1<<29;sun.renderMode=LightRenderMode.ForcePixel;sun.shadows=LightShadows.None;RenderSettings.sun=sun;
            var cg=new GameObject("Authored uniform camera");cam=cg.AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.orthographicSize=2;
            cam.aspect=1;cam.nearClipPlane=.1f;cam.farClipPlane=20;cam.renderingPath=RenderingPath.Forward;cam.allowMSAA=false;cam.allowHDR=true;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.03125f,.0625f,.09375f,.25f);cam.useOcclusionCulling=false;
            rt=new RenderTexture(Side,Side,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);rt.antiAliasing=1;Need(rt.Create());cam.targetTexture=rt;
            cpu=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            for(int i=0;i<2;i++)mats[i]=new Material(shaders[i]);
            for(int tag=0;tag<2;tag++)for(int context=0;context<2;context++)for(int arm=0;arm<2;arm++)for(int ci=0;ci<3;ci++)for(int stage=0;stage<2;stage++){
                var q=new Row{tag=tag,context=context,arm=arm,caseIndex=ci,stage=stage};r.rows.Add(q);
                try{
                    int value=ci==1?1:0;var mat=mats[tag];
                    cam.transform.position=CameraPositions[value];cam.transform.rotation=Quaternion.identity;
                    renderer.transform.position=ObjectPositions[value];renderer.transform.rotation=Quaternion.identity;renderer.transform.localScale=Vector3.one;
                    sun.color=value==0?new Color(.25f,.5f,.75f):new Color(.875f,.375f,.125f);
                    sun.intensity=value==0?1:1.5f;sun.transform.rotation=Quaternion.Euler(value==0?30:65,value==0?25:75,0);
                    Shader.SetGlobalVector("_GTGlobalVector",GlobalValues[value]);mat.SetVector("_GTMaterialVector",MaterialValues[value]);
                    if(arm==1)mat.EnableKeyword("GT_PACKED_BINDINGS");else mat.DisableKeyword("GT_PACKED_BINDINGS");
                    if(stage==0)mat.EnableKeyword("GT_READ_VERTEX");else mat.DisableKeyword("GT_READ_VERTEX");
                    q.keywordsExact=mat.IsKeywordEnabled("GT_PACKED_BINDINGS")== (arm==1)&&mat.IsKeywordEnabled("GT_READ_VERTEX")== (stage==0);
                    q.configExact=cam.transform.position==CameraPositions[value]&&renderer.transform.position==ObjectPositions[value]&&mat.GetVector("_GTMaterialVector")==MaterialValues[value]&&Shader.GetGlobalVector("_GTGlobalVector")==GlobalValues[value]&&sun.enabled&&sun.type==LightType.Directional&&RenderSettings.sun==sun;
                    var matrix=Matrix4x4.TRS(ObjectPositions[value],Quaternion.identity,Vector3.one);
                    // Independently characterize the previous nonopaque clear; it is not an admission guard for the new opaque draw.
                    var legacy=new Color(.03125f,.0625f,.09375f,.25f);
                    cam.backgroundColor=legacy;
                    var legacyPixels=Draw(cam,renderer,mesh,null,context,matrix,cpu);
                    q.legacyClearObserved=true;
                    q.legacyClearRgbExact=legacyPixels.All(x=>RgbEq(x,legacy));
                    q.legacyClearAlphaExact=legacyPixels.All(x=>AlphaEq(x,legacy.a));
                    q.legacyClearAlphaOne=legacyPixels.All(x=>AlphaEq(x,1));
                    q.legacyClearUniform=legacyPixels.All(x=>Eq(x,legacyPixels[0]));
                    // Exact opaque black, as in the successful source-free ForwardBase camera canary.
                    cam.backgroundColor=new Color(0,0,0,1);
                    var clear=Draw(cam,renderer,mesh,null,context,matrix,cpu);
                    q.opaqueClearObserved=true;
                    q.opaqueClearRgbExact=clear.All(x=>RgbEq(x,cam.backgroundColor));
                    q.opaqueClearAlphaExact=clear.All(x=>AlphaEq(x,cam.backgroundColor.a));
                    q.clearExact=clear.All(x=>Eq(x,cam.backgroundColor));
                    var pixels=Draw(cam,renderer,mesh,mat,context,matrix,cpu);
                    q.forward=cam.actualRenderingPath==RenderingPath.Forward;q.cornerClear=Corner(pixels,cam.backgroundColor);
                    q.regions=Enumerable.Range(0,7).Select(i=>ReadRegion(pixels,i)).ToArray();q.completed=true;
                }catch(Exception){q.exception=true;}finally{Save(r);}
            }
        }finally{
            if(cam!=null)cam.targetTexture=null;RenderTexture.active=null;
            if(cam!=null)UnityEngine.Object.DestroyImmediate(cam.gameObject);
            if(renderer!=null)UnityEngine.Object.DestroyImmediate(renderer.gameObject);
            if(sun!=null)UnityEngine.Object.DestroyImmediate(sun.gameObject);
            foreach(var m in mats)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
            if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            RenderSettings.sun=oldSun;QualitySettings.shadows=oldShadows;QualitySettings.pixelLightCount=oldPixel;RenderTexture.active=oldRt;Shader.SetGlobalVector("_GTGlobalVector",oldGlobal);
            r.settingsRestored=RenderSettings.sun==oldSun&&QualitySettings.shadows==oldShadows&&QualitySettings.pixelLightCount==oldPixel&&RenderTexture.active==oldRt&&Shader.GetGlobalVector("_GTGlobalVector")==oldGlobal;
            r.publicKeywordsUnchanged=Public.Select(k=>Shader.IsKeywordEnabled(k)).SequenceEqual(oldKeys);
        }
    }
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};int rc=2;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.linear=(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1;Need(r.vulkan&&r.linear);
            var shaders=new[]{AssetDatabase.LoadAssetAtPath<Shader>("Assets/UniformBindingContextForward.shader"),AssetDatabase.LoadAssetAtPath<Shader>("Assets/UniformBindingContextUntagged.shader")};
            r.shaderImportsExact=shaders.All(s=>s!=null&&s.isSupported);Need(r.shaderImportsExact);
            r.phase="authored_draws";Save(r);RunCases(shaders,r);r.shaderNoErrors=shaders.All(s=>!ShaderUtil.ShaderHasError(s));
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
