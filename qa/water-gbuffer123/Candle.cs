using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"mrt.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D2435");
        if(!shader || !shader.isSupported || SystemInfo.supportedRenderTargetCount<3)return false;
        var m=new Material(shader);
        var cam=new GameObject("DeferredProbe").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.nearClipPlane=.25f;cam.farClipPlane=64;
        cam.targetTexture=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,1,.5f),new Vector3(1,1,.5f),new Vector3(1,-1,.5f)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        var targets=new RenderTexture[3];
        var ids=new RenderTargetIdentifier[3];
        Color[] src={new Color(.125f,.25f,.5f,1),new Color(.75f,.125f,.375f,1),new Color(.5f,.875f,.25f,1)};
        Color[] dst={new Color(.75f,.625f,.25f,.5f),new Color(.25f,.5f,.875f,.75f),new Color(.875f,.375f,.125f,.25f)};
        for(int i=0;i<3;i++){
            targets[i]=new RenderTexture(N,N,i==0?24:0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            if(!targets[i].Create())return false;
            ids[i]=new RenderTargetIdentifier(targets[i]);
            var color=src[i];
            m.SetTexture("_CameraGBufferTextureOriginal"+(i+1),Image(2,2,(x,y)=>color));
        }
        // Reversed-Z perspective depth. Original shader saturates five times
        // the difference in linear eye depths, then uses OneMinusSrcAlpha/SrcAlpha.
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        float[] gap={-.25f,0,.05f,.1f,.15f,.2f,.25f,1};
        m.SetTexture("_CameraDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2)));
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        for(int phase=0;phase<2;phase++){
            m.SetTexture("_WaterlessDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2+gap[(x+phase)%8])));
            using(var cmd=new CommandBuffer()){
                for(int i=0;i<3;i++){
                    cmd.SetRenderTarget(ids[i]);
                    cmd.ClearRenderTarget(i==0,true,dst[i]);
                }
                cmd.SetRenderTarget(ids,ids[0]);
                cmd.DrawMesh(quad,Matrix4x4.identity,m,0,0);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            for(int i=0;i<3;i++){
                RenderTexture.active=targets[i];
                reader.ReadPixels(new Rect(0,0,N,N),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                int bad=0;
                for(int j=0;j<pixels.Length;j++){
                    float a=Mathf.Clamp01(5*gap[(j%N+phase)%8]);
                    Color source=src[i];source.a=a;
                    Vector4 delta=pixels[j]-Color.Lerp(source,dst[i],a);
                    if(!(delta.sqrMagnitude<.000004f))bad++;
                }
                Report("RAFT_MRT_RGB "+phase+" "+i+" "+pixels.Length+" "+bad);
                errors+=bad;
            }
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_MRT_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_MRT_PASS vulkan linear":"RAFT_MRT_FAIL response"); }
        catch(System.Exception e){Report("RAFT_MRT_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
