using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_MENUCUBE_STAGE engine");}
    void Awake(){Report("RAFT_MENUCUBE_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"menucube.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    int warnings,rendered,errorsLogged;
    Camera sceneCamera;
    void Count(Camera camera){if(camera==sceneCamera)rendered++;}
    void Message(string text,string stack,LogType kind){
        if(text.Contains("minimum cubemap resolution"))warnings++;
        if(kind==LogType.Error||kind==LogType.Exception)errorsLogged++;
    }
    RenderTexture Cube(int n){
        var t=new RenderTexture(n,n,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default);
        t.dimension=TextureDimension.Cube;
        t.antiAliasing=1;t.useMipMap=true;t.autoGenerateMips=true;
        t.wrapMode=TextureWrapMode.Clamp;t.filterMode=FilterMode.Bilinear;t.anisoLevel=0;
        return t.Create()?t:null;
    }
    Color Pixel(RenderTexture cube,int face,Texture2D reader){
        var saved=RenderTexture.active;
        Graphics.SetRenderTarget(cube,0,(CubemapFace)face);
        reader.ReadPixels(new Rect(cube.width/2,cube.height/2,1,1),0,0);
        RenderTexture.active=saved;
        return reader.GetPixel(0,0);
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan||QualitySettings.activeColorSpace!=ColorSpace.Linear){
            Report("RAFT_MENUCUBE_FAIL device");yield break;
        }
        Application.logMessageReceived+=Message;
        Report("RAFT_MENUCUBE_STAGE defaults "+(QualitySettings.realtimeReflectionProbes?1:0)+" "+Camera.allCamerasCount);
        // Original Windows and packaged Android quality tiers all enable realtime probes.
        QualitySettings.realtimeReflectionProbes=true;
        QualitySettings.masterTextureLimit=1;
        sceneCamera=new GameObject("MenuCamera").AddComponent<Camera>();
        sceneCamera.clearFlags=CameraClearFlags.SolidColor;
        sceneCamera.backgroundColor=Color.black;
        sceneCamera.cullingMask=66560;
        sceneCamera.transform.position=new Vector3(0,0,-3);
        Camera.onPostRender+=Count;
        yield return null;
        yield return null;
        Report("RAFT_MENUCUBE_STAGE ready "+(QualitySettings.realtimeReflectionProbes?1:0)+" "+rendered);
        if(!QualitySettings.realtimeReflectionProbes||rendered<1){
            Report("RAFT_MENUCUBE_FAIL environment");yield break;
        }
        var reader=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        int[] sizes={16,32,8,16};
        for(int phase=0;phase<sizes.Length;phase++){
            warnings=0;
            int n=sizes[phase];
            var obj=new GameObject("ReflectionProbe");
            obj.SetActive(false);
            var probe=obj.AddComponent<ReflectionProbe>();
            probe.mode=ReflectionProbeMode.Realtime;
            probe.refreshMode=ReflectionProbeRefreshMode.ViaScripting;
            probe.timeSlicingMode=ReflectionProbeTimeSlicingMode.IndividualFaces;
            probe.resolution=n;probe.hdr=true;probe.cullingMask=66560;
            probe.clearFlags=ReflectionProbeClearFlags.SolidColor;
            var tmp=Cube(n);var dst=Cube(n);
            if(!tmp||!dst){Report("RAFT_MENUCUBE_FAIL create");yield break;}
            obj.SetActive(true);
            yield return null;
            int bad=0,copy=0,timeouts=0,reads=0;
            for(int pass=0;pass<2;pass++){
                probe.backgroundColor=pass==0?Color.red:Color.green;
                Report("RAFT_MENUCUBE_STAGE draw "+phase+" "+pass+" "+n);
                int before=rendered;
                int id=probe.RenderProbe(tmp);
                if(id<0){
                    Report("RAFT_MENUCUBE_STAGE rejected "+phase+" "+pass+" "+errorsLogged);
                    timeouts++;break;
                }
                int wait=0;
                do{yield return null;wait++;}while(id>=0&&!probe.IsFinishedRendering(id)&&wait<180);
                Report("RAFT_MENUCUBE_STAGE frames "+phase+" "+pass+" "+wait+" "+(rendered-before)+" "+errorsLogged);
                if(!probe.IsFinishedRendering(id)){
                    Report("RAFT_MENUCUBE_STAGE timeout "+phase+" "+pass);
                    timeouts++;break;
                }
                Graphics.CopyTexture(tmp,dst);
                for(int face=0;face<6;face++){
                    Color a=Pixel(tmp,face,reader),b=Pixel(dst,face,reader);
                    float high=pass==0?a.r:a.g,low=pass==0?a.g:a.r;
                    if(!(high>.9f&&low<.05f&&a.b<.05f))bad++;
                    if(!a.Equals(b))copy++;
                    reads++;
                }
            }
            Report("RAFT_MENUCUBE_STAGE result "+phase+" "+n+" "+probe.resolution+" "+warnings+" "+reads+" "+bad+" "+copy+" "+timeouts);
            Report("RAFT_MENUCUBE_RGB "+phase+" "+reads+" "+bad+" "+copy+" "+timeouts);
            if(reads!=12||bad+copy+timeouts!=0)errors++;
            obj.SetActive(false);Destroy(obj);tmp.Release();dst.Release();Destroy(tmp);Destroy(dst);
            yield return null;
        }
        Camera.onPostRender-=Count;
        Application.logMessageReceived-=Message;
        Report(errors==0?"RAFT_MENUCUBE_PASS vulkan linear":"RAFT_MENUCUBE_FAIL response");
    }
}
