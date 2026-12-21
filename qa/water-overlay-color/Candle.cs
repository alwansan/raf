using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Boot(){Report("RAFT_OVERLAY_STAGE engine");}
    void Awake(){Report("RAFT_OVERLAY_STAGE awake");}
    static void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"overlay.txt"),msg+"\n"); }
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
        Shader shader=Resources.Load<Shader>("D887");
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
        var background=new Color(.25f,.5f,.75f,1);
        var tint=new Color(.5f,1,.25f,.5f);
        System.Func<int,Color> texel=x=>new Color(.75f,.25f,.5f,(x/16)*.25f);
        m.SetTexture("_MainTex",Image(N,N,(x,y)=>texel(x)));
        int tintIndex=shader.FindPropertyIndex("_Tint");
        if(tintIndex<0||shader.GetPropertyType(tintIndex)!=ShaderPropertyType.Color)return false;
        m.SetColor("_Tint",tint);
        var linear=tint.linear;
        linear.a=tint.a;
        var behind=new Material(shader);
        var opaque=new Color(.125f,.875f,.5f,1);
        behind.SetTexture("_MainTex",Image(2,2,(x,y)=>opaque));
        behind.SetVector("_Tint",Color.white);
        behind.SetFloat("_Intensity",1);
        Color[] first=null;
        int errors=0;
        // Material color properties are authored in sRGB. A vector override
        // supplies raw shader values, independent of material color conversion.
        var raw=new MaterialPropertyBlock();
        raw.SetVector("_Tint",tint);
        for(int phase=0;phase<7;phase++){
            float strength=phase==1?0:phase==2?.5f:1;
            m.SetFloat("_Intensity",strength);
            using(var cmd=new CommandBuffer()){
                cmd.ClearRenderTarget(true,true,background);
                cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*2),m,0,0,phase==6?raw:null);
                if(phase==3||phase==4)cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.forward*(phase==3?3:1)),behind,0,0);
                cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
                try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
            }
            RenderTexture.active=output;
            reader.ReadPixels(new Rect(0,0,N,N),0,0);
            RenderTexture.active=null;
            var pixels=reader.GetPixels();
            if(phase==0)first=pixels;
            int bad=0,alpha=0,drift=0,alternate=0;
            for(int i=0;i<pixels.Length;i++){
                Color source=texel(i%N)*(phase==6?tint:linear)*strength;
                Color other=texel(i%N)*(phase==6?linear:tint)*strength;
                Vector4 difference=pixels[i]-Color.Lerp(background,other,other.a);
                if(difference.sqrMagnitude>1e-6f)alternate++;
                Color expected=phase==4?opaque:Color.Lerp(background,source,source.a);
                Color d=pixels[i]-expected;
                if(!(d.r*d.r+d.g*d.g+d.b*d.b<1e-6f))bad++;
                if(!(Mathf.Abs(d.a)<.001f))alpha++;
                if((phase==3||phase==5)&&!pixels[i].Equals(first[i]))drift++;
            }
            Report("RAFT_OVERLAY_RGB "+phase+" "+pixels.Length+" "+bad+" "+alpha+" "+drift);
            Report("RAFT_OVERLAY_STAGE alternate "+phase+" "+alternate);
            if(phase!=4 && alternate!=(phase==1?0:3072))errors++;
            errors+=bad+alpha+drift;
        }
        return errors==0;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_OVERLAY_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_OVERLAY_PASS vulkan linear":"RAFT_OVERLAY_FAIL response"); }
        catch(System.Exception e){Report("RAFT_OVERLAY_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
