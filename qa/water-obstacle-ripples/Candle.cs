using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_OBSWAVE_STAGE engine");}
    void Awake(){Report("RAFT_OBSWAVE_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"obswave.txt"),msg+"\n"); }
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
    Camera cam;
    RenderTexture rt;
    Texture2D reader;
    GameObject Box(float x,float top,float width,int layer){
        var obj=GameObject.CreatePrimitive(PrimitiveType.Cube);
        obj.layer=layer;
        obj.transform.localScale=new Vector3(width,1,4);
        obj.transform.position=new Vector3(x,top-.5f,0);
        return obj;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var shader=Resources.Load<Shader>("D897");
        if(!shader || !shader.isSupported)return false;
        rt=new RenderTexture(N,N,24,RenderTextureFormat.RHalf,RenderTextureReadWrite.Linear);
        rt.filterMode=FilterMode.Point;
        if(!rt.Create() || rt.format!=RenderTextureFormat.RHalf || rt.depth<24)return false;
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        cam=new GameObject("Height").AddComponent<Camera>();
        cam.enabled=false;
        cam.orthographic=true;
        cam.orthographicSize=4;
        cam.aspect=1;
        cam.transform.position=new Vector3(0,40,0);
        cam.transform.rotation=Quaternion.Euler(90,0,0);
        cam.nearClipPlane=0;
        cam.farClipPlane=80;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=Color.clear;
        cam.cullingMask=1<<8;
        cam.targetTexture=rt;
        cam.SetReplacementShader(shader,"");
        Box(-1,-2.25f,4,8);
        var moving=Box(1,3.5f,4,8);
        Box(0,12,8,9);
        var source=Resources.Load<Shader>("D884");
        if(!source||!source.isSupported)return false;
        var m=new Material(source);
        if(m.passCount!=1)return false;
        var wave=new RenderTexture(N,N,0,RenderTextureFormat.RHalf,RenderTextureReadWrite.Linear);
        if(!wave.Create()||wave.format!=RenderTextureFormat.RHalf)return false;
        m.SetTexture("MatrixT1",Image(N,N,(x,y)=>Color.white*.375f));
        m.SetTexture("MatrixT2",Image(N,N,(x,y)=>Color.white*.125f));
        m.SetTexture("Depth",Image(N,N,(x,y)=>Color.clear));
        m.SetTexture("StaticDepth",rt);
        m.SetFloat("Gain",0);
        m.SetFloat("HeightGain",0);
        m.SetFloat("HeightOffset",0);
        m.SetFloat("Propagation",.5f);
        m.SetFloat("Damping",0);
        float[] levels={1,3.5f,4,-3,-6,-1,1};
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<levels.Length;phase++){
            float top=phase==4||phase==5?-5.5f:3.5f;
            moving.transform.position=new Vector3(1,top-.5f,0);
            cam.Render();
            RenderTexture.active=rt;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var heights=reader.GetPixels();
            m.SetFloat("_WaterHeight",levels[phase]);
            Graphics.Blit(null,wave,m,0);
            RenderTexture.active=wave;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,wrongHeight=0,drift=0,blocked=0,rim=0;
            for(int i=0;i<N*N;i++){
                int x=i%N,y=i/N;
                bool inside=x>=8&&x<56&&y>=16&&y<48;
                float h=!inside?0:x<24?-2.25f:x<40?Mathf.Max(-2.25f,top):top;
                if(heights[i].r!=h)wrongHeight++;
                bool solid=inside&&h>levels[phase];
                bool edge=solid&&(x==8||x==55||y==16||y==47);
                float expected=solid?(edge?.375f:0):.625f;
                if(pixels[i].r!=expected)bad++;
                if(pixels[i].r==0)blocked++;
                if(pixels[i].r==.375f)rim++;
                if(phase==6&&pixels[i].r!=first[i].r)drift++;
            }
            Report("RAFT_OBSWAVE_STAGE obstacle "+phase+" "+blocked+" "+rim);
            Report("RAFT_OBSWAVE_RGB "+phase+" "+(2*N*N)+" "+wrongHeight+" "+bad+" "+drift);
            errors+=wrongHeight+bad+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_OBSWAVE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_OBSWAVE_PASS vulkan linear":"RAFT_OBSWAVE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_OBSWAVE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
