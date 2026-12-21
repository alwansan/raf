using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"deferchain.txt"),msg+"\n"); }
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
        var blendShader=Resources.Load<Shader>("D2435");
        if(!blendShader||!blendShader.isSupported||SystemInfo.supportedRenderTargetCount<3)return false;
        var blend=new Material(blendShader);
        cam.transform.rotation=Quaternion.Euler(90,0,0);
        cam.aspect=1;cam.fieldOfView=40;
        m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(GL.GetGPUProjectionMatrix(cam.projectionMatrix,true)*cam.worldToCameraMatrix).inverse);
        m.SetTexture("_GlobalWaterLookupTex",Image(256,4,(x,y)=>new Color(.125f,.25f,.375f,1)));
        m.SetTexture("_WaterColorTex",Image(2,2,(x,y)=>new Color(.125f,.25f,.375f,1)));
        m.SetTexture("_CameraGBufferTexture0",Image(2,2,(x,y)=>new Color(.5f,.375f,.25f,1.5f/256)));
        var ramp=Image(N,N,(x,y)=>new Color((x+.5f)/N,.375f,.625f,.5f));
        ramp.filterMode=FilterMode.Bilinear;
        m.SetTexture("_RefractionTex",ramp);
        var props=new MaterialPropertyBlock();
        props.SetFloat("_EdgeBlendFactorInv",64);
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        float[] gaps={-.25f,0,.05f,.1f,.15f,.2f,.25f,1};
        var front=Image(N,N,(x,y)=>Color.white*raw(2));
        var back=Image(N,N,(x,y)=>Color.white*raw(2+gaps[(x/8)%8]));
        foreach(var mat in new[]{m,blend}){
            mat.SetTexture("_CameraDepthTexture",front);
            mat.SetTexture("_WaterlessDepthTexture",back);
        }
        var targets=new RenderTexture[3];
        var ids=new RenderTargetIdentifier[3];
        Color[] src={new Color(.125f,.25f,.5f,1),new Color(.125f,.875f,.5f,1),new Color(.5f,.875f,.25f,1)};
        Color[] dst={new Color(.75f,.625f,.25f,1),new Color(.875f,.875f,.5f,1),new Color(.875f,.375f,.125f,1)};
        var reference=new Texture2D[3];
        var replay=new Texture2D[2];
        var wide=new RenderTexture[3];
        var wideIds=new RenderTargetIdentifier[3];
        int errors=0;
        for(int i=0;i<3;i++){
            targets[i]=new RenderTexture(N,N,i==0?24:0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            targets[i].filterMode=FilterMode.Point;
            if(!targets[i].Create())return false;
            ids[i]=new RenderTargetIdentifier(targets[i]);
            int k=i;
            blend.SetTexture("_CameraGBufferTextureOriginal"+(k+1),Image(2,2,(x,y)=>src[k]));
            wide[k]=new RenderTexture(N,N,k==0?24:0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
            wide[k].filterMode=FilterMode.Point;
            if(!wide[k].Create()||wide[k].format!=RenderTextureFormat.ARGBFloat||targets[k].format!=RenderTextureFormat.ARGBHalf)return false;
            wideIds[k]=new RenderTargetIdentifier(wide[k]);
            reference[k]=Image(N,N,(x,y)=>{
                float a=Mathf.Clamp01(5*gaps[x/8]);
                Color original=src[k];original.a=a;
                return Color.Lerp(original,dst[k],a);
            });
        }
        // Compare GPU chain, analytical replacement, unblended control, repeat.
        Color[][] frames=new Color[6][];
        for(int phase=0;phase<frames.Length;phase++){
            for(int k=0;k<2;k++){
                Texture input=targets[k];
                if(phase==1)input=reference[k];
                if(phase==4)input=replay[k];
                if(phase==5)input=wide[k];
                if(phase==2)input=Image(2,2,(x,y)=>dst[k]);
                m.SetTexture("_CameraGBufferTexture"+(k+1),input);
            }
            using(var cmd=new CommandBuffer()){
                if(phase==0||phase==3||phase==5){
                    var active=phase==5?wideIds:ids;
                    for(int k=0;k<3;k++){
                        cmd.SetRenderTarget(active[k]);
                        cmd.ClearRenderTarget(k==0,true,dst[k]);
                    }
                    cmd.SetRenderTarget(active,active[0]);
                    cmd.DrawMesh(quad,Matrix4x4.identity,blend,0,0);
                }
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
            if(phase==0||phase==5){
                for(int k=0;k<3;k++){
                    RenderTexture.active=phase==0?targets[k]:wide[k];
                    reader.ReadPixels(new Rect(0,0,N,N),0,0);
                    RenderTexture.active=null;
                    Color[] values=reader.GetPixels();
                    int badBuffer=0;
                    for(int i=0;i<N*N;i++){
                        int x=i%N;
                        float weight=Mathf.Clamp01(5*gaps[x/8]);
                        Color original=src[k];original.a=weight;
                        Vector4 err=values[i]-Color.Lerp(original,dst[k],weight);
                        if(!(err.sqrMagnitude<.000004f))badBuffer++;
                    }
                    if(phase==0&&k<2)replay[k]=Image(N,N,(x,y)=>values[y*N+x]);
                    Report("RAFT_DEFERCHAIN_RGB buffer "+phase+" "+k+" "+badBuffer);
                    errors+=badBuffer;
                }
            }
        }
        for(int band=0;band<8;band++){
            int bad=0,changed=0,drift=0,halfDelta=0,replayBad=0,wideBad=0,peak=0;
            for(int i=0;i<N*N;i++){
                if((i%N)/8!=band)continue;
                Color a=frames[0][i];
                Vector4 delta=a-frames[1][i],control=a-frames[2][i];
                // Keep the original ideal-vs-half metric visible. Isolate the
                // composition step by replaying the exact measured half inputs.
                Vector4 wideDelta=frames[5][i]-frames[1][i];
                if(!(delta.sqrMagnitude<1e6f && control.sqrMagnitude<1e6f))bad++;
                if(!(delta.sqrMagnitude<.000016f))halfDelta++;
                if(!(wideDelta.sqrMagnitude<.000016f))wideBad++;
                if(!a.Equals(frames[4][i]))replayBad++;
                peak=Mathf.Max(peak,Mathf.RoundToInt(delta.magnitude*1000000));
                if(control.sqrMagnitude>1e-6f)changed++;
                if(!a.Equals(frames[3][i]))drift++;
                if(gaps[band]<=0&&!a.Equals(rampPixel(i%N)))bad++;
            }
            Report("RAFT_DEFERCHAIN_RGB "+band+" "+changed+" "+bad+" "+drift);
            Report("RAFT_DEFERCHAIN_RGB precision "+band+" "+halfDelta+" "+peak+" "+replayBad+" "+wideBad);
            errors+=replayBad+wideBad;
            bool partial=gaps[band]>0&&gaps[band]<.2f;
            if(bad!=0||drift!=0||(partial?changed!=512:changed!=0))errors++;
        }
        return errors==0;
    }
    Color rampPixel(int x){return new Color((x+.5f)/N,.375f,.625f,.5f);}
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DEFERCHAIN_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DEFERCHAIN_PASS vulkan linear":"RAFT_DEFERCHAIN_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DEFERCHAIN_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
