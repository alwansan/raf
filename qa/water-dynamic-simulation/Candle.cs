using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_DYNSIM_STAGE engine");}
    void Awake(){Report("RAFT_DYNSIM_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"dynsim.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D884");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        System.Func<int,int,float> wave=(x,y)=>{
            x=Mathf.Clamp(x,0,N-1);
            y=Mathf.Clamp(y,0,N-1);
            return ((x*3+Mathf.Min(y,N-1-y)*5)%9-4)/16f;
        };
        System.Func<int,float> history=x=>(x%5-2)/16f;
        m.SetTexture("MatrixT1",Image(N,N,(x,y)=>Color.white*wave(x,y)));
        m.SetTexture("MatrixT2",Image(N,N,(x,y)=>Color.white*history(x)));
        m.SetFloat("_WaterHeight",1);
        m.SetFloat("HeightOffset",0);
        m.SetFloat("HeightGain",1);
        m.SetFloat("Gain",1);
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<7;phase++){
            float propagation=phase==1?0:.5f;
            float damping=phase==2?.25f:0;
            System.Func<int,float> force=x=>phase==4?(x<32?.5f:-.25f):phase==5?(x<32?8:-8):0;
            System.Func<int,bool> solid=x=>phase==3&&x%4==2;
            m.SetFloat("Propagation",propagation);
            m.SetFloat("Damping",damping);
            m.SetTexture("StaticDepth",Image(N,N,(x,y)=>Color.white*(solid(x)?2:0)));
            m.SetTexture("Depth",Image(N,N,(x,y)=>new Color(0,force(x),0,1)));
            Graphics.Blit(Texture2D.blackTexture,output,m,0);
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,channels=0,drift=0;
            for(int i=0;i<pixels.Length;i++){
                int x=i%N,y=i/N;
                float adjacent=wave(x-1,y)+wave(x+1,y)+wave(x,y-1)+wave(x,y+1);
                float height=(2*wave(x,y)*(1-propagation)+.5f*propagation*adjacent-history(x))*(1-damping);
                float expected=solid(x)?Mathf.Max(0,wave(x-1,y),wave(x+1,y)):height+Mathf.Clamp(force(x),-5,5);
                Color a=pixels[i];
                if(!(Mathf.Abs(a.r-expected)<.0005f))bad++;
                if(a.r!=a.g||a.r!=a.b||a.r!=a.a)channels++;
                if(phase==6&&!a.Equals(first[i]))drift++;
            }
            Report("RAFT_DYNSIM_RGB "+phase+" "+pixels.Length+" "+bad+" "+channels+" "+drift);
            Report("RAFT_DYNSIM_STAGE samples "+phase+" "+Mathf.RoundToInt((8+pixels[18].r)*1024)+" "+Mathf.RoundToInt((8+pixels[50].r)*1024));
            errors+=bad+channels+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DYNSIM_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DYNSIM_PASS vulkan linear":"RAFT_DYNSIM_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DYNSIM_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
