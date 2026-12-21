using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"scatter.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D869");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        var cam=new GameObject("ScatterProbe").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.nearClipPlane=.25f;cam.farClipPlane=64;
        cam.targetTexture=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        cam.transform.position=new Vector3(0,-2,0);
        cam.aspect=1;
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        var scene=new Color(.75f,.375f,.125f,1);
        var image=Image(N,N,(x,y)=>scene);
        var split=Image(N,N,(x,y)=>x<N/2?Color.black:Color.white);
        m.EnableKeyword("_WAVES_FFT");
        m.SetColor("_Color",new Color(.125f,.375f,.625f,1));
        m.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        m.SetVector("_LocalMapsCoords",new Vector4(.5f,.5f,.01f,.01f));
        m.SetTexture("_TotalDisplacementMap",Image(2,2,(x,y)=>Color.clear));
        m.SetTexture("_SubsurfaceScattering",Texture2D.whiteTexture);
        m.SetTexture("_UnderwaterAbsorptionGradient",Image(256,1,(x,y)=>new Color(.25f,.5f,.75f,1)));
        m.SetFloat("_UnderwaterLightFadeScale",.25f);
        m.SetMatrix("UNITY_MATRIX_VP_INVERSE",(cam.projectionMatrix*cam.worldToCameraMatrix).inverse);
        System.Func<float,float> raw=d=>(1f/d-1f/64)/(4f-1f/64);
        var near=Image(N,N,(x,y)=>Color.white*raw(1));
        var far=Image(N,N,(x,y)=>Color.white*raw(8));
        var frames=new Color[5][];
        for(int phase=0;phase<5;phase++){
            m.SetTexture("_UnderwaterMask",phase==0?Texture2D.blackTexture:phase==1?Texture2D.whiteTexture:split);
            m.SetTexture("_CameraDepthTexture",phase==3?far:near);
            using(var cmd=new CommandBuffer()){
                cmd.Blit(image,output,m,1);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            frames[phase]=reader.GetPixels();
        }
        int bad=0,wet=0,depth=0,drift=0;
        for(int i=0;i<N*N;i++){
            bool dry=i%N<N/2;
            Color masked=frames[2][i];
            Vector4 diff=masked-frames[3][i],effect=masked-scene;
            if(!(diff.sqrMagnitude<1e8f && effect.sqrMagnitude<1e8f))bad++;
            if(!frames[0][i].Equals(scene)||!masked.Equals(dry?scene:frames[1][i]))bad++;
            if(dry && !frames[3][i].Equals(scene))bad++;
            if(!dry && effect.sqrMagnitude>1e-6f)wet++;
            if(!dry && diff.sqrMagnitude>1e-6f)depth++;
            if(!masked.Equals(frames[4][i]))drift++;
        }
        Report("RAFT_SCATTER_RGB "+wet+" "+depth+" "+bad+" "+drift);
        return wet>0 && depth>0 && bad==0 && drift==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_SCATTER_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_SCATTER_PASS vulkan linear":"RAFT_SCATTER_FAIL response"); }
        catch(System.Exception e){Report("RAFT_SCATTER_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
