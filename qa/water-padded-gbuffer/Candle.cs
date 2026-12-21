using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"padded.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D2431");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        int errors=0;
        foreach(int width in new[]{63,64}){
            // WaterCamera uses pixelWidth+1, Default linear, point filtering.
            var padded=new RenderTexture(width+1,N,0,RenderTextureFormat.Default,RenderTextureReadWrite.Linear);
            padded.filterMode=FilterMode.Point;
            padded.wrapMode=TextureWrapMode.Clamp;
            var back=new RenderTexture(width,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            if(!padded.Create()||!back.Create()||padded.sRGB)return false;
            var reader=new Texture2D(width,N,TextureFormat.RGBAFloat,false,true);
            var original=new Color(32/255f,192/255f,128/255f,64/255f);
            var scene=Image(width,N,(x,y)=>original);
            m.SetTexture("_CameraGBufferTextureOriginal0",scene);
            m.SetTexture("_WaterlessDepthTexture",Image(width,N,(x,y)=>Color.white*.5f));
            m.SetTexture("_GlobalWaterLookupTex",Image(256,4,(x,y)=>
                new Color(y==3?(x%2==0?.25f:1f):.125f,.5f,0,1)));
            Color[] first=null;
            for(int phase=0;phase<3;phase++){
                int offset=phase==1?1:0;
                m.SetTexture("_CameraGBufferTexture0",Image(width,N,(x,y)=>
                    new Color(.875f,96/255f,160/255f,(((x+offset)%2)+.5f)/256)));
                m.SetTexture("_CameraDepthTexture",Image(width,N,(x,y)=>
                    Color.white*(.5f+((x+offset)%3-1)/8f)));
                using(var cmd=new CommandBuffer()){
                    cmd.Blit(scene,padded,m,0);
                    cmd.Blit(padded,back);
                    Graphics.ExecuteCommandBuffer(cmd);
                }
                RenderTexture.active=back;
                reader.ReadPixels(new Rect(0,0,width,N),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                if(phase==0)first=pixels;
                int bad=0,wet=0,changed=0,drift=0;
                for(int i=0;i<pixels.Length;i++){
                    int x=i%width;
                    bool water=(x+offset)%3==2;
                    if(water)wet++;
                    Color expected=water?new Color(((x+offset)%2==0?48:192)/255f,96/255f,160/255f,1):original;
                    Vector4 delta=pixels[i]-expected;
                    if(!(delta.sqrMagnitude<1e-6f))bad++;
                    if(!pixels[i].Equals(first[i])){
                        if(phase==1)changed++;
                        if(phase==2)drift++;
                    }
                }
                Report("RAFT_PADDED_RGB "+width+" "+phase+" "+wet+" "+changed+" "+bad+" "+drift);
                if(bad!=0||drift!=0||wet!=21*N||(phase==1&&changed!=42*N))errors++;
            }
            padded.Release();back.Release();
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_PADDED_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_PADDED_PASS vulkan linear":"RAFT_PADDED_FAIL response"); }
        catch(System.Exception e){Report("RAFT_PADDED_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
