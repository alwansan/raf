using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"zmerge.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Texture2D Image(int width,int height,System.Func<int,int,Color> sample){
        var tex=new Texture2D(width,height,TextureFormat.RGBAFloat,false,true);
        tex.filterMode=FilterMode.Point;
        tex.wrapMode=TextureWrapMode.Clamp;
        for(int y=0;y<height;y++)for(int x=0;x<width;x++)tex.SetPixel(x,y,sample(x,y));
        tex.Apply(false,true);
        return tex;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear || !SystemInfo.usesReversedZBuffer)return false;
        Shader shader=Resources.Load<Shader>("D2407");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        var copy=new Material(shader);
        Report("RAFT_ZMERGE_STAGE passes "+m.passCount);
        if(m.passCount!=6)return false;
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,1,.5f),new Vector3(1,1,.5f),new Vector3(1,-1,.5f)};
        quad.uv=new[]{Vector2.up,Vector2.zero,Vector2.right,Vector2.one};
        quad.triangles=new[]{0,1,2,0,2,3};
        int errors=0;
        foreach(int width in new[]{63,64}){
            var color=new RenderTexture(width+1,N,0,RenderTextureFormat.RFloat,RenderTextureReadWrite.Linear);
            var depth=new RenderTexture(width+1,N,32,RenderTextureFormat.Depth,RenderTextureReadWrite.Linear);
            var back=new RenderTexture(width,N,0,RenderTextureFormat.RFloat,RenderTextureReadWrite.Linear);
            color.filterMode=depth.filterMode=FilterMode.Point;
            color.wrapMode=depth.wrapMode=TextureWrapMode.Clamp;
            if(!color.Create()||!depth.Create()||!back.Create()||color.format!=RenderTextureFormat.RFloat)return false;
            var reader=new Texture2D(width,N,TextureFormat.RGBAFloat,false,true);
            var first=new Color[2][];
            for(int phase=0;phase<3;phase++){
                int offset=phase==1?1:0;
                System.Func<int,float> a=x=>(1+(x+offset)%7)/8f;
                System.Func<int,float> b=x=>(7-(x+offset)%7)/8f;
                m.SetTexture("_CameraDepthTexture",Image(width,N,(x,y)=>Color.white*a(x)));
                m.SetTexture("_WaterlessDepthTexture",Image(width,N,(x,y)=>Color.white*b(x)));
                for(int route=0;route<2;route++){
                    var target=route==0?color:depth;
                    copy.SetTexture("_CameraDepthTexture",target);
                    using(var cmd=new CommandBuffer()){
                        cmd.SetRenderTarget(target);
                        cmd.ClearRenderTarget(route==1,route==0,Color.clear);
                        cmd.DrawMesh(quad,Matrix4x4.identity,m,0,route==0?2:5);
                        cmd.SetRenderTarget(back);
                        cmd.ClearRenderTarget(false,true,Color.clear);
                        cmd.DrawMesh(quad,Matrix4x4.identity,copy,0,0);
                        Graphics.ExecuteCommandBuffer(cmd);
                    }
                    RenderTexture.active=back;
                    reader.ReadPixels(new Rect(0,0,width,N),0,0);
                    RenderTexture.active=null;
                    var pixels=reader.GetPixels();
                    if(phase==0)first[route]=pixels;
                    int bad=0,drift=0,changed=0;
                    for(int i=0;i<pixels.Length;i++){
                        int x=i%width;
                        if(!(Mathf.Abs(pixels[i].r-Mathf.Max(a(x),b(x)))<.00001f))bad++;
                        if(pixels[i].r!=first[route][i].r)changed++;
                    }
                    if(phase==2)drift=changed;
                    Report("RAFT_ZMERGE_RGB "+width+" "+phase+" "+route+" "+pixels.Length+" "+changed+" "+bad+" "+drift);
                    if(bad!=0||drift!=0||(phase==1&&changed==0))errors++;
                }
            }
            color.Release();depth.Release();back.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_ZMERGE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_ZMERGE_PASS vulkan linear":"RAFT_ZMERGE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_ZMERGE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
