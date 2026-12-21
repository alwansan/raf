using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_DISTORT_STAGE engine");}
    void Awake(){Report("RAFT_DISTORT_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"distort.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D869");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=4)return false;
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var ramp=Image(N,N,(x,y)=>new Color((x+.5f)/N,.25f,.5f,1));
        ramp.filterMode=FilterMode.Bilinear;
        var mask=new Texture2D(N,N,TextureFormat.R8,false,true);
        var codes=new byte[]{0,32,64,96,128,160,224,255};
        var raw=new byte[N*N];
        for(int i=0;i<raw.Length;i++)raw[i]=codes[(i%N)/8];
        mask.LoadRawTextureData(raw);
        mask.filterMode=FilterMode.Bilinear;
        mask.wrapMode=TextureWrapMode.Clamp;
        mask.Apply(false,true);
        m.SetTexture("_UnderwaterMask",mask);
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<5;phase++){
            float direction=phase==1?-1f:phase==2?0f:1f;
            float strength=phase==3?0f:.25f;
            var map=Image(N/4,N/4,(x,y)=>new Color(.75f+direction*.125f,.75f,0,1));
            map.filterMode=FilterMode.Bilinear;
            map.wrapMode=TextureWrapMode.Repeat;
            m.SetTexture("_DistortionTex",map);
            m.SetFloat("_DistortionIntensity",strength);
            Report("RAFT_DISTORT_STAGE draw "+phase);
            Graphics.Blit(ramp,output,m,2);
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,dry=0,changed=0,drift=0;
            for(int i=0;i<pixels.Length;i++){
                int x=i%N;
                float center=x+.5f;
                float offset=N*strength*direction*.125f*codes[x/8]/255f;
                float expected=Mathf.Clamp(center+offset,.5f,N-.5f);
                Color p=pixels[i];
                if(!(Mathf.Abs(p.r*N-expected)<.05f)||p.g!=.25f||p.b!=.5f||p.a!=1)bad++;
                if(p.r*N!=center){
                    if(x<8)dry++;
                    else changed++;
                }
                if(phase==4&&!p.Equals(first[i]))drift++;
            }
            Report("RAFT_DISTORT_RGB "+phase+" "+changed+" "+dry+" "+bad+" "+drift);
            if(bad!=0||dry!=0||drift!=0||changed!=(phase==1?3584:phase==2||phase==3?0:3520))errors++;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DISTORT_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DISTORT_PASS vulkan linear":"RAFT_DISTORT_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DISTORT_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
