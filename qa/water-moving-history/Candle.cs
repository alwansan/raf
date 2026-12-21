using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_MOVEHIST_STAGE engine");}
    void Awake(){Report("RAFT_MOVEHIST_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"movehist.txt"),msg+"\n"); }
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
        var shaderMove=Resources.Load<Shader>("D860");
        if(!shaderMove||!shaderMove.isSupported)return false;
        var translate=new Material(shaderMove);
        if(translate.passCount!=1)return false;
        var half=RenderTextureFormat.RHalf;
        var history=new[]{target(half),target(half),target(half)};
        var reference=new[]{target(half),target(half)};
        var stale=target(half);
        var result=target(half);
        var empty=Image(N,N,(x,y)=>Color.clear);
        m.SetTexture("Depth",empty);
        m.SetTexture("StaticDepth",empty);
        m.SetFloat("_WaterHeight",0);
        m.SetFloat("Gain",0);
        m.SetFloat("HeightOffset",0);
        m.SetFloat("HeightGain",0);
        m.SetFloat("Propagation",.375f);
        m.SetFloat("Damping",.0625f);
        System.Func<int,int,int,float> seed=(layer,x,y)=>layer==0?
            ((x*3+y*5)%23-11)/64f:((x*7+y*3)%19-9)/64f;
        var inputs=new[]{Image(N,N,(x,y)=>Color.white*seed(0,x,y)),Image(N,N,(x,y)=>Color.white*seed(1,x,y))};
        Graphics.Blit(inputs[1],stale);
        var shifts=new[]{new Vector2(2,-3),Vector2.zero,new Vector2(-1,4),
            new Vector2(.5f,-.25f),new Vector2(-2.75f,1.5f),new Vector2(65,-65),new Vector2(2,-3)};
        Color[] first=null;
        int errors=0;
        for(int phase=0;phase<shifts.Length;phase++){
            var offset=shifts[phase];
            translate.SetVector("_Offset",new Vector4(offset.x,offset.y,0,0));
            for(int k=0;k<2;k++){
                Graphics.Blit(inputs[k],history[k]);
                Graphics.Blit(history[k],history[2],translate,0);
                var swap=history[k];history[k]=history[2];history[2]=swap;
                var shifted=Image(N,N,(x,y)=>{
                    float u=Mathf.Clamp(x+offset.x,0,N-1),v=Mathf.Clamp(y+offset.y,0,N-1);
                    int l=(int)u,b=(int)v,r=Mathf.Min(l+1,N-1),t=Mathf.Min(b+1,N-1);
                    return Color.white*Mathf.Lerp(Mathf.Lerp(seed(k,l,b),seed(k,r,b),u-l),
                        Mathf.Lerp(seed(k,l,t),seed(k,r,t),u-l),v-b);
                });
                Graphics.Blit(shifted,reference[k]);
            }
            var frames=new Color[3][];
            for(int mode=0;mode<3;mode++){
                m.SetTexture("MatrixT1",mode==1?reference[0]:history[0]);
                m.SetTexture("MatrixT2",mode==1?reference[1]:mode==2?stale:history[1]);
                Graphics.Blit(null,result,m,0);
                frames[mode]=read(result);
            }
            if(phase==0)first=frames[0];
            int bad=0,changed=0,drift=0;
            for(int i=0;i<N*N;i++){
                float a=frames[0][i].r;
                if(!(Mathf.Abs(a-frames[1][i].r)<.0005f))bad++;
                if(Mathf.Abs(a-frames[2][i].r)>.001f)changed++;
                if(phase==6&&a!=first[i].r)drift++;
            }
            int control=(phase==1?changed==0:changed>3000)?0:1;
            Report("RAFT_MOVEHIST_STAGE stale "+phase+" "+changed);
            Report("RAFT_MOVEHIST_RGB "+phase+" "+(3*N*N)+" "+bad+" "+control+" "+drift);
            errors+=bad+control+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_MOVEHIST_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_MOVEHIST_PASS vulkan linear":"RAFT_MOVEHIST_FAIL response"); }
        catch(System.Exception e){Report("RAFT_MOVEHIST_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
