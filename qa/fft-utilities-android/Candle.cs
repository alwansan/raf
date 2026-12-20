using UnityEngine;
using UnityEngine.Rendering;

// Isolate fullscreen passes; pass 5 needs the original water geometry.
public class Candle : MonoBehaviour
{
    const int N=64;
    Material mat;
    Texture2D reader;
    RenderTexture rt;
    Texture2D Make(bool pattern)
    {
        var tex=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        var data=new Color32[N*N];
        for(int i=0;i<data.Length;i++)
        {
            int x=i%N,y=i/N;
            if(pattern) data[i]=new Color32((byte)(x*3+y),(byte)(y*3+x),(byte)(x^y),192);
        }
        tex.SetPixels32(data);
        tex.Apply();
        return tex;
    }
    Color[] Draw(int pass,Texture a,Texture b)
    {
        mat.SetTexture("_SecondTex",b);
        mat.SetTexture("_HeightTex",a);
        mat.SetTexture("_DisplacementTex",b);
        mat.SetTexture("_Texture1",a);
        mat.SetTexture("_Texture2",b);
        RenderTexture.active=rt;
        GL.Clear(false,true,Color.clear);
        Graphics.Blit(a,rt,mat,pass);
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Delta(Color[] a,Color[] b)
    {
        int count=0;
        for(int i=0;i<a.Length;i++)
        {
            float d=((Vector4)(a[i]-b[i])).sqrMagnitude;
            if(float.IsNaN(d)||float.IsInfinity(d)) return -1;
            if(d>1e-10f) count++;
        }
        return count;
    }
    void Start()
    {
        var shader=Resources.Load<Shader>("Utilities");
        if(!shader || !shader.isSupported || SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
            QualitySettings.activeColorSpace!=ColorSpace.Linear || !SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat))
        { Debug.Log("RAFT_FFTUTIL_FAIL graphics"); return; }
        mat=new Material(shader);
        if(mat.passCount!=7) { Debug.Log("RAFT_FFTUTIL_FAIL topology"); return; }
        mat.SetVector("_Offset",new Vector4(1f/N,1f/N,2f/N,2f/N));
        mat.SetFloat("_MainTex_Texel_Size",1f/N);
        mat.SetFloat("_Intensity1",.7f);
        mat.SetFloat("_Intensity2",.3f);
        mat.SetFloat("_BlendFactor",.25f);
        mat.SetFloat("_HorizontalDisplacementScale",1);
        mat.SetFloat("_JacobianScale",1);
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var zero=Make(false);
        var pattern=Make(true);
        bool ok=true;
        foreach(int pass in new[]{0,1,2,3,4,6})
        {
            var baseline=Draw(pass,zero,zero);
            int first=Delta(baseline,Draw(pass,pattern,zero));
            int second=Delta(baseline,Draw(pass,zero,pattern));
            int both=Delta(baseline,Draw(pass,pattern,pattern));
            int restored=Delta(baseline,Draw(pass,zero,zero));
            Debug.Log("RAFT_FFTUTIL_RGB "+pass+" "+first+" "+second+" "+both+" "+restored);
            ok &= first>=0 && second>=0 && both>64 && restored==0;
            if(pass==3) ok &= first>64 && second==0;
            if(pass==0 || pass==6) ok &= first>64 && second>64;
        }
        Debug.Log(ok ? "RAFT_FFTUTIL_PASS vulkan linear" : "RAFT_FFTUTIL_FAIL response");
    }
}
