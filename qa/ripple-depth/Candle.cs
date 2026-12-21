using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"height.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Camera cam;
    RenderTexture rt;
    Texture2D reader;
    GameObject Box(float x,float top,float width,int layer){
        var obj=GameObject.CreatePrimitive(PrimitiveType.Cube);
        obj.layer=layer;
        obj.transform.localScale=new Vector3(width,1,4);
        obj.transform.position=new Vector3(x,top-.5f,0);
        return obj;
    }
    bool Check(int phase,float top){
        cam.Render();
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        Color[] pixels=reader.GetPixels();
        int bad=0,below=0,above=0;
        for(int y=0;y<N;y++)for(int x=0;x<N;x++){
            float expected=0;
            if(y>=16 && y<48){
                if(x>=8 && x<40)expected=-2.25f;
                if(x>=24 && x<56)expected=x<40?Mathf.Max(expected,top):top;
            }
            float actual=pixels[y*N+x].r;
            if(!(Mathf.Abs(actual-expected)<.0001f))bad++;
            if(actual<0)below++;
            if(actual>0)above++;
        }
        Report("RAFT_HEIGHT_RGB "+phase+" "+below+" "+above+" "+bad);
        return bad==0;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var shader=Resources.Load<Shader>("D897");
        if(!shader || !shader.isSupported)return false;
        rt=new RenderTexture(N,N,24,RenderTextureFormat.RFloat,RenderTextureReadWrite.Linear);
        rt.filterMode=FilterMode.Point;
        if(!rt.Create() || rt.format!=RenderTextureFormat.RFloat || rt.depth<24)return false;
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        cam=new GameObject("Height").AddComponent<Camera>();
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
        cam.targetTexture=rt;
        cam.SetReplacementShader(shader,"");
        Box(-1,-2.25f,4,8);
        var moving=Box(1,3.5f,4,8);
        Box(0,12,8,9);
        bool ok=Check(0,3.5f);
        moving.transform.position=new Vector3(1,-6,0);
        ok &= Check(1,-5.5f);
        moving.transform.position=new Vector3(1,3,0);
        return Check(2,3.5f) && ok;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_HEIGHT_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_HEIGHT_PASS vulkan linear":"RAFT_HEIGHT_FAIL response"); }
        catch(System.Exception e){Report("RAFT_HEIGHT_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
