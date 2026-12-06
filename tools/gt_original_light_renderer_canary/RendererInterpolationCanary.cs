// Isolated authored test only: verified ordered interpolation, not a game provider.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation
{
    const string Priv="/github/workspace/gt-mip-import-private";
    const int Side=64;
    static readonly Vector4[] A={new Vector4(-.5f,.25f,2,.5f),new Vector4(.5f,-.25f,1.5f,.75f)};
    static readonly Vector4[] B={new Vector4(1.5f,1.25f,-.5f,1),new Vector4(-1.5f,2.25f,.25f,.25f)};
    static readonly float[] Arms={-1,0,.75f,1,2};
    [Serializable] sealed class Frame
    {
        public int arm,step,mode,left,right,invalid,outside,repeatDelta,restoreDelta=-1,transportDelta=-1,changed=-1;
        public bool finite,cpuExact,propertyBlocksExact,configurationExact,forward;
    }
    [Serializable] sealed class Result
    {
        public string runId,phase="guard";
        public bool guardVerified,vulkan,linear,shaderImported,shaderNoError,clearVerified,settingsRestored;
        public List<Frame> frames=new List<Frame>();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_renderer_interpolation_canary");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var h=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();Need(h.Length==1&&h[0]+1<a.Length);return a[h[0]+1];}
    static void Save(Result r){File.WriteAllText(Path.Combine(Priv,"renderer-interpolation-result.json"),JsonUtility.ToJson(r,true));}
    static bool Fin(float x)=>!float.IsNaN(x)&&!float.IsInfinity(x);
    static bool Eq(float a,float b)=>Math.Abs(a-b)<=.00001f;
    static bool Eq(Color a,Color b)=>Eq(a.r,b.r)&&Eq(a.g,b.g)&&Eq(a.b,b.b)&&Eq(a.a,b.a);
    static int Delta(Color[] a,Color[] b){Need(a.Length==b.Length);return Enumerable.Range(0,a.Length).Count(i=>!Eq(a[i],b[i]));}
    // Source-proven order; clamp preserves -0 and NaN. GPU arms use finite dyadic inputs only.
    static float Candidate(float a,float b,float t){if(t<0)t=0;else if(t>1)t=1;return a+(b-a)*t;}
    static Vector4 Candidate(Vector4 a,Vector4 b,float t)=>new Vector4(Candidate(a.x,b.x,t),Candidate(a.y,b.y,t),Candidate(a.z,b.z,t),Candidate(a.w,b.w,t));
    // Independent rational convex combination on finite dyadic samples.
    static float Oracle(float a,float b,float t){double w=Math.Max(0.0,Math.Min(1.0,(double)t));return (float)((1-w)*(double)a+w*(double)b);}
    static Vector4 Oracle(Vector4 a,Vector4 b,float t)=>new Vector4(Oracle(a.x,b.x,t),Oracle(a.y,b.y,t),Oracle(a.z,b.z,t),Oracle(a.w,b.w,t));
    static float Weight(int receiver,int arm,int step)=>step==1?Arms[receiver==0?arm:Arms.Length-1-arm]:(receiver==0?.25f:.5f);
    static bool Apply(MeshRenderer r,int receiver,float t,int mode)
    {
        Vector4 a=A[receiver],b=B[receiver],c=Candidate(a,b,t);
        var p=new MaterialPropertyBlock();p.SetVector("_GTColor",c);p.SetVector("_GTA",a);p.SetVector("_GTB",b);p.SetFloat("_GTT",t);p.SetFloat("_GTMode",mode);
        r.SetPropertyBlock(p);var q=new MaterialPropertyBlock();r.GetPropertyBlock(q);
        return q.GetVector("_GTColor").Equals(c)&&q.GetVector("_GTA").Equals(a)&&q.GetVector("_GTB").Equals(b)&&q.GetFloat("_GTT")==t&&q.GetFloat("_GTMode")==mode;
    }
    static Mesh Quad(){var m=new Mesh();m.vertices=new[]{new Vector3(-.6f,-.6f,0),new Vector3(-.6f,.6f,0),new Vector3(.6f,.6f,0),new Vector3(.6f,-.6f,0)};m.normals=Enumerable.Repeat(Vector3.back,4).ToArray();m.triangles=new[]{0,1,2,0,2,3};m.RecalculateBounds();return m;}
    static MeshRenderer Receiver(Mesh mesh,Material mat,float x){var g=new GameObject("Authored interpolation receiver");g.layer=29;g.transform.position=new Vector3(x,0,0);g.AddComponent<MeshFilter>().sharedMesh=mesh;var r=g.AddComponent<MeshRenderer>();r.sharedMaterial=mat;r.shadowCastingMode=ShadowCastingMode.Off;r.receiveShadows=false;r.lightProbeUsage=LightProbeUsage.Off;r.reflectionProbeUsage=ReflectionProbeUsage.Off;return r;}
    static Color[] Pixels(Camera cam,Texture2D cpu){var old=RenderTexture.active;try{cam.Render();RenderTexture.active=cam.targetTexture;cpu.ReadPixels(new Rect(0,0,Side,Side),0,0,false);cpu.Apply(false,false);return cpu.GetPixels();}finally{RenderTexture.active=old;}}
    static Color ColorOf(Vector4 v)=>new Color(v.x,v.y,v.z,v.w);
    static void Cases(Shader sh,Result r)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var old=RenderTexture.active;Material mat=null;Mesh mesh=null;MeshRenderer a=null,b=null;Camera cam=null;RenderTexture rt=null;Texture2D cpu=null;
        try{
            mat=new Material(sh);mat.enableInstancing=false;mesh=Quad();a=Receiver(mesh,mat,-1);b=Receiver(mesh,mat,1);
            var g=new GameObject("Authored interpolation camera");g.transform.position=new Vector3(0,0,-5);cam=g.AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.orthographicSize=2;cam.aspect=1;cam.nearClipPlane=.1f;cam.farClipPlane=20;cam.renderingPath=RenderingPath.Forward;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=Color.clear;cam.cullingMask=1<<29;cam.allowHDR=true;cam.allowMSAA=false;cam.useOcclusionCulling=false;
            Need(SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat));rt=new RenderTexture(Side,Side,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);rt.antiAliasing=1;Need(rt.Create());cam.targetTexture=rt;cpu=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
            a.enabled=b.enabled=false;var clear=Pixels(cam,cpu);r.clearVerified=Delta(clear,Pixels(cam,cpu))==0&&clear.All(c=>Eq(c,Color.clear));Need(r.clearVerified);a.enabled=b.enabled=true;
            for(int arm=0;arm<Arms.Length;arm++){
                Color[][] initial=new Color[2][];bool[] geometry=null;
                for(int step=0;step<3;step++){
                    Color[] transport=null;
                    float ta=Weight(0,arm,step),tb=Weight(1,arm,step);
                    var ea=Oracle(A[0],B[0],ta);var eb=Oracle(A[1],B[1],tb);
                    for(int mode=0;mode<2;mode++){
                        var f=new Frame{arm=arm,step=step,mode=mode,finite=true};r.frames.Add(f);
                        f.cpuExact=Candidate(A[0],B[0],ta).Equals(ea)&&Candidate(A[1],B[1],tb).Equals(eb);
                        f.propertyBlocksExact=Apply(a,0,ta,mode)&Apply(b,1,tb,mode);
                        f.forward=cam.actualRenderingPath==RenderingPath.Forward;
                        f.configurationExact=a.enabled&&b.enabled&&a.sharedMaterial==mat&&b.sharedMaterial==mat&&!mat.enableInstancing&&cam.targetTexture==rt&&cam.cullingMask==(1<<29);
                        var p=Pixels(cam,cpu);f.repeatDelta=Delta(p,Pixels(cam,cpu));if(mode==0)transport=p;else f.transportDelta=Delta(transport,p);
                        var covered=p.Select((c,i)=>!Eq(c,clear[i])).ToArray();
                        if(step==0&&mode==0)geometry=covered;
                        if(step==0)initial[mode]=p;
                        if(step==1)f.changed=Delta(initial[mode],p);
                        if(step==2)f.restoreDelta=Delta(initial[mode],p);
                        for(int i=0;i<p.Length;i++){
                            var c=p[i];if(!Fin(c.r)||!Fin(c.g)||!Fin(c.b)||!Fin(c.a)){f.finite=false;continue;}
                            int x=i%Side,y=i/Side;
                            bool interior=(x>=9&&x<=22||x>=41&&x<=54)&&y>=24&&y<=39;
                            bool allowed=(x>=5&&x<=26||x>=37&&x<=58)&&y>=20&&y<=43;
                            if(covered[i]!=geometry[i]||(interior&&!covered[i])||(!allowed&&covered[i]))f.outside++;
                            if(!covered[i])continue;
                            bool left=x<Side/2;if(left)f.left++;else f.right++;
                            if(!Eq(c,ColorOf(left?ea:eb)))f.invalid++;
                        }
                        Save(r);
                    }
                }
            }
        }finally{
            if(cam!=null)cam.targetTexture=null;RenderTexture.active=null;
            if(a!=null){a.SetPropertyBlock(null);UnityEngine.Object.DestroyImmediate(a.gameObject);}
            if(b!=null){b.SetPropertyBlock(null);UnityEngine.Object.DestroyImmediate(b.gameObject);}
            if(cam!=null)UnityEngine.Object.DestroyImmediate(cam.gameObject);
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            RenderTexture.active=old;r.settingsRestored=RenderTexture.active==old;
        }
    }
    public static void Run(){
        var r=new Result();int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&Application.unityVersion=="2021.3.45f2"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.linear=(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1;Need(r.vulkan&&r.linear);
            var s=AssetDatabase.LoadAssetAtPath<Shader>("Assets/RendererInterpolationCanary.shader");r.shaderImported=s!=null&&s.isSupported;Need(r.shaderImported);
            r.phase="camera";Save(r);Cases(s,r);r.shaderNoError=!ShaderUtil.ShaderHasError(s);r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
