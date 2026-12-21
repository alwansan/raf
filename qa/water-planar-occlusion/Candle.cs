using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_OCCLUDE_STAGE engine");}
    void Awake(){Report("RAFT_OCCLUDE_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"occlude.txt"),msg+"\n"); }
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
        var output=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        const float plane=.07f;
        Vector3 eye=new Vector3(0,3,-5);
        var rotation=Quaternion.LookRotation(-eye,Vector3.up);
        camera.transform.SetPositionAndRotation(eye,rotation);
        var mirror=Matrix4x4.identity;
        mirror.m11=-1;mirror.m13=2*plane;
        var view=camera.worldToCameraMatrix*mirror;
        camera.worldToCameraMatrix=view;
        var point=view.MultiplyPoint(Vector3.up*plane);
        var normal=view.MultiplyVector(Vector3.up).normalized;
        camera.projectionMatrix=camera.CalculateObliqueMatrix(new Vector4(normal.x,normal.y,normal.z,-Vector3.Dot(point,normal)));
        var near=Marker(marker,0,.75f,Color.red);
        var far=Marker(marker,0,1,Color.green);
        var reflectedEye=mirror.MultiplyPoint(eye);
        far.transform.position=reflectedEye+1.5f*(near.transform.position-reflectedEye);
        far.transform.localScale=near.transform.localScale*1.5f;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        Color[] reference=null;
        for(int phase=0;phase<6;phase++){
            int depth=phase==2||phase==3?0:24;
            bool nearFirst=phase==1||phase==2||phase==4;
            near.GetComponent<Renderer>().sharedMaterial.renderQueue=nearFirst?2000:2100;
            far.GetComponent<Renderer>().sharedMaterial.renderQueue=nearFirst?2100:2000;
            var source=new RenderTexture(N,N,depth,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            if(!source.Create()||(source.depth==0)!=(depth==0)){Report("RAFT_OCCLUDE_FAIL depth");return false;}
            camera.targetTexture=source;
            bool saved=GL.invertCulling;
            try{GL.invertCulling=true;camera.Render();}
            finally{GL.invertCulling=saved;}
            Graphics.Blit(source,output,mat,0);
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)reference=pixels;
            int bad=0,alpha=0,drift=0,r=0,g=0;
            for(int i=0;i<pixels.Length;i++){
                Color a=pixels[i];
                if(a.r==1)r++;
                if(a.g==1)g++;
                if(a.b!=0||a.r+a.g!=reference[i].r||!(a.r==0||a.r==1)||!(a.g==0||a.g==1))bad++;
                float u=(i%N+.5f)/N-.5f,v=(i/N+.5f)/N-.5f;
                if(!(Mathf.Abs(a.a-Mathf.Max(0,1-4*(u*u+v*v)))<.001f))alpha++;
                if(depth!=0&&!a.Equals(reference[i]))drift++;
            }
            // Without depth the engine may supply an internal attachment. Measure
            // which object wins; require coherent coverage and full depth recovery.
            if(r+g<12||(r!=0&&g!=0)||(phase!=2&&g!=0))errors++;
            Report("RAFT_OCCLUDE_STAGE winner "+phase+" "+source.depth+" "+(nearFirst?1:0)+" "+r+" "+g);
            Report("RAFT_OCCLUDE_RGB "+phase+" "+pixels.Length+" "+bad+" "+alpha+" "+drift);
            errors+=bad+alpha+drift;
            camera.targetTexture=null;source.Release();Destroy(source);
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_OCCLUDE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_OCCLUDE_PASS vulkan linear":"RAFT_OCCLUDE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_OCCLUDE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
