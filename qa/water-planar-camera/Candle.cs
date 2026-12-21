using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_PLANAR_STAGE engine");}
    void Awake(){Report("RAFT_PLANAR_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"planar.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    GameObject Marker(Shader s,float x,float y,Color tint){
        var go=GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.layer=8;
        go.transform.position=new Vector3(x,y,0);
        go.transform.localScale=new Vector3(1,.25f,1);
        var mat=new Material(s);
        mat.SetVector("_Tint",tint);
        go.GetComponent<Renderer>().sharedMaterial=mat;
        return go;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear||!SystemInfo.usesReversedZBuffer)return false;
        var utility=Resources.Load<Shader>("D2450");
        var marker=Resources.Load<Shader>("Marker");
        if(!utility||!marker||!utility.isSupported||!marker.isSupported)return false;
        var mat=new Material(utility);
        if(mat.passCount!=1)return false;
        var camera=new GameObject("WaterMirror").AddComponent<Camera>();
        camera.enabled=false;camera.orthographic=true;camera.orthographicSize=2;
        camera.aspect=1;camera.nearClipPlane=.1f;camera.farClipPlane=16;
        camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
        camera.cullingMask=1<<8;camera.allowMSAA=false;camera.useOcclusionCulling=false;
        camera.transform.position=new Vector3(0,4,0);
        camera.transform.rotation=Quaternion.Euler(90,0,0);
        var source=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        camera.targetTexture=source;
        var view=camera.worldToCameraMatrix;
        var projection=camera.projectionMatrix;
        var red=Marker(marker,-1,1,Color.red);
        Marker(marker,1,-1,Color.green);
        Marker(marker,0,1,Color.blue).layer=9;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<6;phase++){
            bool mirror=phase!=0&&phase!=5;
            float plane=(phase==2?-2:phase==3?2:0)+.07f;
            red.transform.position=new Vector3(phase==4?0:-1,1,0);
            camera.projectionMatrix=projection;
            camera.worldToCameraMatrix=view;
            if(mirror){
                var reflection=Matrix4x4.identity;
                reflection.m11=-1;reflection.m13=2*plane;
                var reflected=view*reflection;
                camera.worldToCameraMatrix=reflected;
                var point=reflected.MultiplyPoint(Vector3.up*plane);
                var normal=reflected.MultiplyVector(Vector3.up).normalized;
                camera.projectionMatrix=camera.CalculateObliqueMatrix(new Vector4(normal.x,normal.y,normal.z,-Vector3.Dot(point,normal)));
            }
            bool old=GL.invertCulling;
            try{GL.invertCulling=mirror;camera.Render();}
            finally{GL.invertCulling=old;}
            Graphics.Blit(source,output,mat,0);
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,alpha=0,drift=0,r=0,g=0;
            for(int i=0;i<pixels.Length;i++){
                int x=i%N,y=i/N;
                bool band=y>=24&&y<40;
                int left=phase==4?24:8;
                bool showRed=band&&x>=left&&x<left+16&&phase!=3;
                bool showGreen=band&&x>=40&&x<56&&(!mirror||phase==2);
                Color a=pixels[i];
                if(a.r>.5f)r++;
                if(a.g>.5f)g++;
                if(a.r!=(showRed?1:0)||a.g!=(showGreen?1:0)||a.b!=0)bad++;
                float u=(x+.5f)/N-.5f,v=(y+.5f)/N-.5f;
                if(!(Mathf.Abs(a.a-Mathf.Max(0,1-4*(u*u+v*v)))<.001f))alpha++;
                if(phase==5&&!a.Equals(first[i]))drift++;
            }
            Report("RAFT_PLANAR_STAGE counts "+phase+" "+r+" "+g);
            Report("RAFT_PLANAR_RGB "+phase+" "+pixels.Length+" "+bad+" "+alpha+" "+drift);
            errors+=bad+alpha+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_PLANAR_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_PLANAR_PASS vulkan linear":"RAFT_PLANAR_FAIL response"); }
        catch(System.Exception e){Report("RAFT_PLANAR_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
