using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour
{
    Material mat;
    Color32[] Draw(Texture tex,int mip,int w)
    {
        tex.filterMode=FilterMode.Point;
        mat.SetFloat("_Mip",mip);
        var rt=RenderTexture.GetTemporary(w,w,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        Graphics.Blit(tex,rt,mat);
        RenderTexture.active=rt;
        var reader=new Texture2D(w,w,TextureFormat.RGBA32,false,true);
        reader.ReadPixels(new Rect(0,0,w,w),0,0);
        RenderTexture.active=null;
        RenderTexture.ReleaseTemporary(rt);
        var pixels=reader.GetPixels32();
        Destroy(reader);
        return pixels;
    }
    void Start()
    {
        var mask=Resources.Load<Texture2D>("Wood");
        var shader=Resources.Load<Shader>("Sample");
        if(!mask || !shader || !shader.isSupported || mask.width!=1024 || mask.height!=1024 || mask.mipmapCount!=11 ||
           SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_MASK_FAIL setup"); return; }
        mat=new Material(shader);
        bool ok=true;
        for(int level=0;level<3;level++)
        {
            int w=1024>>level;
            var source=new Texture2D(w,w,TextureFormat.RGBA32,false,false);
            source.LoadRawTextureData(Resources.Load<TextAsset>("ref"+level).bytes);
            source.Apply(false,true);
            var a=Draw(mask,level,w);
            var b=Draw(source,0,w);
            var repeat=Draw(mask,level,w);
            long[] err=new long[4];
            int drift=0,amin=255,amax=0;
            for(int i=0;i<a.Length;i++)
            {
                for(int n=0;n<4;n++) err[n]+=Mathf.Abs(a[i][n]-b[i][n]);
                if(!a[i].Equals(repeat[i])) drift++;
                amin=Mathf.Min(amin,a[i].a);
                amax=Mathf.Max(amax,a[i].a);
            }
            for(int n=0;n<4;n++) err[n]=err[n]*1000/a.Length;
            Debug.Log("RAFT_MASK_RGB "+mask.format+" "+level+" "+err[0]+" "+err[1]+" "+err[2]+" "+err[3]+" "+amin+" "+amax+" "+drift);
            ok &= err[0]<1000 && err[1]<8000 && err[2]<8000 && err[3]<5000 && amax-amin>40 && drift==0;
            Destroy(source);
        }
        Debug.Log(ok ? "RAFT_MASK_PASS vulkan linear" : "RAFT_MASK_FAIL response");
    }
}
