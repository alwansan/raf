// Isolated camera-driven ForwardBase keyword witness. Never enable engine keywords manually.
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
    const string Reference="GT_REFERENCE_MARKER";
    static readonly string[] Public={"DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON"};
    [Serializable] sealed class Region {
        public int clearPixels,markerPixels,invalidPixels,vertexMask=-1,fragmentMask=-1;
    }
    [Serializable] sealed class Row {
        public int index,visibleCount,pointCount,pixelLightCount,probeCount,referenceVertex=-1,referenceFragment=-1;
        public bool completed,exception,forward,referenceEnabled,directionalEnabled,shadowRequested,probeBlendRequested,instancingRequested,configurationExact;
        public Region[] regions;
    }
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard";
        public bool sourceFree=true,guardVerified,vulkan,linear,shaderImported,shaderImportHasError,settingsRestored,publicKeywordStateUnchanged,instancingSupported;
        public bool activeRtRestored,shadowQualityRestored,shadowDistanceRestored,pixelLightCountRestored,sunRestored,sunMatchedBeforeLightTeardown;
        public List<Row> rows=new List<Row>();
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("GT_forwardbase_camera_canary");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();var h=Enumerable.Range(0,a.Length).Where(i=>a[i]==k).ToArray();Need(h.Length==1&&h[0]+1<a.Length);return a[h[0]+1];}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"forwardbase-camera-result.json"),JsonUtility.ToJson(r,true));}
    static int Decode(byte v){
        int best=-1;for(int i=0;i<32;i++)if(Math.Abs((int)v-(8*i+4))<=1){Need(best==-1);best=i;}
        return best;
    }
    static Region Observe(Color32[] p,int cx,int cy) {
        var q=new Region();int v=-1,f=-1;bool uniform=true;
        for(int y=cy-4;y<cy+4;y++)for(int x=cx-4;x<cx+4;x++){
            var a=p[y*64+x];int dv=Decode(a.r),df=Decode(a.g);
            if(a.r<=1&&a.g<=1&&a.b<=1&&a.a>=254){q.clearPixels++;continue;}
            if(dv>=0&&df>=0&&Math.Abs((int)a.b-173)<=1&&a.a>=254){
                q.markerPixels++;
                if(v<0){v=dv;f=df;}else uniform&=v==dv&&f==df;
            }else q.invalidPixels++;
        }
        if(q.markerPixels==64&&uniform){q.vertexMask=v;q.fragmentMask=f;}
        return q;
    }
    static Mesh Quad(){
        var m=new Mesh();m.name="Authored quad";
        m.vertices=new[]{new Vector3(-0.60f,-0.60f,0),new Vector3(-0.60f,0.60f,0),new Vector3(0.60f,0.60f,0),new Vector3(0.60f,-0.60f,0)};
        m.normals=Enumerable.Repeat(Vector3.back,4).ToArray();m.triangles=new[]{0,1,2,0,2,3};m.RecalculateBounds();return m;
    }
    static MeshRenderer RendererAt(string name,Mesh mesh,Material mat,Vector3 pos){
        var g=new GameObject(name);g.layer=29;g.transform.position=pos;
        g.AddComponent<MeshFilter>().sharedMesh=mesh;var r=g.AddComponent<MeshRenderer>();
        r.sharedMaterial=mat;r.shadowCastingMode=ShadowCastingMode.Off;r.receiveShadows=true;
        r.lightProbeUsage=LightProbeUsage.Off;r.reflectionProbeUsage=ReflectionProbeUsage.Off;
        return r;
    }
    static Light NewLight(string name,LightType type,Vector3 pos,LightRenderMode mode){
        var g=new GameObject(name);g.layer=29;g.transform.position=pos;var l=g.AddComponent<Light>();
        l.type=type;l.renderMode=mode;l.color=Color.white;l.intensity=1;l.range=8;l.cullingMask=1<<29;l.shadows=LightShadows.None;return l;
    }
    static int ProbeCount(){var p=LightmapSettings.lightProbes;return p==null?0:p.count;}
    static void RunCases(Shader shader,Receipt r){
        // A fresh unsaved scene ensures no preexisting cameras, lights or geometry.
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var oldRt=RenderTexture.active;var oldSun=RenderSettings.sun;
        var oldShadows=QualitySettings.shadows;float oldDist=QualitySettings.shadowDistance;int oldPixels=QualitySettings.pixelLightCount;
        bool[] oldKeywords=Public.Select(k=>Shader.IsKeywordEnabled(k)).ToArray();
        Material mat=null;Mesh mesh=null;Texture2D cpu=null;RenderTexture rt=null;Camera cam=null;
        MeshRenderer a=null,b=null,caster=null;Light sun=null;var points=new List<Light>();
        try {
            QualitySettings.pixelLightCount=1;QualitySettings.shadowDistance=30;
            mat=new Material(shader);mesh=Quad();
            a=RendererAt("Authored receiver A",mesh,mat,Vector3.zero);
            b=RendererAt("Authored receiver B",mesh,mat,new Vector3(1,0,0));
            caster=RendererAt("Authored shadow-only caster",mesh,mat,new Vector3(0,0,-0.5f));
            caster.shadowCastingMode=ShadowCastingMode.ShadowsOnly;caster.receiveShadows=false;
            sun=NewLight("Authored directional",LightType.Directional,new Vector3(0,0,-3),LightRenderMode.ForcePixel);
            RenderSettings.sun=sun;
            for(int i=0;i<4;i++)points.Add(NewLight("Authored vertex point",LightType.Point,new Vector3((i%2==0?-1f:1f),(i<2?-1f:1f),-1),LightRenderMode.ForceVertex));
            var cg=new GameObject("Authored forward camera");cg.transform.position=new Vector3(0,0,-5);
            cam=cg.AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.orthographicSize=2;cam.aspect=1;
            cam.nearClipPlane=0.1f;cam.farClipPlane=20;cam.renderingPath=RenderingPath.Forward;cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new Color(0,0,0,1);cam.cullingMask=1<<29;cam.allowHDR=false;cam.allowMSAA=false;cam.useOcclusionCulling=false;
            rt=new RenderTexture(64,64,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);rt.antiAliasing=1;rt.filterMode=FilterMode.Point;
            Need(rt.Create());cam.targetTexture=rt;cpu=new Texture2D(64,64,TextureFormat.RGBA32,false,true);
            for(int i=0;i<13;i++){
                var q=new Row{index=i};r.rows.Add(q);
                try{
                    bool dual=i>=10,reference=i==1||i==2,vertex=i==4,shadows=i==6,blend=i==8,inst=i==11;
                    a.enabled=i!=0;b.enabled=dual;caster.enabled=shadows;
                    a.transform.position=dual?new Vector3(-1,0,0):Vector3.zero;
                    b.transform.position=new Vector3(1,0,0);
                    sun.enabled=true;sun.shadows=shadows?LightShadows.Hard:LightShadows.None;
                    QualitySettings.shadows=shadows?ShadowQuality.All:ShadowQuality.Disable;
                    foreach(var l in points)l.enabled=vertex;
                    cam.depthTextureMode=shadows?DepthTextureMode.Depth:DepthTextureMode.None;
                    a.lightProbeUsage=b.lightProbeUsage=blend?LightProbeUsage.BlendProbes:LightProbeUsage.Off;
                    mat.enableInstancing=inst;
                    if(reference){
                        mat.EnableKeyword(Reference);q.referenceVertex=i==1?0:31;q.referenceFragment=i==1?31:0;
                        mat.SetVector("_GTReference",new Vector4(q.referenceVertex,q.referenceFragment,0,0));
                    }else {mat.DisableKeyword(Reference);mat.SetVector("_GTReference",Vector4.zero);}
                    q.visibleCount=(a.enabled?1:0)+(b.enabled?1:0);
                    q.pointCount=points.Count(x=>x.enabled);q.pixelLightCount=QualitySettings.pixelLightCount;q.probeCount=ProbeCount();
                    q.referenceEnabled=mat.IsKeywordEnabled(Reference);q.directionalEnabled=sun.enabled;
                    q.shadowRequested=sun.shadows!=LightShadows.None&&QualitySettings.shadows!=ShadowQuality.Disable&&caster.enabled;
                    q.probeBlendRequested=a.lightProbeUsage==LightProbeUsage.BlendProbes&&b.lightProbeUsage==LightProbeUsage.BlendProbes;
                    q.instancingRequested=mat.enableInstancing;
                    q.configurationExact=q.visibleCount==(i==0?0:dual?2:1)&&q.pointCount==(vertex?4:0)&&q.pixelLightCount==1&&q.directionalEnabled&&q.referenceEnabled==reference&&q.shadowRequested==shadows&&q.probeBlendRequested==blend&&q.instancingRequested==inst;
                    cam.Render();q.forward=cam.actualRenderingPath==RenderingPath.Forward;
                    RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,64,64),0,0,false);cpu.Apply(false,false);
                    var px=cpu.GetPixels32();Need(px.Length==4096);
                    // Fixed interior sample windows: center, left, right, clear corner.
                    q.regions=new[]{Observe(px,32,32),Observe(px,16,32),Observe(px,48,32),Observe(px,6,6)};
                    q.completed=true;
                }catch(Exception){q.exception=true;}finally{Save(r);}
            }
        }finally{
            if(cam!=null)cam.targetTexture=null;
            RenderTexture.active=null;
            // A null explicit sun may resolve to the remaining directional light.
            // Capture the old check, then remove authored lights before restoring.
            RenderSettings.sun=oldSun;
            r.sunMatchedBeforeLightTeardown=RenderSettings.sun==oldSun;
            if(cam!=null)UnityEngine.Object.DestroyImmediate(cam.gameObject);
            if(a!=null)UnityEngine.Object.DestroyImmediate(a.gameObject);
            if(b!=null)UnityEngine.Object.DestroyImmediate(b.gameObject);
            if(caster!=null)UnityEngine.Object.DestroyImmediate(caster.gameObject);
            if(sun!=null)UnityEngine.Object.DestroyImmediate(sun.gameObject);
            foreach(var l in points)if(l!=null)UnityEngine.Object.DestroyImmediate(l.gameObject);
            if(mat!=null)UnityEngine.Object.DestroyImmediate(mat);
            if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);
            if(cpu!=null)UnityEngine.Object.DestroyImmediate(cpu);
            if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
            // Restore and read back after teardown, not while a temporary light or RT exists.
            RenderTexture.active=oldRt;QualitySettings.shadows=oldShadows;QualitySettings.shadowDistance=oldDist;QualitySettings.pixelLightCount=oldPixels;RenderSettings.sun=oldSun;
            r.activeRtRestored=RenderTexture.active==oldRt;
            r.shadowQualityRestored=QualitySettings.shadows==oldShadows;
            r.shadowDistanceRestored=QualitySettings.shadowDistance==oldDist;
            r.pixelLightCountRestored=QualitySettings.pixelLightCount==oldPixels;
            r.sunRestored=RenderSettings.sun==oldSun;
            r.settingsRestored=r.activeRtRestored&&r.shadowQualityRestored&&r.shadowDistanceRestored&&r.pixelLightCountRestored&&r.sunRestored;
            r.publicKeywordStateUnchanged=Public.Select(k=>Shader.IsKeywordEnabled(k)).SequenceEqual(oldKeywords);
        }
    }
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;r.linear=(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1;Need(r.vulkan&&r.linear);
            r.instancingSupported=SystemInfo.supportsInstancing;
            var s=AssetDatabase.LoadAssetAtPath<Shader>("Assets/ForwardBaseCameraKeywordCanary.shader");r.shaderImported=s!=null;Need(r.shaderImported);
            r.phase="camera_draws";Save(r);RunCases(s,r);r.shaderImportHasError=ShaderUtil.ShaderHasError(s);
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
