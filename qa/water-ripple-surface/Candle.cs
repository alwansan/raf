using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_WAVESURF_STAGE engine");}
    void Awake(){Report("RAFT_WAVESURF_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"wavesurf.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D865");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        var cam=new GameObject("Overlay").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.orthographic=true;
        cam.aspect=1;cam.orthographicSize=1;cam.nearClipPlane=.1f;cam.farClipPlane=10;
        var output=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        cam.targetTexture=output;
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,0),new Vector3(-1,1,0),new Vector3(1,1,0),new Vector3(1,-1,0)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        if(SystemInfo.supportedRenderTargetCount<3)return false;
        var targets=new[]{output,new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear),
            new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear)};
        var ids=new RenderTargetIdentifier[3];
        for(int j=0;j<3;j++){
            if(!targets[j].Create())return false;
            ids[j]=new RenderTargetIdentifier(targets[j]);
        }
        var background=new Color(.125f,.25f,.375f,.5f);
        var source=Resources.Load<Shader>("D884");
        if(!source||!source.isSupported)return false;
        var sim=new Material(source);
        if(sim.passCount!=1)return false;
        var empty=Image(N,N,(x,y)=>Color.clear);
        sim.SetTexture("Depth",empty);
        sim.SetTexture("StaticDepth",empty);
        sim.SetFloat("_WaterHeight",0);
        sim.SetFloat("Gain",0);
        sim.SetFloat("HeightGain",0);
        sim.SetFloat("HeightOffset",0);
        sim.SetFloat("Propagation",.5f);
        sim.SetFloat("Damping",.125f);
        var buffers=new RenderTexture[3];
        for(int k=0;k<3;k++){
            var rt=new RenderTexture(N,N,0,RenderTextureFormat.RFloat,RenderTextureReadWrite.Linear);
            rt.filterMode=FilterMode.Bilinear;
            rt.wrapMode=TextureWrapMode.Clamp;
            if(!rt.Create()||rt.format!=RenderTextureFormat.RFloat)return false;
            buffers[k]=rt;
        }
        System.Func<int,int,float> seed=(x,y)=>x==22&&y==17?.5f:x==41&&y==37?-.25f:0;
        var input=Image(N,N,(x,y)=>Color.white*seed(x,y));
        float[] now=new float[N*N],old=new float[N*N];
        System.Func<int,int,float> wave=(x,y)=>now[Mathf.Clamp(x,0,N-1)+N*Mathf.Clamp(y,0,N-1)];
        Color[][] first=new Color[3][];
        int errors=0;
        for(int phase=0;phase<7;phase++){
            if(phase==0||phase==6){
                Graphics.Blit(input,buffers[0]);
                Graphics.Blit(empty,buffers[1]);
                for(int i=0;i<N*N;i++){now[i]=seed(i%N,i/N);old[i]=0;}
            }
            sim.SetTexture("MatrixT1",buffers[0]);
            sim.SetTexture("MatrixT2",buffers[1]);
            Graphics.Blit(null,buffers[2],sim,0);
            Graphics.Blit(buffers[2],buffers[1]);
            var swap=buffers[0];buffers[0]=buffers[1];buffers[1]=swap;
            var next=new float[N*N];
            float fraction=1f/(N-1);
            for(int i=0;i<N*N;i++){
                int x=i%N,y=i/N;
                float near=wave(x-1,y)+wave(x+1,y)+wave(x,y-1)+wave(x,y+1);
                float far=wave(x-2,y)+wave(x+2,y)+wave(x,y-2)+wave(x,y+2);
                next[i]=(now[i]+.25f*Mathf.Lerp(near,far,fraction)-old[i])*.875f;
            }
            old=now;now=next;
            RenderTexture.active=buffers[0];
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var measured=reader.GetPixels();
            int mismatchHistory=0,active=0;
            for(int i=0;i<N*N;i++){
                if(!(Mathf.Abs(measured[i].r-now[i])<.0001f))mismatchHistory++;
                if(Mathf.Abs(measured[i].r)>.001f)active++;
            }
            Report("RAFT_WAVESURF_STAGE history "+phase+" "+active+" "+mismatchHistory);
            if(active==0)errors++;
            m.SetTexture("_SimulationMatrix",buffers[0]);
            float amplitude=1,multiplier=2,power=2;
            int step=1;
            bool fade=false;
            m.SetFloat("_Amplitude",amplitude);
            m.SetFloat("_Multiplier",multiplier);
            m.SetFloat("_Spread",(float)step/N);
            m.SetFloat("_Fadeout",fade?1:0);
            m.SetFloat("_FadePower",power);
            using(var cmd=new CommandBuffer()){
                cmd.SetRenderTarget(ids,ids[0]);
                cmd.ClearRenderTarget(true,true,background);
                cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*2),m,0,0);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            int bad=mismatchHistory,leaks=0,drift=0;
            for(int j=0;j<3;j++){
                RenderTexture.active=targets[j];
                reader.ReadPixels(new Rect(0,0,N,N),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                if(phase==0)first[j]=pixels;
                int mismatch=0,flipped=0;
                for(int i=0;i<pixels.Length;i++){
                    int x=i%N,y=i/N;
                    float u=(2*x+1f)/N-1,v=(2*y+1f)/N-1;
                    float weight=fade?1-Mathf.Pow(Mathf.Min(1,Mathf.Sqrt(u*u+v*v)),power):1;
                    for(int orientation=0;orientation<2;orientation++){
                        int row=orientation==0?y:N-1-y;
                        Color expected=background;
                        if(j==0)expected.g+=wave(x,row)*amplitude*weight;
                        if(j==1){
                            expected.r+=(wave(x+step,row)-wave(x-step,row))*multiplier*weight;
                            expected.g+=(wave(x,row+step)-wave(x,row-step))*multiplier*weight;
                        }
                        Vector4 d=pixels[i]-expected;
                        if(!(d.sqrMagnitude<4e-6f)){
                            if(orientation==0)mismatch++;else flipped++;
                        }
                    }
                    if(pixels[i].b!=background.b||pixels[i].a!=background.a||
                       (j==0&&pixels[i].r!=background.r)||(j==2&&!pixels[i].Equals(background)))leaks++;
                    if(phase==6&&!pixels[i].Equals(first[j][i]))drift++;
                }
                Report("RAFT_WAVESURF_STAGE target "+phase+" "+j+" "+mismatch+" "+flipped);
                bad+=mismatch;
            }
            Report("RAFT_WAVESURF_RGB "+phase+" "+(4*N*N)+" "+bad+" "+leaks+" "+drift);
            errors+=bad+leaks+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_WAVESURF_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_WAVESURF_PASS vulkan linear":"RAFT_WAVESURF_FAIL response"); }
        catch(System.Exception e){Report("RAFT_WAVESURF_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
