using UltimateWater.Internal;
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
        if(!shader || !shader.isSupported) {Debug.Log("RAFT_STATE_FAIL shader "+id);return false;}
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
        Debug.Log("RAFT_STATE_RGB 2408 5 "+invalid);
        if(invalid!=0)return false;
        int coverage=Changes(clear,baseline);
        Debug.Log("RAFT_STATE_RGB "+id+" 4 "+coverage);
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
            Debug.Log("RAFT_STATE_STAGE callback "+cycle+" 0");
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
                Debug.Log("RAFT_STATE_STAGE reuse "+cycle+" "+step+" "+visible+" "+residual+" "+cross+" "+leaks);
                ok &= visible>0&&visible<=coverage&&leaks==0;
                ok &= cycle==0?(residual>0&&cross>0):(residual==0&&cross==0);
            }
            borrowed.Dispose();
            output=RenderTexturesCache.GetTemporary(64,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
            if(output.Texture!=old)return false;
            Debug.Log("RAFT_STATE_STAGE recovery "+cycle+" "+response+" "+drift);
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

        var firstMatrix=bound.GetMatrix("_PlanarReflectionProj");
        var alt=new GameObject("Alternate").AddComponent<Camera>();
        alt.enabled=true;alt.cullingMask=0;
        var second=RenderTexturesCache.GetTemporary(32,32,0,RenderTextureFormat.ARGBHalf,true,false,true);
        if(!second.Texture.Create()||second.Texture==output.Texture)return false;
        second.Texture.filterMode=FilterMode.Trilinear;second.Texture.wrapMode=TextureWrapMode.Clamp;
        Graphics.Blit(Solid(new Color(.12f,.76f,.31f,1)),second.Texture,blit,0);
        RenderTexture.active=null;
        other.projectionMatrix=reflection.projectionMatrix;
        other.worldToCameraMatrix=reflection.worldToCameraMatrix*Matrix4x4.Translate(new Vector3(1.25f,0,0));
        binder.Scale(.5f);
        if(!binder.Invoke(alt,other,second,true,true,1))return false;
        var secondMatrix=bound.GetMatrix("_PlanarReflectionProj");
        var secondImage=Draw(m,pass);
        if(secondMatrix.Equals(firstMatrix)||Changes(first,secondImage)==0)return false;
        int frame=Time.frameCount;
        for(int test=0;test<5;test++){
            bool useFirst=test%2==0;

            Camera sourceCamera=useFirst?callbackCamera:alt;
            Camera mirrorCamera=useFirst?reflection:other;
            var cached=useFirst?output:second;
            if(test==0||test==2){
                if(!binder.Invoke(sourceCamera,mirrorCamera,cached,false,true,0))return false;
                if(Changes(baseline,Draw(m,pass))!=0)return false;
            }
            if(!binder.Invoke(sourceCamera,mirrorCamera,cached,true,true,0))return false;
            var result=Draw(m,pass);
            int residual=Changes(useFirst?first:secondImage,result);
            bool matrixOK=bound.GetMatrix("_PlanarReflectionProj").Equals(useFirst?firstMatrix:secondMatrix);
            bool biasOK=bound.GetFloat("_PlanarReflectionMipBias")== (useFirst?0:-1);
            Debug.Log("RAFT_STATE_STAGE switch "+test+" "+residual+" "+(matrixOK?1:0)+" "+(biasOK?1:0));
            if(Time.frameCount!=frame||bound.GetTexture("_PlanarReflectionTex")!=cached.Texture)return false;
            ok &= matrixOK&&biasOK&&residual==0;
        }
        if(!binder.Finish(alt,1)||!binder.Finish(alt,1))return false;
        if(!binder.Invoke(callbackCamera,reflection,output,true,true,0))return false;
        alt.enabled=false;
        callbackCamera.enabled=false;
        int resumed=Changes(first,Draw(m,pass));
        Debug.Log("RAFT_STATE_STAGE resumed "+resumed);
        ok &= resumed==0;
        bound=null;
        int reset=Changes(baseline,Draw(m,pass));
        Debug.Log("RAFT_STATE_STAGE reset "+reset);
        if(!binder.Finish(null,0)||!binder.Finish(null,0))return false;
        var one=RenderTexturesCache.GetTemporary(32,32,0,RenderTextureFormat.ARGBHalf,true,false,true);
        var two=RenderTexturesCache.GetTemporary(32,32,0,RenderTextureFormat.ARGBHalf,true,false,true);
        var three=RenderTexturesCache.GetTemporary(64,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
        var four=RenderTexturesCache.GetTemporary(64,64,0,RenderTextureFormat.ARGBHalf,true,false,true);
        bool unique=one.Texture==second.Texture&&three.Texture==output.Texture&&one.Texture!=two.Texture&&three.Texture!=four.Texture;
        one.Dispose();two.Dispose();three.Dispose();four.Dispose();
        return ok&&reset==0&&unique;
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
            bool both=Test(2408);
            Debug.Log(both?"RAFT_STATE_PASS vulkan linear":"RAFT_STATE_FAIL response");
        } catch(System.Exception e){
            Debug.Log("RAFT_STATE_FAIL "+stage+" "+e.GetType().Name.ToLowerInvariant());
        }
    }
}
