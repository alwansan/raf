using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_MOVEOBS_STAGE engine");}
    void Awake(){Report("RAFT_MOVEOBS_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"moveobs.txt"),msg+"\n"); }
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
    GameObject Box(float x,float top,float width,int layer){
        var obj=GameObject.CreatePrimitive(PrimitiveType.Cube);
        obj.layer=layer;
        obj.transform.localScale=new Vector3(width,1,4);
        obj.transform.position=new Vector3(x,top-.5f,0);
        return obj;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear || !SystemInfo.usesReversedZBuffer)return false;
        Shader shader=Resources.Load<Shader>("D884");
        if(!shader || !shader.isSupported)return false;
        var m=new Material(shader);
        if(m.passCount!=1)return false;
        var reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        System.Func<RenderTextureFormat,RenderTexture> target=format=>{
            var rt=new RenderTexture(N,N,0,format,RenderTextureReadWrite.Linear);
            rt.filterMode=FilterMode.Bilinear;
            rt.wrapMode=TextureWrapMode.Clamp;
            if(!rt.Create()||rt.format!=format)throw new System.Exception();
            return rt;
        };
        System.Func<RenderTexture,Color[]> read=rt=>{
            RenderTexture.active=rt;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            return reader.GetPixels();
        };
        var shaderMove=Resources.Load<Shader>("D860");
        if(!shaderMove||!shaderMove.isSupported)return false;
        var translate=new Material(shaderMove);
        if(translate.passCount!=1)return false;
        var heightShader=Resources.Load<Shader>("D897");
        if(!heightShader || !heightShader.isSupported)return false;
        var heights=new RenderTexture(N,N,24,RenderTextureFormat.RFloat,RenderTextureReadWrite.Linear);
        heights.filterMode=FilterMode.Point;
        if(!heights.Create() || heights.format!=RenderTextureFormat.RFloat || heights.depth<24)return false;
        var cam=new GameObject("Height").AddComponent<Camera>();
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
        cam.targetTexture=heights;
        cam.SetReplacementShader(heightShader,"");
        Box(-1,-2.25f,4,8);
        Box(1,3.5f,4,8);
        Box(0,12,8,9);
        if((int)RenderTextureFormat.RFloat!=14||(int)RenderTextureFormat.RHalf!=15)return false;
        var formatId=RenderTextureFormat.RFloat;
        var synthetic=Image(N,N,(x,y)=>Color.white*(y<16||y>=48||x<8||x>=56?0:x<24?-2.25f:3.5f));
        var history=new[]{target(formatId),target(formatId),target(formatId)};
        var reference=new[]{target(formatId),target(formatId)};
        var stale=target(formatId);
        var result=target(formatId);
        var empty=Image(N,N,(x,y)=>Color.clear);
        m.SetTexture("Depth",empty);
        cam.Render();
        m.SetFloat("_WaterHeight",0);
        m.SetFloat("Gain",0);
        m.SetFloat("HeightOffset",0);
        m.SetFloat("HeightGain",0);
        m.SetFloat("Propagation",.375f);
        m.SetFloat("Damping",.0625f);
        System.Func<int,int,int,float> seed=(layer,x,y)=>layer==0?
            ((x*3+y*5)%23-11)/64f:((x*7+y*3)%19-9)/64f;
        var inputs=new[]{Image(N,N,(x,y)=>Color.white*seed(0,x,y)),Image(N,N,(x,y)=>Color.white*seed(1,x,y))};
        Graphics.Blit(inputs[1],stale);
        var shifts=new[]{new Vector2(2,-3),Vector2.zero,new Vector2(-1,4),
            new Vector2(.5f,-.25f),new Vector2(-2.75f,1.5f),new Vector2(65,-65),new Vector2(2,-3)};
        Color[] first=null;
        int errors=0;
        for(int phase=0;phase<shifts.Length;phase++){
            var offset=shifts[phase];
            translate.SetVector("_Offset",new Vector4(offset.x,offset.y,0,0));
            for(int k=0;k<2;k++){
                Graphics.Blit(inputs[k],history[k]);
                Graphics.Blit(history[k],history[2],translate,0);
                var swap=history[k];history[k]=history[2];history[2]=swap;
                var shifted=Image(N,N,(x,y)=>{
                    float u=Mathf.Clamp(x+offset.x,0,N-1),v=Mathf.Clamp(y+offset.y,0,N-1);
                    int l=(int)u,b=(int)v,r=Mathf.Min(l+1,N-1),t=Mathf.Min(b+1,N-1);
                    return Color.white*Mathf.Lerp(Mathf.Lerp(seed(k,l,b),seed(k,r,b),u-l),
                        Mathf.Lerp(seed(k,l,t),seed(k,r,t),u-l),v-b);
                });
                Graphics.Blit(shifted,reference[k]);
            }
            var frames=new Color[4][];
            for(int mode=0;mode<4;mode++){
                Texture obstacle=heights;
                if(mode==1)obstacle=synthetic;
                if(mode==3)obstacle=empty;
                m.SetTexture("StaticDepth",obstacle);
                m.SetTexture("MatrixT1",mode==1?reference[0]:history[0]);
                m.SetTexture("MatrixT2",mode==1?reference[1]:mode==2?stale:history[1]);
                Graphics.Blit(null,result,m,0);
                frames[mode]=read(result);
            }
            if(phase==0)first=frames[0];
            int bad=0,changed=0,drift=0,blocked=0,leaked=0;
            for(int i=0;i<N*N;i++){
                float a=frames[0][i].r;
                if(!(Mathf.Abs(a-frames[1][i].r)<.0005f))bad++;
                if(Mathf.Abs(a-frames[2][i].r)>.001f)changed++;
                if(!(Mathf.Abs(a-frames[3][i].r)<=.001f)){
                    int x=i%N,y=i/N;
                    if(x>=24&&x<56&&y>=16&&y<48)blocked++;else leaked++;
                }
                if(phase==6&&a!=first[i].r)drift++;
            }
            int control=(phase==1?changed==0:changed>2700)?0:1;
            if(blocked<900||leaked!=0)control++;
            Report("RAFT_MOVEOBS_STAGE obstacle "+phase+" "+blocked+" "+leaked);
            Report("RAFT_MOVEOBS_STAGE stale "+phase+" "+changed);
            Report("RAFT_MOVEOBS_RGB "+phase+" "+(4*N*N)+" "+bad+" "+control+" "+drift);
            errors+=bad+control+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_MOVEOBS_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_MOVEOBS_PASS vulkan linear":"RAFT_MOVEOBS_FAIL response"); }
        catch(System.Exception e){Report("RAFT_MOVEOBS_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
