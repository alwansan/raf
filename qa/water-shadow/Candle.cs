using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"shadow.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Camera cam;
    RenderTexture rt;
    Texture2D reader;
    Mesh quad;
    Mesh helper;
    Material shadow,probe;
    bool Check(int mode){
        using(var cmd=new CommandBuffer()){
            cmd.ClearRenderTarget(true,true,new Color(.25f,.5f,.75f,1));
            if(mode!=0)cmd.DrawMesh(mode==1?helper:quad,Matrix4x4.identity,shadow,0,0);
            if(mode!=2)cmd.DrawMesh(quad,Matrix4x4.Translate(Vector3.up*(mode==4?2:-2)),probe,0,0);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
            try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
        }
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var pixels=reader.GetPixels();
        int bad=0;
        for(int i=0;i<pixels.Length;i++){
            int x=i%N,y=i/N;
            bool inside=x>=16 && x<48 && y>=16 && y<48;
            Color expected=!inside?new Color(.25f,.5f,.75f,1):
                mode==4?Color.white*2:mode<2?Color.white*(-2):Color.clear;
            if(!pixels[i].Equals(expected))bad++;
        }
        Report("RAFT_SHADOW_RGB "+mode+" "+pixels.Length+" "+bad);
        return bad==0;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
        var a=Resources.Load<Shader>("D2449");
        var b=Resources.Load<Shader>("D897");
        if(!a || !b || !a.isSupported || !b.isSupported)return false;
        shadow=new Material(a);probe=new Material(b);
        helper=new Mesh();
        helper.vertices=new Vector3[4];
        helper.SetIndices(new[]{0,1,2,3},MeshTopology.Quads,0);
        helper.UploadMeshData(true);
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
        var bounds=new Bounds(cam.ViewportPointToRay(Vector3.zero).GetPoint(150),Vector3.zero);
        bounds.Encapsulate(cam.ViewportPointToRay(Vector3.one).GetPoint(150));
        bounds.Encapsulate(cam.ViewportPointToRay(Vector3.up).GetPoint(30));
        bounds.Encapsulate(cam.ViewportPointToRay(Vector3.right).GetPoint(30));
        helper.bounds=bounds;
        // Probe alone, original degenerate helper, visible control, then
        // visible control with a probe behind it and in front of it.
        return Check(0) & Check(1) & Check(2) & Check(3) & Check(4);
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_SHADOW_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_SHADOW_PASS vulkan linear":"RAFT_SHADOW_FAIL response"); }
        catch(System.Exception e){Report("RAFT_SHADOW_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
