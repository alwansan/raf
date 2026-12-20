using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=1024;
    Vector3 Source(byte x,byte y)
    {
        float u=x/127.5f-1,v=y/127.5f-1;
        return new Vector3(u,v,Mathf.Sqrt(Mathf.Max(0,1-u*u-v*v))).normalized;
    }
    void Start()
    {
        var map=Resources.Load<Texture2D>("Wood");
        var shader=Resources.Load<Shader>("ReadNormal");
        if(!map || !shader || !shader.isSupported || map.width!=N || map.height!=N || map.mipmapCount!=11 ||
           SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear ||
           !SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBHalf))
        { Debug.Log("RAFT_NORMAL_FAIL setup"); return; }
        var raw=Resources.Load<TextAsset>("reference").bytes;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var target=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        map.filterMode=FilterMode.Point;
        Graphics.Blit(map,target,new Material(shader));
        RenderTexture.active=target;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var pixels=reader.GetPixels();
        double ag=0,rg=0;
        int invalid=0,large=0;
        for(int i=0;i<pixels.Length;i++)
        {
            var p=pixels[i];
            var v=new Vector3(p.r,p.g,p.b);
            if(!(v.sqrMagnitude>.5f && v.sqrMagnitude<1.5f)) { invalid++; continue; }
            // texture2ddecoder returns BGRA; avoid sharing the PNG conversion path.
            float angle=Vector3.Angle(v,Source(raw[4*i+3],raw[4*i+1]));
            ag+=angle;
            rg+=Vector3.Angle(v,Source(raw[4*i+2],raw[4*i+1]));
            if(angle>10) large++;
        }
        int mean=(int)(ag*1000/pixels.Length), wrong=(int)(rg*1000/pixels.Length);
        Debug.Log("RAFT_NORMAL_RGB "+map.format+" "+map.mipmapCount+" "+mean+" "+wrong+" "+invalid+" "+large);
        Debug.Log(invalid==0 && mean<3000 && mean*5<wrong && large<N*N/100 ?
            "RAFT_NORMAL_PASS vulkan linear" : "RAFT_NORMAL_FAIL angular");
    }
}
