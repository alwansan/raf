using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_GRADFOAM_STAGE engine");}
    void Awake(){Report("RAFT_GRADFOAM_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"gradfoam.txt"),msg+"\n"); }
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
        m.SetVector("_FoamParameters",new Vector4(.6f,0,0,.9f));
        var prev=Matrix4x4.zero;prev.m33=1;
        m.SetMatrix("_WaterProjectorPreviousVP",prev);
        string[] names={"_DisplacementDeltaMap","_DisplacementDeltaMap1","_DisplacementDeltaMap2","_DisplacementDeltaMap3"};
        int errors=0;
        for(int route=0;route<2;route++){
            var format=route==0?RenderTextureFormat.RHalf:RenderTextureFormat.RFloat;
            rt=new RenderTexture(N,N,0,format,RenderTextureReadWrite.Linear);
            if(!rt.Create()||rt.format!=format)return false;
            Color[] first=null;
            for(int phase=0;phase<7;phase++){
                Color sum=Color.clear;
                for(int k=0;k<4;k++){
                    Color d=Color.clear;
                    if(phase==1||phase==2)d=new Color(.25f,0,phase==1?.25f:-.25f,0);
                    if(phase==3)d=new Color(0,k%2==0?.25f:-.25f,0,0);
                    if(phase==4)d=new Color(0,.25f,0,0);
                    if(phase==5)d=new Color(.375f,0,.375f,.125f);
                    sum+=d;
                    m.SetTexture(names[k],Image(2,2,(x,y)=>d));
                }
                float history=phase==5?.375f:0;
                m.SetTexture("_FoamMapPrevious",Image(2,2,(x,y)=>Color.white*history));
                float gradient=Mathf.Max(0,.94f+sum.g*sum.g-sum.r*sum.b)+.5f*sum.a;
                float center=1-Mathf.Pow(1-history,.9f)*Mathf.Exp(-.05f*.6f*gradient);
                var actual=Draw(m);
                if(phase==0)first=actual;
                int bad=0,border=0,drift=0;
                for(int i=0;i<N*N;i++){
                    float u=Mathf.Abs((2*(i%N)+1f)/N-1);
                    float v=Mathf.Abs((2*(i/N)+1f)/N-1);
                    float edge=Mathf.Max(u,v);
                    float expected=center*(1-Mathf.Pow(edge,8));
                    if(!(Mathf.Abs(actual[i].r-expected)<.001f)){
                        if(edge>.75f)border++;else bad++;
                    }
                    if(phase==6&&actual[i].r!=first[i].r)drift++;
                }
                Report("RAFT_GRADFOAM_STAGE center "+(route*7+phase)+" "+Mathf.RoundToInt(actual[N*32+32].r*10000));
                Report("RAFT_GRADFOAM_RGB "+(route*7+phase)+" "+(N*N)+" "+bad+" "+border+" "+drift);
                errors+=bad+border+drift;
            }
            rt.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_GRADFOAM_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_GRADFOAM_PASS vulkan linear":"RAFT_GRADFOAM_FAIL response"); }
        catch(System.Exception e){Report("RAFT_GRADFOAM_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
