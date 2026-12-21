using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_CUBEOVER_STAGE engine");}
    void Awake(){Report("RAFT_CUBEOVER_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"cubeover.txt"),msg+"\n"); }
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
            Report("RAFT_CUBEOVER_FAIL device");yield break;
        }
        Application.logMessageReceived+=Message;
        Report("RAFT_CUBEOVER_STAGE defaults "+(QualitySettings.realtimeReflectionProbes?1:0)+" "+Camera.allCamerasCount);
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
        Report("RAFT_CUBEOVER_STAGE ready "+(QualitySettings.realtimeReflectionProbes?1:0)+" "+rendered);
        if(!QualitySettings.realtimeReflectionProbes||rendered<1){
            Report("RAFT_CUBEOVER_FAIL environment");yield break;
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
            var tmp=Cube(n);var a=Cube(n);var b=Cube(n);var combined=Cube(n);
            if(!tmp||!a||!b||!combined){Report("RAFT_CUBEOVER_FAIL create");yield break;}
            var saved=RenderSettings.customReflection;
            var current=new Cubemap(n,TextureFormat.RGBA32,true);
            var snapshots=new RenderTexture[5];
            for(int i=0;i<5;i++){
                snapshots[i]=Cube(n);
                if(!snapshots[i]){Report("RAFT_CUBEOVER_FAIL snapshot");yield break;}
            }
            obj.SetActive(true);
            yield return null;
            Color[] palette={Color.red,Color.green,Color.blue,Color.red};
            int bad=0,stale=0,overlap=0,reads=0;
            for(int pass=0;pass<4;pass++){
                probe.backgroundColor=palette[pass];
                int id=probe.RenderProbe(tmp);
                if(id<0){Report("RAFT_CUBEOVER_FAIL rejected");yield break;}
                int before=rendered,frames=0;
                // No CPU readback between starting the probe and finishing its six faces.
                if(pass>=2){
                    for(int step=0;step<5;step++){
                        if(!probe.IsFinishedRendering(id))overlap++;
                        if(!ReflectionProbe.BlendCubemap(a,b,step*.25f,combined)){
                            Report("RAFT_CUBEOVER_FAIL blend");yield break;
                        }
                        Graphics.CopyTexture(combined,current);
                        RenderSettings.customReflection=current;
                        Graphics.CopyTexture(current,snapshots[step]);
                        yield return null;
                        frames++;
                    }
                }
                while(!probe.IsFinishedRendering(id)&&frames<180){yield return null;frames++;}
                if(!probe.IsFinishedRendering(id)||rendered==before){
                    Report("RAFT_CUBEOVER_FAIL stalled");yield break;
                }
                if(pass>=2){
                    for(int step=0;step<5;step++){
                        var expected=Color.Lerp(palette[pass-2],palette[pass-1],step*.25f).gamma;
                        for(int face=0;face<6;face++){
                            Vector4 d=Pixel(snapshots[step],face,reader)-expected;
                            if(!(d.sqrMagnitude<.0004f))bad++;
                            reads++;
                        }
                    }
                    for(int face=0;face<6;face++){
                        Vector4 d=Pixel(tmp,face,reader)-palette[pass];
                        if(!(d.sqrMagnitude<.0004f))stale++;
                        reads++;
                    }
                }
                Report("RAFT_CUBEOVER_STAGE capture "+phase+" "+pass+" "+frames+" "+overlap);
                if(pass==0)Graphics.CopyTexture(tmp,a);
                else {
                    if(pass>=2){var swap=a;a=b;b=swap;}
                    Graphics.CopyTexture(tmp,b);
                }
            }
            Report("RAFT_CUBEOVER_STAGE warnings "+phase+" "+warnings+" "+errorsLogged);
            Report("RAFT_CUBEOVER_RGB "+phase+" "+reads+" "+bad+" "+stale+" "+errorsLogged);
            if(overlap<2||reads!=72||bad+stale+errorsLogged!=0)errors++;
            RenderSettings.customReflection=saved;
            obj.SetActive(false);Destroy(obj);Destroy(current);
            foreach(var t in snapshots){t.Release();Destroy(t);}
            foreach(var t in new[]{tmp,a,b,combined}){t.Release();Destroy(t);}
            yield return null;
        }
        Camera.onPostRender-=Count;
        Application.logMessageReceived-=Message;
        Report(errors==0?"RAFT_CUBEOVER_PASS vulkan linear":"RAFT_CUBEOVER_FAIL response");
    }
}
