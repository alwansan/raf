using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_OVERRIDE_STAGE engine");}
    void Awake(){Report("RAFT_OVERRIDE_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"override.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Texture2D Image(int width,int height,System.Func<int,int,Color> sample){
        var tex=new Texture2D(width,height,TextureFormat.RGBAFloat,false,true);
        tex.filterMode=FilterMode.Point;
        tex.wrapMode=TextureWrapMode.Clamp;
        for(int y=0;y<height;y++)for(int x=0;x<width;x++)tex.SetPixel(x,y,sample(x,y));
        tex.Apply(false,true);
        return tex;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear || !SystemInfo.usesReversedZBuffer)return false;
        Shader shader=Resources.Load<Shader>("D869");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        var cam=new GameObject("ScatterProbe").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.nearClipPlane=.25f;cam.farClipPlane=64;
        cam.targetTexture=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        cam.transform.position=new Vector3(0,-2,0);
        cam.aspect=1;
        cam.orthographic=true;cam.orthographicSize=4;
        cam.transform.rotation=Quaternion.Euler(-90,0,0);
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var scene=new Color(.75f,.375f,.125f,1);
        var image=Image(N,N,(x,y)=>scene);

        m.EnableKeyword("_WAVES_FFT");
        m.SetColor("_Color",new Color(.125f,.375f,.625f,1));
        m.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        m.SetVector("_LocalMapsCoords",new Vector4(.5f,.5f,.01f,.01f));
        m.SetTexture("_TotalDisplacementMap",Image(2,2,(x,y)=>Color.clear));
        m.SetTexture("_SubsurfaceScattering",Texture2D.whiteTexture);
        m.SetTexture("_UnderwaterAbsorptionGradient",Image(256,1,(x,y)=>new Color(.25f,.5f,.75f,1)));
        m.SetFloat("_UnderwaterLightFadeScale",.25f);
        m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(cam.projectionMatrix*cam.worldToCameraMatrix).inverse);
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        var near=Image(N,N,(x,y)=>Color.white*raw(1));
        var mesh=new Mesh();
        mesh.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,3,.5f),new Vector3(3,-1,.5f)};
        mesh.uv=new[]{new Vector2(0,1),new Vector2(0,-1),new Vector2(2,1)};
        mesh.triangles=new[]{0,1,2};
        var maskShader=Resources.Load<Shader>("D893");
        if(!maskShader || !maskShader.isSupported)return false;
        var mask=new Material(maskShader);
        mask.EnableKeyword("_WAVES_FFT");
        mask.SetVector("_WaterTileSizeInv",Vector4.one*.01f);
        mask.SetFloat("_DetailFadeFactor",2);
        mask.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        var zero=Image(2,2,(x,y)=>Color.clear);
        foreach(var suffix in new[]{"","1","2","3"})mask.SetTexture("_GlobalDisplacementMap"+suffix,zero);
        var plane=new Mesh();
        plane.vertices=new[]{new Vector3(-2,0,-5),new Vector3(-2,0,5),new Vector3(2,0,5),new Vector3(2,0,-5)};
        plane.triangles=new[]{0,1,2,0,2,3};
        var counts=new RenderTexture(N,N,0,RenderTextureFormat.R8,RenderTextureReadWrite.Linear);
        var resolved=new RenderTexture(N,N,0,RenderTextureFormat.R8,RenderTextureReadWrite.Linear);
        counts.filterMode=FilterMode.Point;resolved.filterMode=FilterMode.Bilinear;
        counts.wrapMode=resolved.wrapMode=TextureWrapMode.Clamp;
        if(!counts.Create()||!resolved.Create()||counts.format!=RenderTextureFormat.R8||resolved.format!=RenderTextureFormat.R8)return false;
        var resolver=new Material(shader);
        resolver.SetTexture("_UnderwaterMask2",counts);
        resolver.SetVector("_MainTex_TexelSize",new Vector4(1f/N,1f/N,0,0));
        m.SetTexture("_CameraDepthTexture",near);
        var composeShader=Resources.Load<Shader>("D892");
        if(!composeShader || !composeShader.isSupported)return false;
        var compose=new Material(composeShader);
        int sub=Shader.PropertyToID("_SubtractiveMask");
        // Use full float for the encoded volume flags. Resolve into the real
        // R8 target, where additive writes saturate and zero alpha clears.
        var overrides=Image(N,N,(x,y)=>new Color(2,.3f,x<16?950000f:x>=32 && x<48?800000f:0f,0));
        Color[][] frames=new Color[4][];
        int errors=0;
        for(int phase=0;phase<4;phase++){
            int shift=phase==2?4:0;
            if(phase==0)m.SetTexture("_UnderwaterMask",Texture2D.whiteTexture);
            else m.SetTexture("_UnderwaterMask",resolved);
            using(var cmd=new CommandBuffer()){
                if(phase!=0){
                    cmd.SetRenderTarget(counts);
                    cmd.ClearRenderTarget(false,true,Color.black);
                    foreach(int center in new[]{-1,1})
                        cmd.DrawMesh(plane,Matrix4x4.Translate(new Vector3(center+shift/8f,0,0)),mask,0,0);
                    cmd.SetRenderTarget(resolved);
                    cmd.DrawMesh(mesh,Matrix4x4.identity,resolver,0,3);
                    cmd.SetGlobalTexture(sub,new RenderTargetIdentifier(overrides));
                    cmd.Blit(new RenderTargetIdentifier(sub),new RenderTargetIdentifier(resolved),compose,0);
                }
                cmd.Blit(image,output,m,1);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                Report("RAFT_OVERRIDE_STAGE draw "+phase);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            frames[phase]=reader.GetPixels();
            Report("RAFT_OVERRIDE_STAGE read "+phase);
            if(phase==0)continue;
            int bad=0,wet=0,removed=0,added=0,expectedWet=0;
            for(int i=0;i<N*N;i++){
                int x=i%N-shift;
                bool left=x>=8 && x<40,right=x>=24 && x<56;
                bool before=left^right;
                int screenX=i%N;
                bool submerged=screenX>=16 && (before || (screenX>=32 && screenX<48));
                if(submerged)expectedWet++;
                if(before && !submerged)removed++;
                if(!before && submerged)added++;
                var pixel=frames[phase][i];
                Vector4 diff=pixel-scene;
                if(!pixel.Equals(submerged?frames[0][i]:scene) || !(diff.sqrMagnitude<1e8f))bad++;
                if(submerged && diff.sqrMagnitude>1e-6f)wet++;

                if(phase==3 && !pixel.Equals(frames[1][i]))bad++;
            }
            Report("RAFT_OVERRIDE_RGB "+phase+" "+wet+" "+removed+" "+added+" "+bad);
            if(wet!=expectedWet||removed==0||added==0||bad!=0)errors++;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_OVERRIDE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_OVERRIDE_PASS vulkan linear":"RAFT_OVERRIDE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_OVERRIDE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
