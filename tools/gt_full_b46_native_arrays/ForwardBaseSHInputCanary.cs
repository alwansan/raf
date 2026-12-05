// Authored independent calibration of supported renderer-provided SH input.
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
    static readonly string[] Names={"unity_SHAr","unity_SHAg","unity_SHAb","unity_SHBr","unity_SHBg","unity_SHBb","unity_SHC"};
    static readonly string[] Public={"DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON"};
    [Serializable] sealed class Frame {
        public int index,method,step,left,right,outside,invalid,mask=-1,repeatDelta,restoreDelta=-1;
        public bool instancing,propertyBlocksExact,configurationExact,forward,finite;
    }
    [Serializable] sealed class Result {
        public string runId,phase="guard";
        public bool guardVerified,vulkan,linear,shaderImported,shaderNoError,instancingSupported,settingsRestored,publicKeywordsUnchanged;
        public List<Frame> frames=new List<Frame>();
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("GT_SH_input_canary");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var h=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();Need(h.Length==1&&h[0]+1<a.Length);return a[h[0]+1];}
    static void Save(Result r){File.WriteAllText(Path.Combine(Priv,"sh-input-result.json"),JsonUtility.ToJson(r,true));}
    static bool Eq(float a,float b)=>Math.Abs(a-b)<=.0002f;
    static bool Fin(float a)=>!float.IsNaN(a)&&!float.IsInfinity(a);
    static bool Eq(Color a,Color b)=>Eq(a.r,b.r)&&Eq(a.g,b.g)&&Eq(a.b,b.b)&&Eq(a.a,b.a);
    static int Delta(Color[] a,Color[] b){Need(a.Length==b.Length);return Enumerable.Range(0,a.Length).Count(i=>!Eq(a[i],b[i]));}
    static int Decode(float v){for(int i=0;i<32;i++)if(Eq(v,(8*i+4)/255f))return i;return -1;}
    static Color Expected(int receiver,int step){
        if(step==1)return receiver==0?new Color(.625f,.75f,.875f,0):new Color(.875f,.625f,.75f,0);
        return receiver==0?new Color(.125f,.25f,.375f,0):new Color(.375f,.125f,.25f,0);
    }
    static Vector4[] Packed(Color c)=>new[]{new Vector4(0,0,0,c.r),new Vector4(0,0,0,c.g),new Vector4(0,0,0,c.b),Vector4.zero,Vector4.zero,Vector4.zero,new Vector4(0,0,0,1)};
    static bool Apply(MeshRenderer renderer,int method,Color value){
        renderer.lightProbeUsage=LightProbeUsage.CustomProvided;
        var p=new MaterialPropertyBlock();var expected=Packed(value);
        if(method==0){for(int i=0;i<7;i++)p.SetVector(Names[i],expected[i]);}
        else{
            var sh=new SphericalHarmonicsL2();sh[0,0]=value.r;sh[1,0]=value.g;sh[2,0]=value.b;
            p.CopySHCoefficientArraysFrom(new[]{sh});
        }
        renderer.SetPropertyBlock(p);
        var read=new MaterialPropertyBlock();renderer.GetPropertyBlock(read);
        for(int i=0;i<7;i++){
            Vector4 v;
            if(method==0)v=read.GetVector(Names[i]);
            else{var a=read.GetVectorArray(Names[i]);if(a==null||a.Length!=1)return false;v=a[0];}
            if(!v.Equals(expected[i]))return false;
        }
        return renderer.lightProbeUsage==LightProbeUsage.CustomProvided;
    }
    static Mesh Quad(){
        var m=new Mesh();
        m.vertices=new[]{new Vector3(-.6f,-.6f,0),new Vector3(-.6f,.6f,0),new Vector3(.6f,.6f,0),new Vector3(.6f,-.6f,0)};
        m.normals=Enumerable.Repeat(Vector3.back,4).ToArray();m.triangles=new[]{0,1,2,0,2,3};m.RecalculateBounds();return m;
    }
    static MeshRenderer Receiver(Mesh mesh,Material mat,float x){
        var g=new GameObject("Authored SH receiver");g.layer=29;g.transform.position=new Vector3(x,0,0);
        g.AddComponent<MeshFilter>().sharedMesh=mesh;var r=g.AddComponent<MeshRenderer>();r.sharedMaterial=mat;
        r.shadowCastingMode=ShadowCastingMode.Off;r.receiveShadows=false;r.reflectionProbeUsage=ReflectionProbeUsage.Off;return r;
    }
    static Color[] Pixels(Camera cam,Texture2D cpu){
        var old=RenderTexture.active;
        try{cam.Render();RenderTexture.active=cam.targetTexture;cpu.ReadPixels(new Rect(0,0,Side,Side),0,0,false);cpu.Apply(false,false);return cpu.GetPixels();}
        finally{RenderTexture.active=old;}
    }
    static void Cases(Shader sh,Result r){
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var oldRt=RenderTexture.active;var oldSun=RenderSettings.sun;var oldShadows=QualitySettings.shadows;int oldPixels=QualitySettings.pixelLightCount;
        var oldKeywords=Public.Select(k=>Shader.IsKeywordEnabled(k)).ToArray();
        Material mat=null;Mesh mesh=null;MeshRenderer a=null,b=null;Camera cam=null;Light sun=null;Texture2D cpu=null;RenderTexture rt=null;
        try{
            QualitySettings.shadows=ShadowQuality.Disable;QualitySettings.pixelLightCount=1;
            mat=new Material(sh);mesh=Quad();a=Receiver(mesh,mat,-1);b=Receiver(mesh,mat,1);
            var lg=new GameObject("Authored fixed directional");lg.layer=29;sun=lg.AddComponent<Light>();sun.type=LightType.Directional;sun.renderMode=LightRenderMode.ForcePixel;sun.shadows=LightShadows.None;sun.cullingMask=1<<29;sun.intensity=1;sun.color=Color.white;RenderSettings.sun=sun;
            var cg=new GameObject("Authored SH camera");cg.transform.position=new Vector3(0,0,-5);cam=cg.AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.orthographicSize=2;cam.aspect=1;cam.nearClipPlane=.1f;cam.farClipPlane=20;cam.renderingPath=RenderingPath.Forward;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=Color.clear;cam.cullingMask=1<<29;cam.allowHDR=true;cam.allowMSAA=false;cam.useOcclusionCulling=false;
            rt=new RenderTexture(Side,Side,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);rt.antiAliasing=1;Need(rt.Create());cam.targetTexture=rt;cpu=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            a.enabled=b.enabled=false;var clear=Pixels(cam,cpu);Need(Delta(clear,Pixels(cam,cpu))==0&&clear.All(x=>Eq(x,Color.clear)));
            a.enabled=b.enabled=true;
            for(int method=0;method<2;method++)for(int inst=0;inst<2;inst++){
                Color[] initial=null;bool[] geometry=null;mat.enableInstancing=inst==1;
                for(int step=0;step<3;step++){
                    var q=new Frame{index=r.frames.Count,method=method,step=step,instancing=inst==1,finite=true};r.frames.Add(q);
                    var ea=Expected(0,step);var eb=Expected(1,step);
                    q.propertyBlocksExact=Apply(a,method,ea)&Apply(b,method,eb);
                    var p=Pixels(cam,cpu);var repeat=Pixels(cam,cpu);q.repeatDelta=Delta(p,repeat);
                    q.forward=cam.actualRenderingPath==RenderingPath.Forward;
                    q.configurationExact=a.enabled&&b.enabled&&a.sharedMaterial==mat&&b.sharedMaterial==mat&&a.lightProbeUsage==LightProbeUsage.CustomProvided&&b.lightProbeUsage==LightProbeUsage.CustomProvided&&mat.enableInstancing==(inst==1)&&sun.enabled&&sun.shadows==LightShadows.None&&QualitySettings.pixelLightCount==1&&cam.cullingMask==(1<<29)&&cam.targetTexture==rt;
                    var covered=p.Select((c,i)=>!Eq(c,clear[i])).ToArray();
                    if(step==0){initial=p;geometry=covered;}
                    if(step==2)q.restoreDelta=Delta(initial,p);
                    int mask=-1;
                    for(int i=0;i<p.Length;i++){
                        var c=p[i];if(!Fin(c.r)||!Fin(c.g)||!Fin(c.b)||!Fin(c.a)){q.finite=false;continue;}
                        int x=i%Side,y=i/Side;
                        bool interior=(x>=9&&x<=22||x>=41&&x<=54)&&y>=24&&y<=39;
                        bool allowed=(x>=5&&x<=26||x>=37&&x<=58)&&y>=20&&y<=43;
                        if(covered[i]!=geometry[i]||(interior&&!covered[i])||(!allowed&&covered[i]))q.outside++;
                        if(!covered[i])continue;
                        bool left=i%Side<Side/2;if(left)q.left++;else q.right++;
                        var e=left?ea:eb;int m=Decode(c.a);
                        if(m<0||!Eq(c.r,e.r)||!Eq(c.g,e.g)||!Eq(c.b,e.b)){q.invalid++;continue;}
                        if(mask<0)mask=m;else if(mask!=m)q.invalid++;
                    }
                    if(q.invalid==0&&q.left>0&&q.right>0)q.mask=mask;
                    Save(r);
                }
            }
        }finally{
            if(cam!=null)cam.targetTexture=null;RenderTexture.active=null;
            if(a!=null){a.SetPropertyBlock(null);UnityEngine.Object.DestroyImmediate(a.gameObject);}
            if(b!=null){b.SetPropertyBlock(null);UnityEngine.Object.DestroyImmediate(b.gameObject);}
            if(cam!=null)UnityEngine.Object.DestroyImmediate(cam.gameObject);
            if(sun!=null)UnityEngine.Object.DestroyImmediate(sun.gameObject);
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            RenderTexture.active=oldRt;RenderSettings.sun=oldSun;QualitySettings.shadows=oldShadows;QualitySettings.pixelLightCount=oldPixels;
            r.settingsRestored=RenderTexture.active==oldRt&&RenderSettings.sun==oldSun&&QualitySettings.shadows==oldShadows&&QualitySettings.pixelLightCount==oldPixels;
            r.publicKeywordsUnchanged=Public.Select(k=>Shader.IsKeywordEnabled(k)).SequenceEqual(oldKeywords);
        }
    }
    public static void Run(){
        var r=new Result();int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&Application.unityVersion=="2021.3.45f2"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.linear=(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1;Need(r.vulkan&&r.linear);
            r.instancingSupported=SystemInfo.supportsInstancing;Need(r.instancingSupported);
            var s=AssetDatabase.LoadAssetAtPath<Shader>("Assets/ForwardBaseSHInputCanary.shader");r.shaderImported=s!=null&&s.isSupported;Need(r.shaderImported);
            r.phase="camera";Save(r);Cases(s,r);r.shaderNoError=!ShaderUtil.ShaderHasError(s);r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
