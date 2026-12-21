using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_FOAMOVER_STAGE engine");}
    void Awake(){Report("RAFT_FOAMOVER_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"foamover.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D855");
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
        var background=new Color(.125f,.25f,.375f,.5f);
        System.Func<int,float> red=x=>(x/16)*.25f;
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<7;phase++){
            float amplitude=phase==1?0:phase==2?.5f:1;
            m.SetFloat("_Amplitude",amplitude);
            m.SetTexture("_MainTex",Image(N,N,(x,y)=>new Color(red(x),.75f,.25f,phase==3?0:1)));
            m.SetTextureScale("_MainTex",phase==4?new Vector2(-1,.5f):Vector2.one);
            m.SetTextureOffset("_MainTex",phase==4?new Vector2(1,.25f):Vector2.zero);
            using(var cmd=new CommandBuffer()){
                cmd.ClearRenderTarget(true,true,background);
                for(int layer=0;layer<(phase==5?2:1);layer++)
                    cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*2),m,0,0);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,alpha=0,drift=0;
            for(int i=0;i<pixels.Length;i++){
                int x=i%N;
                float v=(i/N+.5f)/N;
                float falloff=1-Mathf.Sin(2*Mathf.Abs(v-.5f));
                float source=falloff*red(phase==4?N-1-x:x)*amplitude;
                Color expected=background+Color.white*(source*source*(phase==5?2:1));
                Color d=pixels[i]-expected;
                if(!(Mathf.Abs(d.r)<.002f&&Mathf.Abs(d.g)<.002f&&Mathf.Abs(d.b)<.002f))bad++;
                if(!(Mathf.Abs(d.a)<.002f))alpha++;
                if((phase==3||phase==6)&&!pixels[i].Equals(first[i]))drift++;
            }
            Report("RAFT_FOAMOVER_RGB "+phase+" "+pixels.Length+" "+bad+" "+alpha+" "+drift);
            Report("RAFT_FOAMOVER_STAGE samples "+phase+" "+Mathf.RoundToInt(pixels[56].r*10000)+" "+Mathf.RoundToInt(pixels[32*N+56].r*10000));
            errors+=bad+alpha+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_FOAMOVER_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_FOAMOVER_PASS vulkan linear":"RAFT_FOAMOVER_FAIL response"); }
        catch(System.Exception e){Report("RAFT_FOAMOVER_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
