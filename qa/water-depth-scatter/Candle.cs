using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"depthscatter.txt"),msg+"\n"); }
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
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var scene=new Color(.75f,.375f,.125f,1);
        var image=Image(N,N,(x,y)=>scene);
        var split=Image(N,N,(x,y)=>x<N/2?Color.black:Color.white);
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
        var triangle=new Mesh();
        triangle.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,3,.5f),new Vector3(3,-1,.5f)};
        triangle.uv=new[]{new Vector2(0,1),new Vector2(0,-1),new Vector2(2,1)};
        triangle.triangles=new[]{0,1,2};
        var source=Resources.Load<Shader>("D2407");
        if(!source||!source.isSupported)return false;
        var merge=new Material(source);
        if(merge.passCount!=6)return false;
        var original=Image(N,N,(x,y)=>Color.white*raw(8));
        merge.SetTexture("_CameraDepthTexture",original);
        m.SetTexture("_UnderwaterMask",split);
        int errors=0;
        for(int route=0;route<2;route++){
            var format=route==0?RenderTextureFormat.RFloat:RenderTextureFormat.Depth;
            var target=new RenderTexture(N,N,route==0?0:32,format,RenderTextureReadWrite.Linear);
            target.filterMode=FilterMode.Point;
            if(!target.Create()||target.format!=format)return false;
            Color[] first=null;
            for(int phase=0;phase<3;phase++){
                int offset=phase==1?1:0;
                System.Func<int,int> zone=x=>(x/4+offset)%4;
                float[] waves={1,4,8,16};
                merge.SetTexture("_WaterDepthTexture",Image(N,N,(x,y)=>Color.white*raw(waves[zone(x)])));
                var expected=Image(N,N,(x,y)=>Color.white*raw(Mathf.Min(8f,waves[zone(x)])));
                Color[][] frames=new Color[3][];
                for(int mode=0;mode<3;mode++){
                    Texture input=target;
                    if(mode==1)input=expected;
                    if(mode==2)input=original;
                    m.SetTexture("_CameraDepthTexture",input);
                    using(var cmd=new CommandBuffer()){
                        if(mode==0){
                            cmd.SetRenderTarget(target);
                            cmd.ClearRenderTarget(route==1,route==0,Color.clear);
                            cmd.DrawMesh(triangle,Matrix4x4.identity,merge,0,route==0?1:4);
                        }
                        cmd.Blit(image,output,m,1);
                        cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                        try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
                    }
                    RenderTexture.active=output;
                    reader.ReadPixels(new Rect(0,0,N,N),0,0);
                    RenderTexture.active=null;
                    frames[mode]=reader.GetPixels();
                }
                if(phase==0)first=frames[0];
                int leaks=0,bad=0,changed=0,drift=0;
                for(int i=0;i<N*N;i++){
                    int x=i%N;
                    Color a=frames[0][i];
                    Vector4 delta=a-frames[1][i],response=a-frames[2][i];
                    if(!(delta.sqrMagnitude<.000004f&&response.sqrMagnitude<1e6f))bad++;
                    if(x<N/2&&!a.Equals(scene))leaks++;
                    if(response.sqrMagnitude>1e-6f){
                        if(x>=N/2&&zone(x)<2)changed++;
                        else leaks++;
                    }
                    if(phase==2&&!a.Equals(first[i]))drift++;
                }
                Report("RAFT_DEPTHSCATTER_RGB "+route+" "+phase+" "+changed+" "+leaks+" "+bad+" "+drift);
                if(changed!=1024||leaks!=0||bad!=0||drift!=0)errors++;
            }
            target.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DEPTHSCATTER_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DEPTHSCATTER_PASS vulkan linear":"RAFT_DEPTHSCATTER_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DEPTHSCATTER_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
