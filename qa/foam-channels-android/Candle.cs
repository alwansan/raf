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
    
    Texture2D zero,pattern;
    Color[] Step(Texture history,RenderTexture output,int slot)
    {
        for(int i=0;i<4;i++)
            mat.SetTexture("_DisplacementMap"+i,i==slot || slot==4 ? pattern : zero);
        Graphics.Blit(history,output,mat,0);
        RenderTexture.active=output;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Delta(Color[] a,Color[] b)
    {
        int changes=0;
        for(int i=0;i<a.Length;i++)
        {
            float d=((Vector4)(a[i]-b[i])).sqrMagnitude;
            if(float.IsNaN(d)||float.IsInfinity(d)) return -1;
            if(d>1e-10f) changes++;
        }
        return changes;
    }
    int ChannelMask(Color[] a,Color[] b)
    {
        int mask=0;
        for(int i=0;i<a.Length;i++)
            for(int ch=0;ch<4;ch++)
                if(Mathf.Abs(a[i][ch]-b[i][ch])>1e-5f) mask |= 1<<ch;
        return mask;
    }
    void Start()
    {
        var shader=Resources.Load<Shader>("Foam");
        if(!shader || !shader.isSupported || SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
            QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_CHANNEL_FAIL graphics"); return; }
        mat=new Material(shader);
        if(mat.passCount!=2) { Debug.Log("RAFT_CHANNEL_FAIL topology"); return; }
        mat.SetVector("_SampleDir1",new Vector4(1,0,0,1));
        mat.SetVector("_FoamIntensity",Vector4.one);
        mat.SetFloat("_WaterTileSizeInvSRT",1);
        mat.SetVector("_FoamParameters",new Vector4(.7f,.5f,.8f,.95f));
        if(!SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBHalf) || !SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat))
        { Debug.Log("RAFT_CHANNEL_FAIL format"); return; }
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        zero=Make(false);
        pattern=Make(true);
        bool ok=true;
        for(int profile=0;profile<2;profile++)
        {
            // First use the known sensitivity control, then the original default
            // RaftWaterProfile scalar inputs at this fixture's resolution.
            if(profile==1)
                mat.SetVector("_FoamParameters",new Vector4(19.92f*.6f,11.4f*N/2048f*.5f,0,.354f));
            int union=0;
            for(int slot=0;slot<4;slot++)
            {
                mat.SetVector("_FoamIntensity",Vector4.one);
                var empty=Step(zero,rt,-1);
                var full=Step(zero,rt,slot);
                int mask=ChannelMask(empty,full);
                union |= mask;
                int affected=0;
                for(int ch=0;ch<4;ch++)
                {
                    Vector4 intensity=Vector4.one;
                    intensity[ch]=0;
                    mat.SetVector("_FoamIntensity",intensity);
                    var muted=Step(zero,rt,slot);
                    int delta=Delta(full,muted);
                    if(delta>0) affected |= 1<<ch;
                    ok &= delta>=0;
                }
                mat.SetVector("_FoamIntensity",Vector4.one);
                int drift=Delta(full,Step(zero,rt,slot));
                Debug.Log("RAFT_CHANNEL_RGB "+profile+" "+slot+" "+mask+" "+affected+" "+drift);
                ok &= mask==(1<<slot) && affected==(1<<slot) && drift==0 && Delta(empty,full)>0;
            }
            ok &= union==15;
        }
        Debug.Log(ok ? "RAFT_CHANNEL_PASS vulkan linear" : "RAFT_CHANNEL_FAIL response");
    }
}
