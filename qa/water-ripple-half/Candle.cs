using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_HALFSTEP_STAGE engine");}
    void Awake(){Report("RAFT_HALFSTEP_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"halfstep.txt"),msg+"\n"); }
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
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        System.Func<RenderTextureFormat,RenderTexture> target=format=>{
            var rt=new RenderTexture(N,N,0,format,RenderTextureReadWrite.Linear);
            rt.filterMode=FilterMode.Bilinear;
            rt.wrapMode=TextureWrapMode.Clamp;
            if(!rt.Create()||rt.format!=format)throw new System.Exception();
            return rt;
        };
        System.Func<RenderTexture,Color[]> read=rt=>{
            RenderTexture.active=rt;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            return reader.GetPixels();
        };
        var now=target(RenderTextureFormat.RHalf);
        var old=target(RenderTextureFormat.RHalf);
        var temp=target(RenderTextureFormat.RHalf);
        var full=target(RenderTextureFormat.RFloat);
        var replay=target(RenderTextureFormat.RHalf);
        var seed=Image(N,N,(x,y)=>Color.white*((x*5+y*3)%17-8)/32f);
        var empty=Image(N,N,(x,y)=>Color.clear);
        m.SetTexture("Depth",empty);
        m.SetTexture("StaticDepth",empty);
        m.SetFloat("_WaterHeight",0);
        m.SetFloat("Gain",0);
        m.SetFloat("HeightOffset",0);
        m.SetFloat("HeightGain",0);
        m.SetFloat("Propagation",.375f);
        m.SetFloat("Damping",.0625f);
        Color[] first=null;
        int errors=0;
        for(int phase=0;phase<7;phase++){
            if(phase==0||phase==6){
                Graphics.Blit(seed,now);
                Graphics.Blit(empty,old);
            }
            m.SetTexture("MatrixT1",now);
            m.SetTexture("MatrixT2",old);
            Graphics.Blit(null,full,m,0);
            Graphics.Blit(null,temp,m,0);
            Graphics.Blit(full,replay);
            Graphics.Blit(temp,old);
            var reference=read(full);
            var converted=read(replay);
            var stored=read(old);
            if(phase==0)first=stored;
            int bad=0,copy=0,drift=0,rounded=0,positive=0,negative=0;
            for(int i=0;i<N*N;i++){
                float x=reference[i].r,y=stored[i].r;
                if(!(Mathf.Abs(x-y)<=Mathf.Max(6e-8f,Mathf.Abs(x)/1024f)))bad++;
                if(y!=converted[i].r)copy++;
                if(phase==6&&y!=first[i].r)drift++;
                if(x!=y)rounded++;
                if(y>.001f)positive++;
                if(y<-.001f)negative++;
            }
            Report("RAFT_HALFSTEP_STAGE values "+phase+" "+rounded+" "+positive+" "+negative);
            Report("RAFT_HALFSTEP_RGB "+phase+" "+(3*N*N)+" "+bad+" "+copy+" "+drift);
            if(rounded==0||positive==0||negative==0)errors++;
            errors+=bad+copy+drift;
            var swap=now;now=old;old=swap;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_HALFSTEP_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_HALFSTEP_PASS vulkan linear":"RAFT_HALFSTEP_FAIL response"); }
        catch(System.Exception e){Report("RAFT_HALFSTEP_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
