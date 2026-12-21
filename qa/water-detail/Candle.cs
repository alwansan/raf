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
        Debug.Log("RAFT_DETAIL_RGB "+id+" "+m.passCount);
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
    bool Test()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
           QualitySettings.activeColorSpace!=ColorSpace.Linear) return false;
        Material noise=Load(859,4),ime=Load(869,4),front=Load(872,2);
        if(!front.HasProperty("_WaterStencilId")||!front.HasProperty("_WaterStencilIdInv"))return false;
        rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        noise.SetVector("_Period",Vector4.one*4);
        noise.SetVector("_Param",new Vector4(.25f,.5f,.75f,1));
        bool ok=true;
        for(int i=0;i<4;i++){
            noise.SetVector("_Offset",Vector4.zero);
            var a=Draw(noise,i,null);
            noise.SetVector("_Offset",new Vector4(.125f,.375f,.6875f,0));
            int changed=Changes(a,Draw(noise,i,null));
            noise.SetVector("_Offset",Vector4.zero);
            int restored=Changes(a,Draw(noise,i,null));
            Debug.Log("RAFT_DETAIL_RGB "+i+" "+changed+" "+restored);
            ok &= changed>0 && restored==0;
        }
        var input=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)input.SetPixel(x,y,new Color(x/64f,y/64f,0,1));
        input.Apply();
        ime.SetTexture("_UnderwaterMask",Texture2D.whiteTexture);
        ime.SetTexture("_DistortionTex",Texture2D.whiteTexture);
        ime.SetFloat("_DistortionIntensity",0);
        var baseline=Draw(ime,2,input);
        ime.SetFloat("_DistortionIntensity",.2f);
        int delta=Changes(baseline,Draw(ime,2,input));
        ime.SetFloat("_DistortionIntensity",0);
        int drift=Changes(baseline,Draw(ime,2,input));
        Debug.Log("RAFT_DETAIL_RGB 869 "+delta+" "+drift);
        return ok && delta>0 && drift==0;
    }
    void Start()
    {
        try{Debug.Log(Test()?"RAFT_DETAIL_PASS vulkan linear":"RAFT_DETAIL_FAIL response");}
        catch(System.Exception){Debug.Log("RAFT_DETAIL_FAIL setup");}
    }
}
