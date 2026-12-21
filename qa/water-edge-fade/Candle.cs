using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"edgefade.txt"),msg+"\n"); }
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
        m.SetTexture("_RefractionTex",Image(2,2,(x,y)=>scene));
        m.SetTexture("_CameraGBufferTexture0",Image(2,2,(x,y)=>new Color(.5f,.375f,.25f,1.5f/256)));
        m.SetTexture("_CameraGBufferTexture1",Image(2,2,(x,y)=>new Color(.125f,.125f,.125f,.5f)));
        m.SetTexture("_CameraGBufferTexture2",Image(2,2,(x,y)=>new Color(.5f,.5f,0,1)));
        m.SetTexture("_GlobalWaterLookupTex",Image(256,4,(x,y)=>new Color(.25f,.375f,.5f,.125f)));

        m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(GL.GetGPUProjectionMatrix(cam.projectionMatrix,true)*cam.worldToCameraMatrix).inverse);
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        m.SetTexture("_CameraDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2)));
        float[] gaps={-1,0,.25f,.5f,1,1.5f,2,4};
        m.SetTexture("_WaterlessDepthTexture",Image(N,N,(x,y)=>Color.white*raw(2+gaps[x%8])));
        m.SetTexture("_WaterColorTex",Image(2,2,(x,y)=>new Color(.75f,.25f,.5f,1)));
        float[] factors={0,16,1,1};
        Color[][] frames=new Color[factors.Length][];
        var props=new MaterialPropertyBlock();
        for(int phase=0;phase<factors.Length;phase++){
            props.SetFloat("_EdgeBlendFactorInv",factors[phase]);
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
        int errors=0;
        for(int band=0;band<8;band++){
            int bad=0,drift=0,contrast=0;
            float weight=Mathf.Clamp01(.6f*gaps[band]);
            for(int i=band;i<N*N;i+=8){
                Color a=frames[0][i],b=frames[1][i],actual=frames[2][i];
                if(!actual.Equals(frames[3][i]))drift++;
                if(gaps[band]<=0){
                    if(!a.Equals(scene)||!b.Equals(scene)||!actual.Equals(scene))bad++;
                    continue;
                }
                Vector4 delta=b-a;
                if(delta.sqrMagnitude>1e-5f)contrast++;
                var expected=Color.Lerp(scene,b,weight);
                expected.a=1;
                Vector4 diff=actual-expected;
                if(!(diff.sqrMagnitude<.000009f)||a.r!=scene.r||a.g!=scene.g||a.b!=scene.b||
                    a.a!=1||b.a!=1||actual.a!=1)bad++;
            }
            Report("RAFT_EDGEFADE_RGB "+band+" "+contrast+" "+bad+" "+drift);
            if(bad!=0||drift!=0||(gaps[band]>0 && contrast!=N*N/8))errors++;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_EDGEFADE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_EDGEFADE_PASS vulkan linear":"RAFT_EDGEFADE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_EDGEFADE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
