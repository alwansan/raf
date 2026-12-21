using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_FOAMHIST_STAGE engine");}
    void Awake(){Report("RAFT_FOAMHIST_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"foamhist.txt"),msg+"\n"); }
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
    RenderTexture rt;
    Texture2D reader;
    Color[] Draw(Material m)
    {
        RenderTexture.active=rt;
        GL.Clear(true,true,Color.clear);
        GL.PushMatrix();
        try {
            GL.LoadOrtho();
            if(!m.SetPass(0))throw new System.Exception();
            GL.Begin(GL.QUADS);
            GL.TexCoord2(0,0); GL.Vertex3(0,0,0);
            GL.TexCoord2(1,0); GL.Vertex3(1,0,0);
            GL.TexCoord2(1,1); GL.Vertex3(1,1,0);
            GL.TexCoord2(0,1); GL.Vertex3(0,1,0);
            GL.End();
        } finally { GL.PopMatrix(); }
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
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
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,0),new Vector3(-1,1,0),new Vector3(1,1,0),new Vector3(1,-1,0)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var local=Resources.Load<Shader>("D2423");
        if(!local||!local.isSupported)return false;
        var foam=new Material(local);
        if(foam.passCount!=1)return false;
        var zero=Image(2,2,(x,y)=>Color.clear);
        foam.SetVector("_WaterTileSizeInv",Vector4.one);
        foam.SetVector("_WaterOffsetDelta",Vector4.zero);
        foam.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        var prev=Matrix4x4.zero;prev.m33=1;
        foam.SetMatrix("_WaterProjectorPreviousVP",prev);
        foreach(var key in new[]{"_DisplacementDeltaMap","_DisplacementDeltaMap1","_DisplacementDeltaMap2","_DisplacementDeltaMap3"})
            foam.SetTexture(key,zero);
        m.SetTexture("_MainTex",Image(N,N,(x,y)=>new Color(.5f,0,0,1)));
        int errors=0;
        for(int route=0;route<2;route++){
            var format=route==0?RenderTextureFormat.RHalf:RenderTextureFormat.RFloat;
            var output=new RenderTexture(N,N,24,format,RenderTextureReadWrite.Linear);
            rt=new RenderTexture(N,N,0,format,RenderTextureReadWrite.Linear);
            if(!output.Create()||!rt.Create()||output.format!=format||rt.format!=format)return false;
            output.filterMode=FilterMode.Bilinear;
            cam.targetTexture=output;
            Color[] first=null;
            for(int phase=0;phase<7;phase++){
                float amplitude=phase==1?0:phase==2?.5f:1;
                float retention=phase==3?0:phase==4?.5f:.9f;
                int layers=phase==5?2:1;
                m.SetFloat("_Amplitude",amplitude);
                using(var cmd=new CommandBuffer()){
                    cmd.ClearRenderTarget(true,true,Color.clear);
                    for(int k=0;k<layers;k++)cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*2),m,0,0);
                    cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                    try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
                }
                float s=.5f*amplitude*(1-Mathf.Sin(1f/N));
                float previous=s*s*layers;
                foam.SetVector("_FoamParameters",new Vector4(.6f,0,0,retention));
                foam.SetTexture("_FoamMapPrevious",output);
                var actual=Draw(foam);
                foam.SetTexture("_FoamMapPrevious",Image(2,2,(x,y)=>Color.white*previous));
                var reference=Draw(foam);
                if(phase==0)first=actual;
                float v=Mathf.Log(1f/(1f-previous),2f)*retention*13.86294365f+.94f*.6f;
                float expected=1-Mathf.Pow(2,-.07213475555f*v);
                int bad=0,center=0,drift=0;
                for(int i=0;i<N*N;i++){
                    float a=actual[i].r;
                    if(!(Mathf.Abs(a-reference[i].r)<.001f))bad++;
                    if(i%N>=28&&i%N<36&&i/N>=28&&i/N<36&&!(Mathf.Abs(a-expected)<.002f))center++;
                    if(phase==6&&a!=first[i].r)drift++;
                }
                Report("RAFT_FOAMHIST_STAGE center "+(route*7+phase)+" "+Mathf.RoundToInt(actual[32*N+32].r*10000));
                Report("RAFT_FOAMHIST_RGB "+(route*7+phase)+" "+(2*N*N)+" "+bad+" "+center+" "+drift);
                errors+=bad+center+drift;
            }
            cam.targetTexture=null;
            output.Release();rt.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_FOAMHIST_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_FOAMHIST_PASS vulkan linear":"RAFT_FOAMHIST_FAIL response"); }
        catch(System.Exception e){Report("RAFT_FOAMHIST_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
