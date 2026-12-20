using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    Material depth, witness;
    Mesh quad;
    RenderTexture target;
    Texture2D pixels, low, high;
    Texture2D Constant(byte value)
    {
        var t=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
        var v=new Color32(value,value,value,255);
        t.SetPixels32(new[]{v,v,v,v});
        t.Apply();
        return t;
    }
    int Draw(int pass,bool first,bool second)
    {
        depth.SetTexture("_CameraDepthTexture",first?high:low);
        depth.SetTexture("_WaterDepthTexture",second?high:low);
        depth.SetTexture("_WaterlessDepthTexture",second?high:low);
        var cmd=new CommandBuffer();
        cmd.SetRenderTarget(target);
        cmd.ClearRenderTarget(true,true,Color.black);
        cmd.DrawMesh(quad,Matrix4x4.identity,depth,0,pass);
        if(pass>=3) cmd.DrawMesh(quad,Matrix4x4.identity,witness,0,0);
        Graphics.ExecuteCommandBuffer(cmd);
        cmd.Release();
        RenderTexture.active=target;
        pixels.ReadPixels(new Rect(0,0,32,32),0,0);
        RenderTexture.active=null;
        int sum=0;
        foreach(var c in pixels.GetPixels32()) sum+=c.r;
        return (sum+512)/1024;
    }
    void Start()
    {
        var d=Resources.Load<Shader>("Depth");
        var w=Resources.Load<Shader>("Witness");
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || !d || !w || !d.isSupported || !w.isSupported)
        { Debug.Log("RAFT_DEPTH_FAIL shader"); return; }
        depth=new Material(d);
        witness=new Material(w);
        Debug.Log("RAFT_DEPTH_RGB passes "+depth.passCount);
        if(depth.passCount!=6) { Debug.Log("RAFT_DEPTH_FAIL topology"); return; }
        low=Constant(51); high=Constant(204);
        target=new RenderTexture(32,32,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        target.Create();
        pixels=new Texture2D(32,32,TextureFormat.RGBA32,false,true);
        quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,1,.5f),new Vector3(1,1,.5f),new Vector3(1,-1,.5f)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        int[,] samples=new int[6,4];
        for(int pass=0;pass<6;pass++)
        {
            for(int caseId=0;caseId<4;caseId++)
                samples[pass,caseId]=Draw(pass,(caseId&1)!=0,(caseId&2)!=0);
            Debug.Log("RAFT_DEPTH_RGB "+pass+" "+samples[pass,0]+" "+samples[pass,1]+" "+samples[pass,2]+" "+samples[pass,3]);
        }
        bool ok=samples[3,0]!=samples[3,1];
        for(int pass=0;pass<3;pass++)
        {
            for(int n=0;n<4;n++)
            {
                int color=samples[pass,n], test=samples[pass+3,n];
                ok &= color==51 || color==204;
                ok &= test==0 || test==255;
                ok &= test==(color==51?samples[3,0]:samples[3,1]);
                if(pass==0) ok &= color==((n&1)==0?51:204);
            }
            if(pass>0)
                ok &= (samples[pass,0]!=samples[pass,1] || samples[pass,2]!=samples[pass,3]) &&
                      (samples[pass,0]!=samples[pass,2] || samples[pass,1]!=samples[pass,3]);
        }
        Debug.Log(ok ? "RAFT_DEPTH_PASS vulkan linear" : "RAFT_DEPTH_FAIL response");
    }
}
