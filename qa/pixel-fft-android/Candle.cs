using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=64;
    Texture2D Make(Color color)
    {
        var t=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        Color[] p=new Color[N*N];
        for(int i=0;i<p.Length;i++) p[i]=color;
        t.SetPixels(p); t.filterMode=FilterMode.Point; t.Apply(false,true);
        return t;
    }
    Material mat;
    RenderTexture rt;
    Texture2D reader;
    Color[] Draw(int pass,Texture tex)
    {
        Graphics.Blit(tex,rt,mat,pass);
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Changes(Color[] a,Color[] b)
    {
        int n=0;
        for(int i=0;i<a.Length;i++)
        {
            float d=((Vector4)(a[i]-b[i])).sqrMagnitude;
            if(float.IsNaN(d)||float.IsInfinity(d)) return -1;
            if(d>1e-9f) n++;
        }
        return n;
    }
    void Start()
    {
        var shader=Resources.Load<Shader>("BaseFFT");
        if(!shader || !shader.isSupported || SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
           QualitySettings.activeColorSpace!=ColorSpace.Linear) { Debug.Log("RAFT_PIXELFFT_FAIL setup");return; }
        mat=new Material(shader);
        if(mat.passCount!=6) { Debug.Log("RAFT_PIXELFFT_FAIL topology");return; }
        var zero=Make(Color.clear);
        var signal=Make(new Color(.125f,.25f,.375f,.5f));
        var table=Make(new Color(.25f,.75f,.5f,.125f));
        mat.SetTexture("_ButterflyTex",table);
        mat.SetFloat("_ButterflyPass",.0625f);
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        bool ok=true;
        for(int i=0;i<6;i++)
        {
            var a=Draw(i,zero);
            int changed=Changes(a,Draw(i,signal)),restored=Changes(a,Draw(i,zero));
            Debug.Log("RAFT_PIXELFFT_RGB "+i+" "+changed+" "+restored);
            ok &= changed==N*N && restored==0;
        }
        Debug.Log(ok?"RAFT_PIXELFFT_PASS vulkan linear":"RAFT_PIXELFFT_FAIL response");
    }
}
