using UltimateWater.Internal;
using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_PLANEDEPTH_STAGE engine");}
    void Awake(){Report("RAFT_PLANEDEPTH_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"planedepth.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int W=32,H=16;
    Color Signal(int index){
        return new Color((index+1)*.25f,index%2,1-index%2,1);
    }
    bool Matches(Color value,Color expected){
        return Mathf.Abs(value.r-expected.r)<=Mathf.Max(1f,expected.r)*.002f
            && value.g==expected.g && value.b==expected.b;
    }
    System.Collections.IEnumerator Run(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear){
            Report("RAFT_PLANEDEPTH_FAIL device");yield break;
        }
        var shader=Resources.Load<Shader>("D2450");
        if(!shader||!shader.isSupported){Report("RAFT_PLANEDEPTH_FAIL shader");yield break;}
        var mat=new Material(shader);
        var cameras=new Camera[2];
        for(int i=0;i<2;i++){
            var cam=new GameObject("Mirror"+i).AddComponent<Camera>();
            cam.enabled=false;cam.clearFlags=CameraClearFlags.SolidColor;
            cam.cullingMask=0;cam.allowHDR=true;cam.allowMSAA=false;
            cameras[i]=cam;
        }
        var captures=new RenderTexture[8];
        var frames=new RenderTexture[8,6];
        var format=RenderTextureFormat.ARGBHalf;
        for(int n=0;n<8;n++)for(int mip=0;mip<6;mip++){
            var t=new RenderTexture(W>>mip,Mathf.Max(1,H>>mip),0,format,RenderTextureReadWrite.Linear);
            if(!t.Create()){Report("RAFT_PLANEDEPTH_FAIL snapshot");yield break;}
            frames[n,mip]=t;
            if(mip==0){
                var raw=new RenderTexture(W,H,0,format,RenderTextureReadWrite.Linear);
                if(!raw.Create()){Report("RAFT_PLANEDEPTH_FAIL raw");yield break;}
                captures[n]=raw;
            }
        }
        var seen=new System.Collections.Generic.HashSet<int>();
        RenderTexture shared=null;
        int reused=0;
        for(int frame=0;frame<4;frame++){
            var leases=new TemporaryRenderTexture[2];
            for(int k=0;k<2;k++){
                int i=k^(frame%2);
                leases[i]=RenderTexturesCache.GetTemporary(W,H,0,format,true,false,true);
                var output=leases[i].Texture;
                if(!output.IsCreated()&&!output.Create()){Report("RAFT_PLANEDEPTH_FAIL create");yield break;}
                output.filterMode=FilterMode.Trilinear;output.wrapMode=TextureWrapMode.Clamp;
                if(output.mipmapCount!=6||!output.autoGenerateMips||output.depth!=0){
                    Report("RAFT_PLANEDEPTH_FAIL mips");yield break;
                }
                seen.Add(output.GetInstanceID());
                var temp=new Allocator(output).Allocate();
                var src=temp.Texture;
                if(!src||src.depth!=16||src==output){Report("RAFT_PLANEDEPTH_FAIL source");yield break;}
                if(shared==null)shared=src;
                else if(shared==src)reused++;
                var camera=cameras[i];
                camera.targetTexture=src;
                camera.backgroundColor=Signal(frame*2+i);
                camera.Render();
                camera.targetTexture=null;
                // Freeze the delivered camera color without forcing a CPU sync.
                Graphics.CopyTexture(src,0,0,captures[frame*2+i],0,0);
                Graphics.Blit(src,output,mat,0);
                RenderTexture.active=null;
                temp.Dispose();
            }
            // Snapshot only after both draws have overwritten the shared scratch target.
            if(leases[0].Texture==leases[1].Texture){Report("RAFT_PLANEDEPTH_FAIL alias");yield break;}
            for(int i=0;i<2;i++){
                for(int mip=0;mip<6;mip++)
                    Graphics.CopyTexture(leases[i].Texture,0,mip,frames[2*frame+i,mip],0,0);
                leases[i].Dispose();
            }
            yield return null;
        }
        Report("RAFT_PLANEDEPTH_STAGE reuse "+seen.Count+" "+reused);
        int errors=seen.Count==2&&reused==7?0:1;
        for(int n=0;n<8;n++){
            int bad=0,alpha=0,stale=0,reads=0;
            // Unity interprets Camera.backgroundColor as a display-space color.
            Color expected=Signal(n).linear;
            var rawReader=new Texture2D(W,H,TextureFormat.RGBAFloat,false,true);
            RenderTexture.active=captures[n];
            rawReader.ReadPixels(new Rect(0,0,W,H),0,0);
            RenderTexture.active=null;
            var rawPixels=rawReader.GetPixels();
            Color delivered=rawPixels[0];
            int sourceErrors=0;
            foreach(var pixel in rawPixels)
                if(!Matches(pixel,expected)||pixel.r!=delivered.r)sourceErrors++;
            errors+=sourceErrors;
            Report("RAFT_PLANEDEPTH_STAGE color "+n+" "+Mathf.RoundToInt(Signal(n).r*10000)+" "+Mathf.RoundToInt(expected.r*10000)+" "+Mathf.RoundToInt(delivered.r*10000)+" "+sourceErrors);
            Destroy(rawReader);captures[n].Release();Destroy(captures[n]);
            for(int mip=0;mip<6;mip++){
                var t=frames[n,mip];
                int w=t.width,h=t.height,sx=W/w,sy=H/h;
                var reader=new Texture2D(w,h,TextureFormat.RGBAFloat,false,true);
                RenderTexture.active=t;
                reader.ReadPixels(new Rect(0,0,w,h),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                    Color a=pixels[y*w+x];
                    if(a.r!=delivered.r||a.g!=delivered.g||a.b!=delivered.b)bad++;
                    if(Matches(a,Signal(n^1).linear)||(n>=2&&Matches(a,Signal(n-2).linear)))stale++;
                    float sum=0;
                    for(int j=0;j<sy;j++)for(int i=0;i<sx;i++){
                        float u=(x*sx+i+.5f)/W-.5f,v=(y*sy+j+.5f)/H-.5f;
                        sum+=Mathf.Max(0,1-4*(u*u+v*v));
                    }
                    if(!(Mathf.Abs(a.a-sum/(sx*sy))<.003f))alpha++;
                    reads++;
                }
                Destroy(reader);t.Release();Destroy(t);
            }
            Report("RAFT_PLANEDEPTH_RGB "+n+" "+reads+" "+bad+" "+alpha+" "+stale);
            errors+=bad+alpha+stale;
        }
        Report(errors==0?"RAFT_PLANEDEPTH_PASS vulkan linear":"RAFT_PLANEDEPTH_FAIL response");
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        yield return null;
        var test=Run();
        while(true){
            bool next;
            try{next=test.MoveNext();}
            catch(System.Exception e){Report("RAFT_PLANEDEPTH_FAIL "+e.GetType().Name.ToLowerInvariant());next=false;}
            if(!next)yield break;
            yield return test.Current;
        }
    }
}
