using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"gbuf.txt"),msg+"\n"); }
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
        var rt=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        Color original=new Color(.125f,.75f,.5f,.25f);
        var scene=Image(N,N,(x,y)=>original);
        var water=Image(N,N,(x,y)=>new Color(.875f,.375f,.625f,((x%2)+.5f)/256f));
        m.SetTexture("_CameraGBufferTexture0",water);
        m.SetTexture("_CameraGBufferTextureOriginal0",scene);
        m.SetTexture("_WaterlessDepthTexture",Image(N,N,(x,y)=>Color.white*.5f));
        int errors=0;
        for(int phase=0;phase<3;phase++){
            int flip=phase==1?1:0;
            // Row 3 (v=0.875) holds the R/G ratio. Other rows are decoys.
            m.SetTexture("_GlobalWaterLookupTex",Image(256,4,(x,y)=>new Color(
                y==3?((x^flip)==0 ? .25f : 1f):.125f,.5f,0,1)));
            m.SetTexture("_CameraDepthTexture",Image(N,N,(x,y)=>Color.white*(.5f+((x/2+phase)%3-1)/8f)));
            Graphics.Blit(scene,rt,m,0);
            RenderTexture.active=rt;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            int[] bad=new int[3];
            for(int i=0;i<pixels.Length;i++){
                int x=i%N,route=(x/2+phase)%3;
                Color expected=route==2?new Color(((x%2)^flip)==0 ? .1875f : .75f,.375f,.625f,1):original;
                Vector4 delta=pixels[i]-expected;
                if(!(delta.sqrMagnitude<1e-6f))bad[route]++;
            }
            Report("RAFT_GBUF_RGB "+phase+" "+bad[0]+" "+bad[1]+" "+bad[2]);
            errors+=bad[0]+bad[1]+bad[2];
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_GBUF_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_GBUF_PASS vulkan linear":"RAFT_GBUF_FAIL response"); }
        catch(System.Exception e){Report("RAFT_GBUF_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
