using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=96;
    string stage="init";
    Camera cam;
    Mesh mesh;
    RenderTexture rt;
    Texture2D reader;
    Texture2D Solid(Color v) {
        var t=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        t.SetPixels(new[]{v,v,v,v}); t.Apply(false,true);
        return t;
    }
    Color[] Draw(Material mat,int pass,float uniformWaterScale=1f) {
        // WaterMaterials.OnWaterRender: (offset.x, water.y, offset.y, UniformWaterScale).
        var properties=new MaterialPropertyBlock();
        properties.SetVector("_SurfaceOffset",new Vector4(0,0,0,uniformWaterScale));
        // WaterMaterials.CreateMaterials / OnWaterIdChanged, water index 1.
        properties.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
        using(var commands=new CommandBuffer()) {
            Matrix4x4 vp=cam.projectionMatrix*cam.worldToCameraMatrix;
            properties.SetMatrix("_WaterProjectorVP",vp);
            properties.SetMatrix("_PlanarReflectionProj",Matrix4x4.TRS(new Vector3(.5f,.5f,0),Quaternion.identity,new Vector3(.5f,.5f,1))*vp);
            properties.SetFloat("_PlanarReflectionMipBias",0);
            commands.SetGlobalVector("_WorldSpaceLightPos0",new Vector4(0,1,0,0));
            commands.SetGlobalColor("_LightColor0",Color.white);
            commands.DrawMesh(mesh,Matrix4x4.identity,mat,0,pass,properties);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,commands);
            try { cam.Render(); }
            finally { cam.RemoveCommandBuffer(CameraEvent.AfterEverything,commands); }
        }
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Changes(Color[] a,Color[] b) {
        int count=0;
        for(int i=0;i<a.Length;i++) {
            Vector3 d=new Vector3(a[i].r-b[i].r,a[i].g-b[i].g,a[i].b-b[i].b);
            if(float.IsNaN(d.sqrMagnitude)||float.IsInfinity(d.sqrMagnitude))throw new System.ArithmeticException();
            if(d.sqrMagnitude>1e-8f) count++;
        }
        return count;
    }
    bool Test(int id) {
        stage="load";
        var shader=Resources.Load<Shader>("D"+id);
        if(!shader || !shader.isSupported) {Debug.Log("RAFT_VOLCOLOR_FAIL shader "+id);return false;}
        var m=new Material(shader);
        int pass=m.FindPass("FORWARD");
        if(pass<0)return false;
        m.EnableKeyword("DIRECTIONAL");
        m.EnableKeyword("_WATER_OVERLAYS");
        m.EnableKeyword("_WAVES_FFT");
        m.SetFloat("_Cull",2);
        // Keep the serialized tile inverses and detail fade. At this distance
        // none of the four displacement bands should be faded out.
        stage="bindings";
        var zero=Solid(Color.clear);
        var normal=Solid(new Color(.5f,.5f,1,1));
        foreach(string suffix in new[]{"","1","2","3"}){
            m.SetTexture("_GlobalDisplacementMap"+suffix,zero);
            m.SetTexture("_GlobalNormalMap"+suffix,normal);
        }
        m.SetTexture("_LocalDiffuseMap",zero);
        m.SetTexture("_FoamMap",zero);
        m.SetTexture("_FoamNormalMap",normal);
        m.SetTexture("_FoamTex",zero);
        // Supply valid finite background depth at ten world units.
        float near=cam.nearClipPlane,far=cam.farClipPlane;
        float depth=(1f-near/10f)/(1f-near/far);
        if(SystemInfo.usesReversedZBuffer)depth=1f-depth;
        m.SetTexture("_WaterlessDepthTexture",Solid(new Color(depth,depth,depth,1)));
        m.SetVector("_LocalMapsCoords",new Vector4(.5f,.5f,.1f,.1f));
        var absorption=m.GetColor("_AbsorptionColor");
        var refracted=Solid(new Color(.8f,.6f,.4f,1));
        m.SetTexture("_RefractionTex2",refracted);
        var farDepth=m.GetTexture("_WaterlessDepthTexture");
        float shallow=(1f-near/4f)/(1f-near/far);
        if(SystemInfo.usesReversedZBuffer)shallow=1f-shallow;
        var nearDepth=Solid(new Color(shallow,shallow,shallow,1));
        stage="clear";
        cam.Render();
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var clear=reader.GetPixels();
        stage="baseline";
        var baseline=Draw(m,pass);
        int invalid=0;
        foreach(Color pixel in baseline){
            float total=pixel.r+pixel.g+pixel.b+pixel.a;
            if(float.IsInfinity(total)||float.IsNaN(total))invalid++;
        }
        Debug.Log("RAFT_VOLCOLOR_RGB 2428 5 "+invalid);
        if(invalid!=0)return false;
        int coverage=Changes(clear,baseline);
        Debug.Log("RAFT_VOLCOLOR_RGB "+id+" 4 "+coverage);
        bool ok=coverage>0 && coverage<N*N;
        // Keep the camera clear fixed across all draws. This excludes the
        // destination contribution of SrcAlpha/OneMinusSrcAlpha blending.
        for(int index=0;index<3;index++){
            stage="input"+index;
            if(index==0)m.SetTexture("_RefractionTex2",Texture2D.blackTexture);
            if(index==1)m.SetColor("_AbsorptionColor",new Color(.02f,.3f,.5f,1));
            if(index==2)m.SetTexture("_WaterlessDepthTexture",nearDepth);
            var active=Draw(m,pass);
            int response=Changes(baseline,active);
            int repeat=Changes(active,Draw(m,pass));
            m.SetTexture("_RefractionTex2",refracted);
            m.SetColor("_AbsorptionColor",absorption);
            m.SetTexture("_WaterlessDepthTexture",farDepth);
            int drift=Changes(baseline,Draw(m,pass));
            int outside=0;
            for(int i=0;i<baseline.Length;i++)
                if(clear[i].Equals(baseline[i])&&!active[i].Equals(baseline[i]))outside++;
            Debug.Log("RAFT_VOLCOLOR_RGB "+index+" "+response+" "+repeat+" "+drift+" "+outside);
            ok &= response>0 && response<=coverage && repeat==0 && drift==0 && outside==0;
        }
        return ok;
    }
    void Start() {
        try {
            if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
                throw new System.Exception();
            rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
            cam=new GameObject("Offscreen").AddComponent<Camera>();
            cam.enabled=false;cam.cullingMask=0;cam.targetTexture=rt;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.25f,.5f,.75f,1);
            cam.orthographic=false;cam.fieldOfView=60;cam.aspect=1;
            cam.nearClipPlane=.1f;cam.farClipPlane=100f;
            cam.transform.position=new Vector3(0,2,-2);cam.transform.LookAt(Vector3.zero);
            mesh=new Mesh();
            mesh.vertices=new[]{new Vector3(-.8f,0,-.8f),new Vector3(-.8f,0,.8f),new Vector3(.8f,0,.8f),new Vector3(.8f,0,-.8f)};
            mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
            bool both=Test(2428);
            Debug.Log(both?"RAFT_VOLCOLOR_PASS vulkan linear":"RAFT_VOLCOLOR_FAIL response");
        } catch(System.Exception e){
            Debug.Log("RAFT_VOLCOLOR_FAIL "+stage+" "+e.GetType().Name.ToLowerInvariant());
        }
    }
}
