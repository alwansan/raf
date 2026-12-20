using UnityEngine;
using UnityEngine.Rendering;

// Deterministic synthetic texture inputs; no modification to the player or weather.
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
            byte v=(byte)(pattern ? (((i%N)/4+(i/N)/4)%2==0 ? 24 : 208) : 0);
            data[i]=new Color32(v,v,v,v);
        }
        tex.SetPixels32(data);
        tex.Apply();
        return tex;
    }
    Color32[] Draw(int pass,Texture src,Texture displacement)
    {
        for(int n=0;n<4;n++) mat.SetTexture("_DisplacementMap"+n,displacement);
        Graphics.Blit(src,rt,mat,pass);
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels32();
    }
    int Delta(Color32[] a,Color32[] b)
    {
        int count=0;
        for(int i=0;i<a.Length;i++)
            if(a[i].r!=b[i].r || a[i].g!=b[i].g || a[i].b!=b[i].b || a[i].a!=b[i].a) count++;
        return count;
    }
    void Start()
    {
        var shader=Resources.Load<Shader>("Foam");
        if(!shader || !shader.isSupported || SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
            QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_FOAM_FAIL graphics"); return; }
        mat=new Material(shader);
        if(mat.passCount!=2) { Debug.Log("RAFT_FOAM_FAIL topology"); return; }
        mat.SetVector("_SampleDir1",new Vector4(1,0,0,1));
        mat.SetVector("_FoamIntensity",Vector4.one);
        mat.SetFloat("_WaterTileSizeInvSRT",1);
        mat.SetVector("_FoamParameters",new Vector4(.7f,.5f,.8f,.95f));
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        var zero=Make(false);
        var pattern=Make(true);
        bool ok=true;
        for(int pass=0;pass<2;pass++)
        {
            var baseline=Draw(pass,zero,zero);
            int main=Delta(baseline,Draw(pass,pattern,zero));
            int maps=Delta(baseline,Draw(pass,zero,pattern));
            int both=Delta(baseline,Draw(pass,pattern,pattern));
            int restored=Delta(baseline,Draw(pass,zero,zero));
            Debug.Log("RAFT_FOAM_RGB "+pass+" "+main+" "+maps+" "+both+" "+restored);
            ok &= main>64 && both>64 && restored==0 && (pass==0 ? maps>64 : maps==0);
        }
        Debug.Log(ok ? "RAFT_FOAM_PASS vulkan linear" : "RAFT_FOAM_FAIL response");
    }
}
