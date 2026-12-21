using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"handoff.txt"),msg+"\n"); }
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
        Report("RAFT_HANDOFF_STAGE passes "+m.passCount);
        if(m.passCount!=6)return false;
        var triangle=new Mesh();
        triangle.vertices=new[]{new Vector3(-1,-1,.5f),new Vector3(-1,3,.5f),new Vector3(3,-1,.5f)};
        triangle.uv=new[]{new Vector2(0,1),new Vector2(0,-1),new Vector2(2,1)};
        triangle.triangles=new[]{0,1,2};
        int camera=Shader.PropertyToID("_CameraDepthTexture");
        int water=Shader.PropertyToID("_WaterDepthTexture");
        int errors=0;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        for(int route=0;route<2;route++){
            var surfaces=new RenderTexture[4];
            for(int k=0;k<4;k++){
                bool z=k<2 && route==1;
                var format=z?RenderTextureFormat.Depth:RenderTextureFormat.RFloat;
                var rt=new RenderTexture(N,N,z?32:0,format,RenderTextureReadWrite.Linear);
                rt.filterMode=FilterMode.Point;
                if(!rt.Create()||rt.format!=format)return false;
                surfaces[k]=rt;
            }
            var first=new Color[2][];
            for(int phase=0;phase<3;phase++){
                int offset=phase==1?1:0;
                System.Func<int,float> scene=x=>((x+offset)%4+1)/8f;
                System.Func<int,float> waves=x=>((x+offset)%4==0?0:(x+offset)%4==1?2:(x+offset)%4==2?6:5)/8f;
                var original=Image(N,N,(x,y)=>Color.white*scene(x));
                var wave=Image(N,N,(x,y)=>Color.white*waves(x));
                using(var cmd=new CommandBuffer()){
                    cmd.SetGlobalTexture(camera,new RenderTargetIdentifier(original));
                    cmd.SetGlobalTexture(water,new RenderTargetIdentifier(wave));
                    // DepthModule.Process preserves scene depth, then combines water.
                    for(int k=0;k<2;k++){
                        cmd.SetRenderTarget(surfaces[k]);
                        cmd.ClearRenderTarget(route==1,route==0,Color.clear);
                        cmd.DrawMesh(triangle,Matrix4x4.identity,m,0,route*3+k);
                    }
                    // Read the rebound global first and then the independent snapshot.
                    for(int k=0;k<2;k++){
                        cmd.SetGlobalTexture(camera,new RenderTargetIdentifier(surfaces[1-k]));
                        cmd.SetRenderTarget(surfaces[2+k]);
                        cmd.ClearRenderTarget(false,true,Color.clear);
                        cmd.DrawMesh(triangle,Matrix4x4.identity,copy,0,0);
                    }
                    cmd.SetGlobalTexture(camera,new RenderTargetIdentifier(original));
                    Graphics.ExecuteCommandBuffer(cmd);
                }
                for(int k=0;k<2;k++){
                    RenderTexture.active=surfaces[2+k];
                    reader.ReadPixels(new Rect(0,0,N,N),0,0);
                    RenderTexture.active=null;
                    var pixels=reader.GetPixels();
                    if(phase==0)first[k]=pixels;
                    int bad=0,changed=0,nearer=0;
                    for(int i=0;i<N*N;i++){
                        int x=i%N;
                        float expected=k==0?Mathf.Max(scene(x),waves(x)):scene(x);
                        if(!(Mathf.Abs(pixels[i].r-expected)<.00001f))bad++;
                        if(pixels[i].r!=first[k][i].r)changed++;
                        if(pixels[i].r>scene(x)+.00001f)nearer++;
                    }
                    Report("RAFT_HANDOFF_RGB "+route+" "+phase+" "+k+" "+nearer+" "+changed+" "+bad);
                    if(bad!=0||nearer!=(k==0?N*N/2:0)||changed!=(phase==1?N*N:0))errors++;
                }
            }
            foreach(var rt in surfaces)rt.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_HANDOFF_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_HANDOFF_PASS vulkan linear":"RAFT_HANDOFF_FAIL response"); }
        catch(System.Exception e){Report("RAFT_HANDOFF_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
