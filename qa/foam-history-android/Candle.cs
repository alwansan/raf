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
    RenderTexture other;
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
    Color[][] Sequence(int slot)
    {
        // Inject displacement once. Later frames sample only the preceding foam buffer.
        var frames=new Color[4][];
        frames[0]=Step(zero,rt,slot);
        frames[1]=Step(rt,other,-1);
        frames[2]=Step(other,rt,-1);
        frames[3]=Step(rt,other,-1);
        return frames;
    }
    void Start()
    {
        var shader=Resources.Load<Shader>("Foam");
        if(!shader || !shader.isSupported || SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
            QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_HISTORY_FAIL graphics"); return; }
        mat=new Material(shader);
        if(mat.passCount!=2) { Debug.Log("RAFT_HISTORY_FAIL topology"); return; }
        mat.SetVector("_SampleDir1",new Vector4(1,0,0,1));
        mat.SetVector("_FoamIntensity",Vector4.one);
        mat.SetFloat("_WaterTileSizeInvSRT",1);
        mat.SetVector("_FoamParameters",new Vector4(.7f,.5f,.8f,.95f));
        if(!SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBHalf) || !SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat))
        { Debug.Log("RAFT_HISTORY_FAIL format"); return; }
        rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        other=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        zero=Make(false);
        pattern=Make(true);
        var empty=Sequence(-1);
        bool ok=true;
        for(int slot=0;slot<=4;slot++)
        {
            var frames=Sequence(slot);
            var repeat=Sequence(slot);
            int[] delta=new int[4];
            int drift=0;
            for(int frame=0;frame<4;frame++)
            {
                delta[frame]=Delta(frames[frame],empty[frame]);
                int changed=Delta(frames[frame],repeat[frame]);
                drift+=Mathf.Abs(changed);
                ok &= delta[frame]>=0 && changed==0;
            }
            Debug.Log("RAFT_HISTORY_RGB "+slot+" "+delta[0]+" "+delta[1]+" "+delta[2]+" "+delta[3]+" "+drift);
            ok &= delta[0]>64 && delta[1]>0;
        }
        var reset=Sequence(-1);
        for(int i=0;i<4;i++) ok &= Delta(reset[i],empty[i])==0;
        Debug.Log(ok ? "RAFT_HISTORY_PASS vulkan linear" : "RAFT_HISTORY_FAIL response");
    }
}
