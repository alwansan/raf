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
        Debug.Log("RAFT_OPTICS_RGB "+id+" "+m.passCount);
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
    bool Reflection(Texture2D image)
    {
        var m=Load(2450,1);
        var pixels=Draw(m,0,image);
        int bad=0,inside=0,outside=0;
        for(int y=0;y<N;y++)for(int x=0;x<N;x++) {
            float u=(x+.5f)/N-.5f,v=(y+.5f)/N-.5f;
            // Source DXBC: subtract 0.5, dot2, sqrt, double, 1-r*r, max(0,...).
            float a=Mathf.Max(0,1-4*(u*u+v*v));
            Color p=pixels[y*N+x];
            Color expected=image.GetPixel(x,y);expected.a=a;
            float err=((Vector4)(p-expected)).sqrMagnitude;
            if(!(err<.000004f))bad++;
            if(a>0)inside++;else outside++;
        }
        Debug.Log("RAFT_OPTICS_RGB 2450 "+bad+" "+inside+" "+outside);
        return bad==0 && inside>0 && outside>0;
    }
    bool Blur(Texture2D image)
    {
        var m=Load(2425,1);
        m.SetTexture("_UnderwaterMask",Texture2D.whiteTexture);
        var tmp=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        tmp.filterMode=FilterMode.Bilinear;
        m.SetVector("_Offset",Vector4.zero);
        var a=Draw(m,0,image);
        m.SetVector("_Offset",new Vector4(2f/N,0,0,0));
        Graphics.Blit(image,tmp,m,0);
        m.SetVector("_Offset",Vector4.zero);
        var horizontal=Draw(m,0,tmp);
        m.SetVector("_Offset",new Vector4(0,2f/N,0,0));
        var both=Draw(m,0,tmp);
        m.SetVector("_Offset",Vector4.zero);
        int x=Changes(a,horizontal),y=Changes(horizontal,both),drift=Changes(a,Draw(m,0,image));
        Debug.Log("RAFT_OPTICS_RGB 2425 "+x+" "+y+" "+drift);
        return x>0 && y>0 && drift==0;
    }
    bool Test()
    {
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
           QualitySettings.activeColorSpace!=ColorSpace.Linear) return false;
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var image=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        image.filterMode=FilterMode.Point;
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)
            image.SetPixel(x,y,new Color((x/4)%2,(y/4)%2,.375f,.25f));
        image.Apply();
        return Reflection(image) & Blur(image);
    }
    void Start()
    {
        try{Debug.Log(Test()?"RAFT_OPTICS_PASS vulkan linear":"RAFT_OPTICS_FAIL response");}
        catch(System.Exception){Debug.Log("RAFT_OPTICS_FAIL setup");}
    }
}
