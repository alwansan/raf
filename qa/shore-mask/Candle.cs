using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"shore.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Camera cam;
    RenderTexture rt;
    Texture2D reader;
    Mesh quad;
    Material left,right;
    readonly Color initial=new Color(1,.75f,.5f,.25f);
    Material Mask(Shader shader,float low,float high){
        var tex=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        tex.filterMode=FilterMode.Point;
        tex.wrapMode=TextureWrapMode.Clamp;
        var a=new Color(low,1,0,.5f);
        var b=new Color(high,0,1,.75f);
        tex.SetPixels(new[]{a,b,a,b});tex.Apply();
        var m=new Material(shader);
        m.SetTexture("_MainTex",tex);
        return m;
    }
    void Stamp(CommandBuffer cmd,bool first){
        var matrix=Matrix4x4.Translate(new Vector3(first?-1:1,0,0));
        cmd.DrawMesh(quad,matrix,first?left:right,0,0);
    }
    bool Check(int phase){
        using(var cmd=new CommandBuffer()){
            cmd.ClearRenderTarget(true,true,initial);
            if(phase==2)Stamp(cmd,false);
            Stamp(cmd,true);
            if(phase==1)Stamp(cmd,false);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
            try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
        }
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        Color[] pixels=reader.GetPixels();
        int bad=0,overlap=0;
        for(int y=0;y<N;y++)for(int x=0;x<N;x++){
            float multiplier=1;
            if(y>=16 && y<48){
                if(x>=8 && x<40)multiplier*=x<24?0f:.5f;
                if(phase!=0 && x>=24 && x<56)multiplier*=x<40 ? .25f : 1f;
                if(phase!=0 && x>=24 && x<40)overlap++;
            }
            Vector4 delta=pixels[y*N+x]-initial*multiplier;
            if(!(delta.sqrMagnitude<1e-7f))bad++;
        }
        Report("RAFT_SHORE_RGB "+phase+" "+overlap+" "+bad);
        return bad==0;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var shader=Resources.Load<Shader>("D2437");
        if(!shader || !shader.isSupported)return false;
        left=Mask(shader,0,.5f);right=Mask(shader,.25f,1);
        quad=new Mesh();
        quad.vertices=new[]{new Vector3(-2,0,-2),new Vector3(-2,0,2),new Vector3(2,0,2),new Vector3(2,0,-2)};
        quad.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
        quad.triangles=new[]{0,1,2,0,2,3};quad.RecalculateBounds();
        rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
        cam=new GameObject("Shore").AddComponent<Camera>();
        cam.enabled=false;cam.cullingMask=0;cam.targetTexture=rt;
        cam.orthographic=true;cam.orthographicSize=4;cam.aspect=1;
        cam.transform.position=new Vector3(0,10,0);
        cam.transform.rotation=Quaternion.Euler(90,0,0);
        cam.clearFlags=CameraClearFlags.SolidColor;
        return Check(0) & Check(1) & Check(2);
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_SHORE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_SHORE_PASS vulkan linear":"RAFT_SHORE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_SHORE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
