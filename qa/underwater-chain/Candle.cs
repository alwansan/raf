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
        Debug.Log("RAFT_CHAIN_RGB "+id+" "+m.passCount);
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
    Color[] Linked(Material noise, Material ime, RenderTexture map, Texture2D image, float time, float intensity)
    {
        noise.SetVector("_Offset",new Vector4(0,0,time,0));
        Graphics.Blit(null,map,noise,3);
        ime.SetTexture("_DistortionTex",map);
        ime.SetFloat("_DistortionIntensity",intensity);
        return Draw(ime,2,image);
    }
    bool Test()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
           QualitySettings.activeColorSpace!=ColorSpace.Linear) return false;
        Material noise=Load(859,4),ime=Load(869,4);
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var map=new RenderTexture(N/4,N/4,0,RenderTextureFormat.Default,RenderTextureReadWrite.Linear);
        map.filterMode=FilterMode.Bilinear;
        map.wrapMode=TextureWrapMode.Repeat;
        noise.SetVector("_Period",Vector4.one*4);
        ime.SetTexture("_UnderwaterMask",Texture2D.whiteTexture);
        var input=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)input.SetPixel(x,y,new Color(x/64f,y/64f,0,1));
        input.Apply();
        var a=Linked(noise,ime,map,input,0,.2f);
        int motion=Changes(a,Linked(noise,ime,map,input,.375f,.2f));
        int repeat=Changes(a,Linked(noise,ime,map,input,0,.2f));
        var off=Linked(noise,ime,map,input,0,0);
        int offMotion=Changes(off,Linked(noise,ime,map,input,.375f,0));
        int response=Changes(a,off);
        Debug.Log("RAFT_CHAIN_RGB "+motion+" "+repeat+" "+offMotion+" "+response);
        return motion>0 && repeat==0 && offMotion==0 && response>0;
    }
    void Start()
    {
        try{Debug.Log(Test()?"RAFT_CHAIN_PASS vulkan linear":"RAFT_CHAIN_FAIL response");}
        catch(System.Exception){Debug.Log("RAFT_CHAIN_FAIL setup");}
    }
}
