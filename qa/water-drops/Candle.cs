using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=64;
    RenderTexture rt;
    Texture2D reader;
    Material Load(int id,int count)
    {
        Shader s=Resources.Load<Shader>("D"+id);
        if(!s || !s.isSupported) throw new System.Exception();
        Material m=new Material(s);
        Debug.Log("RAFT_DROPS_RGB "+id+" "+m.passCount);
        if(m.passCount!=count) throw new System.Exception();
        return m;
    }
    Color[] Draw(Material m,int pass,Texture t)
    {
        RenderTexture.active=rt;
        GL.Clear(true,true,new Color(-2,-2,-2,-2));
        Graphics.Blit(t,rt,m,pass);
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Changes(Color[] a,Color[] b)
    {
        int n=0;
        for(int i=0;i<a.Length;i++){
            float d=((Vector4)(a[i]-b[i])).sqrMagnitude;
            if(float.IsNaN(d)||float.IsInfinity(d)) throw new System.Exception();
            if(d>1e-9f)n++;
        }
        return n;
    }
    const int Q=N/4;
    RenderTexture Mask()
    {
        var mask=new RenderTexture(Q,Q,0,RenderTextureFormat.RHalf,RenderTextureReadWrite.Linear);
        mask.filterMode=FilterMode.Bilinear;
        RenderTexture.active=mask;
        GL.Clear(false,true,Color.black);
        RenderTexture.active=null;
        return mask;
    }
    bool Test()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
           QualitySettings.activeColorSpace!=ColorSpace.Linear ||
           !SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.RHalf)) return false;
        Material history=Load(881,1),drops=Load(882,1);
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var readMask=new Texture2D(Q,Q,TextureFormat.RGBAFloat,false,true);
        RenderTexture a=Mask(),b=Mask();
        float fade=history.GetFloat("_Fadeout"),add=history.GetFloat("_Fadein");
        if(Mathf.Abs(fade-.98f)>1e-5f||Mathf.Abs(add-.03f)>1e-5f)return false;
        int bad=0,checks=0;
        // RHalf writes may truncate or round. Bound each step using the value
        // actually stored by the preceding frame rather than accumulated drift.
        float previous=0;
        for(int frame=0;frame<72;frame++){
            bool submerged=frame<60;
            history.SetTexture("_UnderwaterMask",submerged?Texture2D.whiteTexture:Texture2D.blackTexture);
            Graphics.Blit(a,b,history,0);
            RenderTexture.active=b;
            readMask.ReadPixels(new Rect(0,0,Q,Q),0,0);
            RenderTexture.active=null;
            float expected=Mathf.Min(1,previous*fade+(submerged?add:0));
            var values=readMask.GetPixels();
            foreach(var value in values){
                if(!(Mathf.Abs(value.r-expected)<.001f))bad++;
                checks++;
            }
            previous=values[0].r;
            if(frame==59 && previous<.999f)return false;
            var swap=a;a=b;b=swap;
        }
        Debug.Log("RAFT_DROPS_RGB 881 "+checks+" "+bad+" "+Mathf.RoundToInt(previous*1000));
        var image=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)
            image.SetPixel(x,y,new Color(x/(float)N,y/(float)N,.5f,1));
        image.Apply();
        drops.SetTexture("_NormalMap",Texture2D.whiteTexture);
        drops.SetTexture("_SubtractiveMask",Texture2D.blackTexture);
        drops.SetTexture("_UnderwaterMask",Texture2D.blackTexture);
        drops.SetTexture("_Mask",a);
        drops.SetFloat("_Intensity",0);
        var reference=Draw(drops,0,image);
        drops.SetFloat("_Intensity",.125f);
        var active=Draw(drops,0,image);
        int moved=Changes(reference,active);
        drops.SetTexture("_UnderwaterMask",Texture2D.whiteTexture);
        int blocked=Changes(reference,Draw(drops,0,image));
        drops.SetTexture("_UnderwaterMask",Texture2D.blackTexture);
        drops.SetTexture("_Mask",Texture2D.blackTexture);
        int dry=Changes(reference,Draw(drops,0,image));
        drops.SetTexture("_Mask",a);
        int drift=Changes(active,Draw(drops,0,image));
        Debug.Log("RAFT_DROPS_RGB 882 "+moved+" "+blocked+" "+dry+" "+drift);
        return bad==0 && previous>.75f && previous<.82f && moved>0 && blocked==0 && dry==0 && drift==0;
    }
    void Start()
    {
        try{Debug.Log(Test()?"RAFT_DROPS_PASS vulkan linear":"RAFT_DROPS_FAIL response");}
        catch(System.Exception){Debug.Log("RAFT_DROPS_FAIL setup");}
    }
}
