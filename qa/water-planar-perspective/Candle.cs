using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_TILTED_STAGE engine");}
    void Awake(){Report("RAFT_TILTED_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"tilted.txt"),msg+"\n"); }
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
        camera.enabled=false;camera.orthographic=false;camera.fieldOfView=58;
        camera.aspect=1;camera.nearClipPlane=.1f;camera.farClipPlane=64;
        camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
        camera.cullingMask=1<<8;camera.allowMSAA=false;camera.useOcclusionCulling=false;
        var source=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        camera.targetTexture=source;
        var red=Marker(marker,-1,.10f,Color.red);
        var green=Marker(marker,1,.04f,Color.green);
        red.transform.localScale=green.transform.localScale=new Vector3(1,.02f,1);
        Marker(marker,0,.85f,Color.blue).layer=9;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        Color[] first=null;
        for(int phase=0;phase<6;phase++){
            float plane=.07f+(phase==1?-.1f:phase==2?.1f:0);
            Vector3 eye=new Vector3(phase==3?1.5f:phase==4?-1.5f:0,phase==4?1.6f:3,-5);
            var rotation=Quaternion.LookRotation(new Vector3(0,0,0)-eye,Vector3.up);
            camera.transform.SetPositionAndRotation(eye,rotation);
            camera.ResetWorldToCameraMatrix();
            camera.ResetProjectionMatrix();
            var mirror=Matrix4x4.identity;
            mirror.m11=-1;mirror.m13=2*plane;
            var view=camera.worldToCameraMatrix*mirror;
            camera.worldToCameraMatrix=view;
            var point=view.MultiplyPoint(Vector3.up*plane);
            var normal=view.MultiplyVector(Vector3.up).normalized;
            camera.projectionMatrix=camera.CalculateObliqueMatrix(new Vector4(normal.x,normal.y,normal.z,-Vector3.Dot(point,normal)));
            bool saved=GL.invertCulling;
            try{GL.invertCulling=true;camera.Render();}
            finally{GL.invertCulling=saved;}
            Graphics.Blit(source,output,mat,0);
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,alpha=0,drift=0,r=0,g=0,uncertain=0;
            float slope=Mathf.Tan(29*Mathf.Deg2Rad);
            // Trace the original eye rays against virtual images of the markers.
            // Bounds expanded and contracted by 1 mm isolate raster edge ambiguity.
            var bounds=new Bounds[2,2];
            for(int k=0;k<2;k++){
                var obj=k==0?red:green;
                var pos=obj.transform.position;
                pos.y=2*plane-pos.y;
                for(int j=0;j<2;j++)bounds[k,j]=new Bounds(pos,obj.transform.localScale+Vector3.one*(j==0?-.002f:.002f));
            }
            for(int i=0;i<pixels.Length;i++){
                float u=(i%N+.5f)/N-.5f,v=(i/N+.5f)/N-.5f;
                var ray=new Ray(eye,rotation*new Vector3(2*u*slope,2*v*slope,1));
                Color a=pixels[i];
                bool ri=phase!=2&&bounds[0,0].IntersectRay(ray),ro=phase!=2&&bounds[0,1].IntersectRay(ray);
                bool gi=phase==1&&bounds[1,0].IntersectRay(ray),go=phase==1&&bounds[1,1].IntersectRay(ray);
                if(ri!=ro||gi!=go)uncertain++;
                if(a.r>.5f)r++;
                if(a.g>.5f)g++;
                if(a.r<(ri?1:0)||a.r>(ro?1:0)||a.g<(gi?1:0)||a.g>(go?1:0)||a.b!=0)bad++;
                if(!(Mathf.Abs(a.a-Mathf.Max(0,1-4*(u*u+v*v)))<.001f))alpha++;
                if(phase==5&&!a.Equals(first[i]))drift++;
            }
            Report("RAFT_TILTED_STAGE counts "+phase+" "+r+" "+g+" "+uncertain);
            Report("RAFT_TILTED_RGB "+phase+" "+pixels.Length+" "+bad+" "+alpha+" "+drift);
            if(uncertain>16||(phase!=2&&r<12)||(phase==1&&g<12))errors++;
            errors+=bad+alpha+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_TILTED_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_TILTED_PASS vulkan linear":"RAFT_TILTED_FAIL response"); }
        catch(System.Exception e){Report("RAFT_TILTED_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
