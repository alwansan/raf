using UltimateWater.Internal;
using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_DPI_STAGE engine");}
    void Awake(){Report("RAFT_DPI_STAGE awake");}
    static void Report(string message){
        Debug.Log(message);
        try{
            System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"dpi.txt"),message+"\n");
        }catch(System.IO.IOException){}catch(System.UnauthorizedAccessException){}
    }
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
    MaterialPropertyBlock bound;
    Color[] Draw(Material mat,int pass,float uniformWaterScale=1f) {
        // WaterMaterials.OnWaterRender: (offset.x, water.y, offset.y, UniformWaterScale).
        var properties=bound??new MaterialPropertyBlock();
        properties.SetVector("_SurfaceOffset",new Vector4(0,0,0,uniformWaterScale));
        // WaterMaterials.CreateMaterials / OnWaterIdChanged, water index 1.
        properties.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
        using(var commands=new CommandBuffer()) {
            Matrix4x4 vp=cam.projectionMatrix*cam.worldToCameraMatrix;
            properties.SetMatrix("_WaterProjectorVP",vp);
            if(bound==null)properties.SetMatrix("_PlanarReflectionProj",Matrix4x4.TRS(new Vector3(.5f,.5f,0),Quaternion.identity,new Vector3(.5f,.5f,1))*vp);
            if(bound==null)properties.SetFloat("_PlanarReflectionMipBias",0);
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
    GameObject Marker(Shader s,float x,float y,Color tint){
        var go=GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.layer=8;
        go.transform.position=new Vector3(x,y,0);
        go.transform.localScale=new Vector3(1,.25f,1);
        var mat=new Material(s);
        mat.SetVector("_Tint",tint);
        go.GetComponent<Renderer>().sharedMaterial=mat;
        return go;
    }
    bool Test(int id) {
        stage="load";
        var shader=Resources.Load<Shader>("D"+id);
        if(!shader || !shader.isSupported) {Report("RAFT_DPI_FAIL shader "+id);return false;}
        var m=new Material(shader);
        int pass=m.FindPass("FORWARD");
        if(pass<0)return false;
        m.EnableKeyword("DIRECTIONAL");
        m.EnableKeyword("_PROJECTION_GRID_OFF");
        m.EnableKeyword("_WATER_FRONT");
        m.EnableKeyword("_WATER_OVERLAYS");
        m.EnableKeyword("_WAVES_FFT");
        m.SetFloat("_Cull",0);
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
        m.SetColor("_ReflectionColor",Color.white);
        // RaftWaterProfile 24255: intensity, flatten, vertical offset at 584.
        var pack=new Vector4(.353f,6.24f,.0015f,0);
        m.SetVector("_PlanarReflectionPack",pack);
        m.SetFloat("_SrcBlend",1);
        m.SetFloat("_DstBlend",0);
        m.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
        m.SetTexture("_RefractionTex",Texture2D.blackTexture);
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
        Report("RAFT_DPI_RGB 2408 5 "+invalid);
        if(invalid!=0)return false;
        int coverage=Changes(clear,baseline);
        Report("RAFT_DPI_RGB "+id+" 4 "+coverage);
        bool ok=coverage>0 && coverage<N*N;
        stage="linked";
        var utility=Resources.Load<Shader>("D2450");
        if(!utility||!utility.isSupported)return false;
        var blit=new Material(utility);
        var binder=new Binding();
        var reflection=new GameObject("Mirror").AddComponent<Camera>();
        reflection.enabled=false;
        reflection.projectionMatrix=cam.projectionMatrix;
        var mirror=Matrix4x4.identity;
        mirror.m11=-1;mirror.m13=.14f;
        reflection.worldToCameraMatrix=cam.worldToCameraMatrix*mirror;
        var view=reflection.worldToCameraMatrix;
        var point=view.MultiplyPoint(Vector3.up*.07f);
        var normalView=view.MultiplyVector(Vector3.up).normalized;
        reflection.projectionMatrix=reflection.CalculateObliqueMatrix(new Vector4(normalView.x,normalView.y,normalView.z,-Vector3.Dot(point,normalView)));
        reflection.allowHDR=true;reflection.allowMSAA=false;reflection.useOcclusionCulling=false;
        reflection.clearFlags=CameraClearFlags.SolidColor;reflection.backgroundColor=Color.black;
        reflection.cullingMask=1<<8;
        var marker=Resources.Load<Shader>("Marker");
        if(!marker||!marker.isSupported)return false;
        var front=Marker(marker,0,.45f,Color.red);
        front.transform.position+=Vector3.forward*.4f;
        var back=Marker(marker,0,1,Color.green);
        var eye=mirror.MultiplyPoint(cam.transform.position);
        back.transform.position=eye+1.5f*(front.transform.position-eye);
        back.transform.position+=Vector3.right*.72f;
        back.transform.localScale=front.transform.localScale*1.5f;
        var output=RenderTexturesCache.GetTemporary(64,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
        output.Texture.filterMode=FilterMode.Trilinear;
        output.Texture.wrapMode=TextureWrapMode.Clamp;
        if(!output.Texture.Create())return false;
        var allocator=new Allocator(output.Texture);
        var other=new GameObject("OtherCamera").AddComponent<Camera>();
        other.enabled=false;other.clearFlags=CameraClearFlags.SolidColor;
        other.cullingMask=0;other.allowHDR=true;other.allowMSAA=false;
        var otherBinder=new Binding();
        var firstBinder=binder;
        var callbackCamera=new GameObject("WaterCamera").AddComponent<Camera>();
        callbackCamera.enabled=true;
        callbackCamera.cullingMask=0;
        callbackCamera.projectionMatrix=cam.projectionMatrix;
        callbackCamera.worldToCameraMatrix=cam.worldToCameraMatrix;
        Color[] first=null;
        for(int cycle=0;cycle<2;cycle++){
            stage="mirror";
            var scratch=allocator.Allocate();
            reflection.targetTexture=scratch.Texture;
            bool saved=GL.invertCulling;
            try{GL.invertCulling=true;reflection.Render();}
            finally{GL.invertCulling=saved;reflection.targetTexture=null;}
            Graphics.Blit(scratch.Texture,output.Texture,blit,0);
            RenderTexture.active=null;
            scratch.Dispose();
            bound=firstBinder.Apply(reflection,output,1);
            bound.SetVector("_PlanarReflectionPack",pack);
            var active=Draw(m,pass);
            if(cycle==0)first=active;
            int drift=Changes(first,active);
            int response=Changes(baseline,active);
            var held=bound;
            var old=output.Texture;
            output.Dispose();
            var disabled=pack;disabled.x=0;
            held.SetVector("_PlanarReflectionPack",disabled);
            callbackCamera.enabled=false;
            if(!binder.Invoke(callbackCamera,reflection,output,false,true,0)||held.GetTexture("_PlanarReflectionTex")!=old)return false;
            callbackCamera.enabled=true;
            if(!binder.Invoke(callbackCamera,reflection,output,false,cycle==1,0))return false;
            if(held.GetTexture("_PlanarReflectionTex")!=(cycle==1?(Texture)Texture2D.blackTexture:old))return false;
            Report("RAFT_DPI_STAGE callback "+cycle+" 0");
            var before=Draw(m,pass);
            stage="reuse";
            var borrowed=RenderTexturesCache.GetTemporary(64,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
            if(borrowed.Texture!=old)return false;
            Color[] previous=null;
            for(int step=0;step<2;step++){
                var temp=allocator.Allocate();
                other.backgroundColor=step==0?Color.blue:Color.yellow;
                other.targetTexture=temp.Texture;
                other.Render();other.targetTexture=null;
                Graphics.Blit(temp.Texture,borrowed.Texture,blit,0);
                RenderTexture.active=null;
                temp.Dispose();
                bound=otherBinder.Apply(reflection,borrowed,1);
                bound.SetVector("_PlanarReflectionPack",pack);
                var live=Draw(m,pass);
                int visible=Changes(previous??baseline,live);
                previous=live;
                bound=held;
                var paused=Draw(m,pass);
                int residual=Changes(baseline,paused),cross=Changes(before,paused);
                int leaks=0;
                for(int i=0;i<paused.Length;i++)
                    if(clear[i].Equals(baseline[i])&&!paused[i].Equals(baseline[i]))leaks++;
                Report("RAFT_DPI_STAGE reuse "+cycle+" "+step+" "+visible+" "+residual+" "+cross+" "+leaks);
                ok &= visible>0&&visible<=coverage&&leaks==0;
                ok &= cycle==0?(residual>0&&cross>0):(residual==0&&cross==0);
            }
            borrowed.Dispose();
            output=RenderTexturesCache.GetTemporary(64,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
            if(output.Texture!=old)return false;
            Report("RAFT_DPI_STAGE recovery "+cycle+" "+response+" "+drift);
            ok &= response>0&&drift==0;
        }
        stage="restore";
        var restored=allocator.Allocate();
        reflection.targetTexture=restored.Texture;
        bool prior=GL.invertCulling;
        try{GL.invertCulling=true;reflection.Render();}
        finally{GL.invertCulling=prior;reflection.targetTexture=null;}
        Graphics.Blit(restored.Texture,output.Texture,blit,0);
        RenderTexture.active=null;
        restored.Dispose();
        if(!binder.Invoke(callbackCamera,reflection,output,true,true,1))return false;
        if(bound.GetTexture("_PlanarReflectionTex")!=output.Texture)return false;
        bound.SetVector("_PlanarReflectionPack",pack);

        int[] dots={219,220,221,440,220,221,220,219};
        int[] shifts={0,0,1,1,0,2,2,0};
        int last=0;
        Color[][] references=new Color[3][];
        references[0]=first;
        var initial=output.Texture;
        for(int phase=0;phase<dots.Length;phase++){
            Report("RAFT_DPI_STAGE begin "+phase);
            int shift=shifts[phase];
            bool changed=shift!=last;
            float low=phase==6?.25f:1;
            float high=phase>=5?.25f:.5f;
            if(!binder.Select(dots[phase],low,high,1f/(1<<shift),changed?0:1)){
                Report("RAFT_DPI_FAIL selection "+phase);return false;
            }
            if(changed){
                int size=64>>shift;
                output=RenderTexturesCache.GetTemporary(size,size,0,RenderTextureFormat.ARGBHalf,true,false,true);
                if(!output.Texture.IsCreated()&&!output.Texture.Create())return false;
                output.Texture.filterMode=FilterMode.Trilinear;
                output.Texture.wrapMode=TextureWrapMode.Clamp;
                if(shift==0&&output.Texture!=initial)return false;
                var scratch=new Allocator(output.Texture).Allocate();
                reflection.targetTexture=scratch.Texture;
                bool oldCull=GL.invertCulling;
                try{GL.invertCulling=true;reflection.Render();}
                finally{GL.invertCulling=oldCull;reflection.targetTexture=null;}
                Graphics.Blit(scratch.Texture,output.Texture,blit,0);
                RenderTexture.active=null;
                scratch.Dispose();
            }
            if(!binder.Invoke(callbackCamera,reflection,output,true,true,changed?1:0))return false;
            if(bound.GetTexture("_PlanarReflectionTex")!=output.Texture||bound.GetFloat("_PlanarReflectionMipBias")!=-shift)return false;
            var pixels=Draw(m,pass);
            int visible=Changes(baseline,pixels);
            if(references[shift]==null)references[shift]=pixels;
            int drift=Changes(references[shift],pixels);
            Report("RAFT_DPI_STAGE dpi "+phase+" "+dots[phase]+" "+output.Texture.width+" "+visible+" "+drift);
            ok &= visible>0&&visible<=coverage&&drift==0;
            last=shift;
        }
        callbackCamera.enabled=false;
        if(!binder.Finish(null,0))return false;
        bound=null;
        return ok&&Changes(baseline,Draw(m,pass))==0;
    }
    System.Collections.IEnumerator Start() {
        Application.runInBackground=true;
        Report("RAFT_DPI_STAGE start");
        yield return null;
        Run();
    }
    void Run() {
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
            bool both=Test(2408);
            Report(both?"RAFT_DPI_PASS vulkan linear":"RAFT_DPI_FAIL response "+stage);
        } catch(System.Exception e){
            Report("RAFT_DPI_FAIL "+stage+" "+e.GetType().Name.ToLowerInvariant());
        }
    }
}
