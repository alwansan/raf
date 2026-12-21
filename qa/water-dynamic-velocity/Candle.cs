using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_DYNVEL_STAGE engine");}
    void Awake(){Report("RAFT_DYNVEL_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"dynvel.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D853");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        var cam=new GameObject("Overlay").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.orthographic=true;
        cam.aspect=1;cam.orthographicSize=1;cam.nearClipPlane=.1f;cam.farClipPlane=10;
        var output=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        cam.targetTexture=output;
        var quad=new Mesh();
        quad.vertices=new[]{new Vector3(-1,-1,0),new Vector3(-1,1,0),new Vector3(1,1,0),new Vector3(1,-1,0)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var background=new Color(-4,-4,-4,-4);
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<7;phase++){
            var current=Matrix4x4.identity;
            current.m10=.5f;
            current.m11=0;
            current.m12=1;
            current.m21=1;
            current.m22=0;
            current.m13=.25f;
            var delta=new Vector3(.125f,-.25f,.0625f);
            if(phase==1)delta=Vector3.zero;
            if(phase==2)delta=-delta;
            var previous=Matrix4x4.Translate(-delta)*current;
            float scale=phase==3?4:2;
            float water=phase==4?1:phase==5?-.5f:.25f;
            m.SetMatrix("_PreviousWorld",previous);
            m.SetMatrix("_CurrentWorld",current);
            m.SetFloat("_Data",scale);
            m.SetFloat("_WaterHeight",water);
            using(var cmd=new CommandBuffer()){
                cmd.ClearRenderTarget(true,true,background);
                cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*2),m,0,0);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,heightErrors=0,drift=0,covered=0;
            for(int i=0;i<pixels.Length;i++){
                float height=(i%N+.5f)/N-.25f;
                bool visible=height<=water+.02f;
                var expected=visible?new Color(delta.x*scale,delta.y*scale,delta.z*scale,height):background;
                Color d=pixels[i]-expected;
                if(!pixels[i].Equals(background))covered++;
                if(!(d.r*d.r+d.g*d.g+d.b*d.b<1e-6f))bad++;
                if(!(Mathf.Abs(d.a)<.001f))heightErrors++;
                if(phase==6&&!pixels[i].Equals(first[i]))drift++;
            }
            Report("RAFT_DYNVEL_RGB "+phase+" "+pixels.Length+" "+bad+" "+heightErrors+" "+drift);
            Report("RAFT_DYNVEL_STAGE covered "+phase+" "+covered);
            if(covered!=(phase==4?4096:phase==5?0:2112))errors++;
            errors+=bad+heightErrors+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_DYNVEL_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_DYNVEL_PASS vulkan linear":"RAFT_DYNVEL_FAIL response"); }
        catch(System.Exception e){Report("RAFT_DYNVEL_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
