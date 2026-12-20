using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour
{
    static int Linear(byte c)
    {
        float v=c/255f;
        return Mathf.RoundToInt(255*(v<=.04045f?v/12.92f:Mathf.Pow((v+.055f)/1.055f,2.4f)));
    }
    void Start()
    {
        var array=Resources.Load<Texture2DArray>("Patterns");
        var shader=Resources.Load<Shader>("Sample");
        if(!array || !shader || !shader.isSupported || array.depth!=2 || array.mipmapCount!=11 ||
           SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_PATTERN_FAIL setup"); return; }
        var raw=Resources.Load<TextAsset>("Reference").bytes;
        var mat=new Material(shader);
        array.filterMode=FilterMode.Point;
        mat.SetTexture("_PatternArray",array);
        var lut=new int[256];
        for(int i=0;i<256;i++) lut[i]=Linear((byte)i);
        bool ok=true;
        int pos=0;
        for(int layer=0;layer<2;layer++)
        {
            int peak=0,failures=0;
            mat.SetFloat("_Layer",layer);
            for(int level=0;level<11;level++)
            {
                int w=1024>>level;
                var rt=RenderTexture.GetTemporary(w,w,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
                mat.SetFloat("_Level",level);
                Graphics.Blit(Texture2D.whiteTexture,rt,mat);
                RenderTexture.active=rt;
                var reader=new Texture2D(w,w,TextureFormat.RGBA32,false,true);
                reader.ReadPixels(new Rect(0,0,w,w),0,0);
                RenderTexture.active=null;
                RenderTexture.ReleaseTemporary(rt);
                foreach(var pixel in reader.GetPixels32())
                {
                    int err=Mathf.Max(Mathf.Abs(pixel.b-lut[raw[pos]]),Mathf.Abs(pixel.g-lut[raw[pos+1]]));
                    err=Mathf.Max(err,Mathf.Abs(pixel.r-lut[raw[pos+2]]));
                    err=Mathf.Max(err,Mathf.Abs(pixel.a-raw[pos+3]));
                    peak=Mathf.Max(peak,err);
                    if(err>4) failures++;
                    pos+=4;
                }
                Destroy(reader);
            }
            Debug.Log("RAFT_PATTERN_RGB "+array.format+" "+layer+" "+peak+" "+failures);
            ok &= failures==0;
        }
        Debug.Log(ok && pos==raw.Length ? "RAFT_PATTERN_PASS vulkan linear" : "RAFT_PATTERN_FAIL pixels");
    }
}
