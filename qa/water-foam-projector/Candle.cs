using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_FOAMVP_STAGE engine");}
    void Awake(){Report("RAFT_FOAMVP_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"foamvp.txt"),msg+"\n"); }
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
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var shader=Resources.Load<Shader>("D2423");
        if(!shader||!shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        m.SetVector("_WaterTileSizeInv",Vector4.one);
        m.SetVector("_WaterOffsetDelta",Vector4.zero);
        m.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        m.SetVector("_FoamParameters",new Vector4(0,0,0,.75f));
        var empty=Image(2,2,(x,y)=>Color.clear);
        foreach(var key in new[]{"_DisplacementDeltaMap","_DisplacementDeltaMap1","_DisplacementDeltaMap2","_DisplacementDeltaMap3"})
            m.SetTexture(key,empty);
        float[] values={.125f,.25f,.5f,1};
        var history=Image(N,N,(x,y)=>Color.white*values[x/16]);
        history.filterMode=FilterMode.Point;
        history.wrapMode=TextureWrapMode.Clamp;
        m.SetTexture("_FoamMapPrevious",history);
        int errors=0;
        for(int route=0;route<2;route++){
            var format=route==0?RenderTextureFormat.RHalf:RenderTextureFormat.RFloat;
            rt=new RenderTexture(N,N,0,format,RenderTextureReadWrite.Linear);
            if(!rt.Create()||rt.format!=format)return false;
            Color[] first=null;
            for(int phase=0;phase<7;phase++){
                float shift=phase==1?-.25f:phase==2?.25f:0;
                float w=phase==3?2:phase==5?-1:1;
                var prev=Matrix4x4.zero;
                prev.m00=2;
                prev.m03=-1+2*shift;
                prev.m13=phase==4?2:0;
                prev.m33=w;
                m.SetMatrix("_WaterProjectorPreviousVP",prev);
                var actual=Draw(m);
                if(phase==0)first=actual;
                int bad=0,leaks=0,drift=0,visible=0;
                for(int i=0;i<N*N;i++){
                    float u=(2*(i%N)+1f)/N-1;
                    float v=(2*(i/N)+1f)/N-1;
                    float oldU=.5f+.5f*(u+2*shift)/w;
                    bool valid=phase!=4&&w>0&&oldU>=0&&oldU<=1;
                    float previous=valid?Mathf.Min(.999f,values[(int)(oldU*4)]):0;
                    float edge=Mathf.Max(Mathf.Abs(u),Mathf.Abs(v));
                    float expected=(1-Mathf.Pow(1-previous,.75f))*(1-Mathf.Pow(edge,8));
                    float a=actual[i].r;
                    if(!(Mathf.Abs(a-expected)<.002f))bad++;
                    if(!valid&&a!=0)leaks++;
                    if(a>0)visible++;
                    if(phase==6&&a!=first[i].r)drift++;
                }
                if(visible!=(phase==4||phase==5?0:phase==1||phase==2?3072:4096))errors++;
                Report("RAFT_FOAMVP_STAGE visible "+(route*7+phase)+" "+visible);
                Report("RAFT_FOAMVP_RGB "+(route*7+phase)+" "+(N*N)+" "+bad+" "+leaks+" "+drift);
                errors+=bad+leaks+drift;
            }
            rt.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_FOAMVP_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_FOAMVP_PASS vulkan linear":"RAFT_FOAMVP_FAIL response"); }
        catch(System.Exception e){Report("RAFT_FOAMVP_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
