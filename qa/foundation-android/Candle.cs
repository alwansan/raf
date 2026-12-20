using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour
{
    const int N=1024;
    Texture2D reader;
    RenderTexture target;
    Color32[] Draw(Texture tex)
    {
        tex.filterMode=FilterMode.Point;
        Graphics.Blit(tex,target);
        RenderTexture.active=target;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels32();
    }
    int Error(Color32[] a,Color32[] b)
    {
        long sum=0;
        for(int i=0;i<a.Length;i++)
            sum+=Mathf.Abs(a[i].r-b[i].r)+Mathf.Abs(a[i].g-b[i].g)+Mathf.Abs(a[i].b-b[i].b);
        return (int)(sum*1000/(3*a.Length));
    }
    void Start()
    {
        var wood=Resources.Load<Texture2D>("Wood");
        if(!wood || wood.width!=N || wood.height!=N || wood.mipmapCount!=11 ||
           SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
        { Debug.Log("RAFT_WOOD_FAIL setup"); return; }
        var raw=Resources.Load<TextAsset>("reference").bytes;
        var correct=new Texture2D(N,N,TextureFormat.RGBA32,false,false);
        var wrong=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        foreach(var t in new[]{correct,wrong}) { t.LoadRawTextureData(raw); t.Apply(false,true); }
        reader=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        target=new RenderTexture(N,N,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        var sample=Draw(wood);
        int matching=Error(sample,Draw(correct)),linear=Error(sample,Draw(wrong)),repeat=Error(sample,Draw(wood));
        Debug.Log("RAFT_WOOD_RGB "+wood.format+" "+wood.mipmapCount+" "+matching+" "+linear+" "+repeat);
        Debug.Log(matching<5000 && matching*4<linear && repeat==0 ? "RAFT_WOOD_PASS vulkan linear" : "RAFT_WOOD_FAIL response");
    }
}
