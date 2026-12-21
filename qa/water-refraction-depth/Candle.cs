using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"bend.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D2446");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        var cam=new GameObject("DeferredProbe").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.nearClipPlane=.25f;cam.farClipPlane=64;
        cam.targetTexture=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,1,.5f),new Vector3(1,1,.5f),new Vector3(1,-1,.5f)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var scene=new Color(.25f,.375f,.625f,.5f);
        var mark=new Color(.875f,.875f,.875f,.5f);
        var flat=Image(N,N,(x,y)=>scene);
        var stripe=Image(N,N,(x,y)=>x>=30 && x<34?mark:scene);
        m.SetTexture("_CameraGBufferTexture0",Image(2,2,(x,y)=>new Color(.5f,.375f,.25f,1.5f/256)));
        m.SetTexture("_CameraGBufferTexture1",Image(2,2,(x,y)=>new Color(.125f,.125f,.125f,.5f)));
        m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(GL.GetGPUProjectionMatrix(cam.projectionMatrix,true)*cam.worldToCameraMatrix).inverse);
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        m.SetTexture("_CameraDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2)));
        var behind=Image(N,N,(x,y)=>Color.white*raw(5));
        var foreground=Image(N,N,(x,y)=>Color.white*raw(x>=30 && x<34?1:5));
        m.SetTexture("_WaterColorTex",Image(2,2,(x,y)=>new Color(.125f,.25f,.375f,1)));
        var props=new MaterialPropertyBlock();
        props.SetFloat("_EdgeBlendFactorInv",1);
        var lookup=Image(256,4,(x,y)=>new Color(.125f,.25f,.375f,1));
        var still=Image(256,4,(x,y)=>new Color(.125f,.25f,.375f,0));
        int errors=0;
        for(int sign=-1;sign<=1;sign+=2){
            // Encoded normal x = +/-0.8, z = -0.6. The original offset
            // is 0.04 * normal.x * lookup.a, or 2.048 pixels at this size.
            m.SetTexture("_CameraGBufferTexture2",Image(2,2,(x,y)=>new Color(.5f+.4f*sign,.5f,.2f,1)));
            Color[][] frames=new Color[7][];
            for(int phase=0;phase<frames.Length;phase++){
                m.SetTexture("_GlobalWaterLookupTex",phase<2?still:lookup);
                m.SetTexture("_WaterlessDepthTexture",phase==4||phase==5?foreground:behind);
                m.SetTexture("_RefractionTex",phase==6||phase%2==1?stripe:flat);
                using(var cmd=new CommandBuffer()){
                    cmd.SetRenderTarget(output);
                    cmd.ClearRenderTarget(false,true,Color.clear);
                    cmd.DrawMesh(quad,Matrix4x4.identity,m,0,0,props);
                    cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                    try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
                }
                RenderTexture.active=output;
                reader.ReadPixels(new Rect(0,0,N,N),0,0);
                RenderTexture.active=null;
                frames[phase]=reader.GetPixels();
            }
    
            int bad=0,drift=0,shifted=0,protectedPixels=0;
            for(int i=0;i<N*N;i++){
                int x=i%N;
                bool center=x>=30 && x<34;
                bool bent=x+2*sign>=30 && x+2*sign<34;
                for(int k=0;k<3;k++){
                    Color a=frames[2*k][i],b=frames[2*k+1][i];
                    Vector4 delta=b-a;
                    bool expected=k==1?bent:center;
                    if(!(delta.sqrMagnitude<1e6f)||((delta.sqrMagnitude>1e-6f)!=expected))bad++;
                    if(k==2 && center && (!a.Equals(scene)||!b.Equals(mark)))bad++;
                    if(k==1 && bent && !center && !a.Equals(b))shifted++;
                    if(k==2 && bent && !center && a.Equals(b))protectedPixels++;
                }
                if(!frames[3][i].Equals(frames[6][i]))drift++;
            }
            Report("RAFT_BEND_RGB "+(sign+1)+" "+shifted+" "+protectedPixels+" "+bad+" "+drift);
            if(bad!=0||drift!=0||shifted!=128||protectedPixels!=128)errors++;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_BEND_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_BEND_PASS vulkan linear":"RAFT_BEND_FAIL response"); }
        catch(System.Exception e){Report("RAFT_BEND_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
