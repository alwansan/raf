using UltimateWater.Internal;
using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_PLANEDEPTH_STAGE engine");}
    void Awake(){Report("RAFT_PLANEDEPTH_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"planedepth.txt"),msg+"\n"); }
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
        far.transform.position+=Vector3.right*.69f;
        far.transform.localScale=near.transform.localScale*1.5f;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        int errors=0;
        var targets=new System.Collections.Generic.Dictionary<int,RenderTexture>();
        int reused=0;
        for(int route=0;route<2;route++){
            var format=route==0?RenderTextureFormat.ARGB32:RenderTextureFormat.ARGBHalf;
            var output=new RenderTexture(N,N,0,format,RenderTextureReadWrite.Linear);
            Color[] front=null,back=null,reference=null;
            int[] depths={24,24,0,0,16,16,24,24};
            for(int phase=0;phase<8;phase++){
                int depth=depths[phase],index=8*route+phase;
                bool nearFirst=phase%2==0;
                near.SetActive(phase!=1);far.SetActive(phase!=0);
                near.GetComponent<Renderer>().sharedMaterial.renderQueue=nearFirst?2000:2100;
                far.GetComponent<Renderer>().sharedMaterial.renderQueue=nearFirst?2100:2000;
                // Phases 4 and 5 take their depth exclusively from the patched original call.
                var lease=depth==16?new Allocator(output).Allocate():
                    RenderTexturesCache.GetTemporary(N,N,depth,format,true,false,false);
                var source=lease.Texture;
                int key=100*route+depth;
                if(targets.ContainsKey(key)){
                    if(targets[key]!=source){Report("RAFT_PLANEDEPTH_FAIL reuse");return false;}
                    reused++;
                }else{
                    if(targets.ContainsValue(source)){Report("RAFT_PLANEDEPTH_FAIL alias");return false;}
                    targets.Add(key,source);
                }
                if(depth==16)Report("RAFT_PLANEDEPTH_STAGE linked "+index+" "+source.depth);
                if((!source.IsCreated()&&!source.Create())||source.format!=format||source.depth<depth||(depth==0&&source.depth!=0)){
                    Report("RAFT_PLANEDEPTH_FAIL target");return false;
                }
                camera.targetTexture=source;
                bool saved=GL.invertCulling;
                try{GL.invertCulling=true;camera.Render();}
                finally{GL.invertCulling=saved;}
                Graphics.Blit(source,output,mat,0);
                RenderTexture.active=output;
                reader.ReadPixels(new Rect(0,0,N,N),0,0);
                RenderTexture.active=null;
                var pixels=reader.GetPixels();
                if(phase==0)front=pixels;
                if(phase==1)back=pixels;
                if(phase==4)reference=pixels;
                int bad=0,alpha=0,drift=0,left=0,right=0,overlap=0,hidden=0;
                for(int i=0;i<pixels.Length;i++){
                    Color a=pixels[i];
                    bool f=phase!=1&&front[i].r==1;
                    bool b=phase!=0&&back[i].g==1;
                    if(f&&b){overlap++;if(a.g==1)hidden++;}
                    else if(f)left++;
                    else if(b)right++;
                    // Only the depthless near-first control should lose the foreground.
                    bool red=f&&(!b||phase!=2);
                    if(a.r!=(red?1:0)||a.g!=(!red&&b?1:0)||a.b!=0)bad++;
                    float u=(i%N+.5f)/N-.5f,v=(i/N+.5f)/N-.5f;
                    if(!(Mathf.Abs(a.a-Mathf.Max(0,1-4*(u*u+v*v)))<(route==0?.0021f:.001f)))alpha++;
                    if(phase>4&&!a.Equals(reference[i]))drift++;
                }
                if(phase>=2&&(left<8||right<8||overlap<8||hidden!=(phase==2?overlap:0)))errors++;
                Report("RAFT_PLANEDEPTH_STAGE coverage "+index+" "+depth+" "+source.depth+" "+left+" "+right+" "+overlap+" "+hidden);
                Report("RAFT_PLANEDEPTH_RGB "+index+" "+pixels.Length+" "+bad+" "+alpha+" "+drift);
                errors+=bad+alpha+drift;
                camera.targetTexture=null;lease.Dispose();
            }
            output.Release();Destroy(output);
        }
        Report("RAFT_PLANEDEPTH_STAGE pooled "+targets.Count+" "+reused);
        return errors==0&&targets.Count==6&&reused==10;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_PLANEDEPTH_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_PLANEDEPTH_PASS vulkan linear":"RAFT_PLANEDEPTH_FAIL response"); }
        catch(System.Exception e){Report("RAFT_PLANEDEPTH_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
