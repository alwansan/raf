using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"shallow.txt"),msg+"\n"); }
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
        var low=Image(N,N,(x,y)=>new Color(0,0,0,1));
        var high=Image(N,N,(x,y)=>Color.white);
        var ramp=Image(N,N,(x,y)=>Color.white*((x+.5f)/N));
        ramp.filterMode=FilterMode.Bilinear;
        m.SetTexture("_CameraGBufferTexture0",Image(2,2,(x,y)=>new Color(.5f,.375f,.25f,1.5f/256)));
        m.SetTexture("_CameraGBufferTexture1",Image(2,2,(x,y)=>new Color(.125f,.125f,.125f,.5f)));
        cam.aspect=1;
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        m.SetTexture("_CameraDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2)));
        // Independently map readback rows to UVs using the foreground bypass.
        float[] gap={.03125f,.0625f,.09375f,.125f,.15625f,.1875f,.25f,.5f};
        var depths=Image(N,N,(x,y)=>Color.white*raw(2+gap[Mathf.Min(y,N-1-y)/4]));
        var foreground=Image(N,N,(x,y)=>Color.white*raw(1));
        var rows=Image(N,N,(x,y)=>new Color((y+.5f)/N,0,0,1));
        m.SetTexture("_WaterColorTex",Image(2,2,(x,y)=>new Color(.125f,.25f,.375f,1)));
        var props=new MaterialPropertyBlock();
        props.SetFloat("_EdgeBlendFactorInv",64);
        var lookup=Image(256,4,(x,y)=>new Color(.125f,.25f,.375f,1));
        m.SetTexture("_GlobalWaterLookupTex",lookup);
        int errors=0;
        for(int view=0;view<2;view++)
        for(int sign=-1;sign<=1;sign+=2){
            // The previous diagonal pass already validated 8192 samples.
            // For horizontal-only normals the original camera is grazing.
            // Keep that view as a Fresnel control, then face the water from above.
            cam.transform.rotation=Quaternion.Euler(view==0?0f:90f,0,0);
            cam.fieldOfView=view==0?60f:40f;
            m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(GL.GetGPUProjectionMatrix(cam.projectionMatrix,true)*cam.worldToCameraMatrix).inverse);
            var normal=new Color(.5f+.4f*sign,.8f,.5f,1);
            m.SetTexture("_CameraGBufferTexture2",Image(2,2,(x,y)=>normal));
            Color[][] frames=new Color[5][];
            for(int phase=0;phase<frames.Length;phase++){
                m.SetTexture("_WaterlessDepthTexture",phase==4?foreground:depths);
                m.SetTexture("_RefractionTex",phase==4?rows:phase==0?low:phase==1?high:ramp);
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
    
            for(int band=0;band<8;band++){
                int bad=0,drift=0,reads=0;
                int dark=0,weak=0,visible=0;
                for(int i=0;i<N*N;i++){
                    int y=i/N,x=i%N;
                    if(Mathf.Min(y,N-1-y)/4!=band)continue;
                    int row=Mathf.FloorToInt(frames[4][i].r*N);
                    if(row!=y && row!=N-1-y)return false;
                    float shift=sign*.8f*.04f*N*Mathf.Clamp01(4*gap[band]);
                    float position=Mathf.Clamp(x+.5f+shift,.5f,N-.5f)/N;
                    Color a=frames[0][i],b=frames[1][i],actual=frames[2][i];
                    // Black and white references remove water color and absorption.
                    float span=b.r-a.r;
                    if(!(span>=0f && span<=1.01f) || actual.a!=1 || !(actual.r>=a.r-.001f && actual.r<=b.r+.001f))bad++;
                    if(span==0)dark++;
                    else if(span<=.05f)weak++;
                    else visible++;
                    // Only infer a coordinate in the overhead view. Require
                    // measurable transmission at every pixel in that view.
                    if(view==1){
                        float measured=N*(actual.r-a.r)/span;
                        if(!(span>.05f && Mathf.Abs(measured-position*N)<.125f))bad++;
                    }
                    if(!actual.Equals(frames[3][i]))drift++;
                    reads++;
                }
                Report("RAFT_SHALLOW_RGB "+view+" "+(sign+1)+" "+band+" "+reads+" "+dark+" "+weak+" "+visible+" "+bad+" "+drift);
                if(reads!=512||bad!=0||drift!=0)errors++;
                if(view==0 && (dark<256 || visible<200))errors++;
                if(view==1 && visible!=512)errors++;
            }
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_SHALLOW_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_SHALLOW_PASS vulkan linear":"RAFT_SHALLOW_FAIL response"); }
        catch(System.Exception e){Report("RAFT_SHALLOW_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
