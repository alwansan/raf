using UnityEngine;
using UnityEngine.Rendering;

// Pass 5 consumes POSITION.xz and samples displacement in the vertex stage.
// Synthetic quad spans exactly 32 pixels. One quarter clip unit is 8 pixels.
public class Candle : MonoBehaviour
{
    Mesh mesh;
    Material mat;
    Texture2D readback;
    RenderTexture target;
    const int N=64;
    bool Draw(int mask,float scale,float x,float z,float height)
    {
        var tex=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        Color v=new Color(x,height,z,1);
        tex.SetPixels(new[]{v,v,v,v});
        tex.Apply();
        mat.SetTexture("_MainTex",tex);
        mat.SetInt("_ColorMask",mask);
        mat.SetFloat("_WorldToPixelSpace",scale);
        var cmd=new CommandBuffer();
        cmd.SetRenderTarget(target);
        cmd.ClearRenderTarget(false,true,Color.clear);
        cmd.DrawMesh(mesh,Matrix4x4.identity,mat,0,5);
        Graphics.ExecuteCommandBuffer(cmd);
        cmd.Release();
        RenderTexture.active=target;
        readback.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var pixels=readback.GetPixels32();
        int errors=0,lit=0,minX=N,minY=N;
        int left=16+Mathf.RoundToInt(x*scale*32);
        int bottom=16-Mathf.RoundToInt(z*scale*32);
        for(int i=0;i<pixels.Length;i++)
        {
            int u=i%N,w=i/N;
            var pixel=pixels[i];
            if((pixel.r|pixel.g|pixel.b|pixel.a)!=0)
            {
                lit++;
                minX=Mathf.Min(minX,u);
                minY=Mathf.Min(minY,w);
            }
            bool inside=u>=left && u<left+32 && w>=bottom && w<bottom+32;
            for(int channel=0;channel<4;channel++)
            {
                float expected=inside && (mask & (8>>channel))!=0 ? height*255 : 0;
                if(Mathf.Abs(pixel[channel]-expected)>1) errors++;
            }
        }
        Debug.Log("RAFT_FFTMESH_RGB "+mask+" "+lit+" "+minX+" "+minY+" "+errors);
        Destroy(tex);
        return errors==0;
    }
    void Start()
    {
        var shader=Resources.Load<Shader>("Utilities");
        if(!shader || !shader.isSupported || SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
            QualitySettings.activeColorSpace!=ColorSpace.Linear || !SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat))
        { Debug.Log("RAFT_FFTMESH_FAIL graphics"); return; }
        mat=new Material(shader);
        if(mat.passCount!=7 || !mat.HasProperty("_ColorMask"))
        { Debug.Log("RAFT_FFTMESH_FAIL topology"); return; }
        target=new RenderTexture(N,N,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        target.Create();
        readback=new Texture2D(N,N,TextureFormat.RGBA32,false,true);
        mesh=new Mesh();
        const float f=1f/3;
        mesh.vertices=new[]{new Vector3(-f,0,-f),new Vector3(-f,0,f),new Vector3(f,0,f),new Vector3(f,0,-f)};
        mesh.triangles=new[]{0,1,2,0,2,3};
        bool ok=Draw(15,0,.25f,0,.5f);
        ok &= Draw(8,1,.25f,0,.75f);
        ok &= Draw(4,1,-.25f,0,.25f);
        ok &= Draw(2,1,0,.25f,.5f);
        ok &= Draw(1,1,0,-.25f,.5f);
        ok &= Draw(0,1,.25f,0,.75f);
        ok &= Draw(15,0,.25f,0,.5f);
        Debug.Log(ok ? "RAFT_FFTMESH_PASS vulkan linear" : "RAFT_FFTMESH_FAIL response");
    }
}
