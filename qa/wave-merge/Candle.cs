using UnityEngine;
using UnityEngine.Rendering;
public class Candle : MonoBehaviour {
    void Report(string msg){
        Debug.Log(msg);
        try { System.IO.File.AppendAllText(System.IO.Path.Combine(Application.persistentDataPath,"merge.txt"),msg+"\n"); }
        catch(System.IO.IOException){} catch(System.UnauthorizedAccessException){}
    }
    const int N=64;
    Camera cam;
    RenderTexture rt;
    Texture2D reader;
    Mesh quad;
    readonly Color[] bands={
        new Color(.125f,.25f,0,0),new Color(-.0625f,.125f,.125f,0),
        new Color(.0625f,-.125f,.25f,0),new Color(.125f,.0625f,-.25f,0)
    };
    Texture2D Solid(Color color){
        var tex=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        tex.SetPixels(new[]{color,color,color,color});tex.Apply();
        return tex;
    }
    bool Check(int id,Material m,int phase,float height,float scale){
        cam.transform.position=new Vector3(0,height,0);
        var block=new MaterialPropertyBlock();
        block.SetVector("_SurfaceOffset",new Vector4(0,0,0,scale));
        block.SetVector("_WaterTileSizeInv",new Vector4(.125f,.0625f,.03125f,.015625f));
        block.SetFloat("_DetailFadeFactor",2);
        using(var cmd=new CommandBuffer()){
            cmd.ClearRenderTarget(true,true,Color.clear);
            cmd.DrawMesh(quad,Matrix4x4.identity,m,0,0,block);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,cmd);
            try{cam.Render();}finally{cam.RemoveCommandBuffer(CameraEvent.AfterEverything,cmd);}
        }
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        Color[] pixels=reader.GetPixels();
        // The four quad corners are equidistant, so all vertices have the
        // same attenuation and no interpolation approximation is needed.
        float distance=Mathf.Sqrt(height*height+8);
        Color expected=bands[3];
        for(int band=0;band<3;band++){
            float weight=1-Mathf.Clamp01((distance/(8<<band)-1)*2);
            if(weight>=.05f)expected+=bands[band]*weight;
        }
        expected*=scale;expected.a=1;
        int covered=0,bad=0;
        foreach(var pixel in pixels){
            if(pixel.Equals(Color.clear))continue;
            covered++;
            Vector4 delta=pixel-expected;
            if(!(delta.sqrMagnitude<.000004f))bad++;
        }
        Report("RAFT_MERGE_RGB "+id+" "+phase+" "+covered+" "+bad);
        return covered==1024 && bad==0;
    }
    bool Test(){
        if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)return false;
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
        bool ok=true;
        foreach(int id in new[]{2413,2418}){
            Shader shader=Resources.Load<Shader>("D"+id);
            if(!shader || !shader.isSupported)return false;
            var m=new Material(shader);
            for(int i=0;i<4;i++)m.SetTexture("_GlobalDisplacementMap"+(i==0?"":i.ToString()),Solid(bands[i]));
            ok &= Check(id,m,0,4,1);
            ok &= Check(id,m,1,10,1);
            ok &= Check(id,m,2,20,1);
            ok &= Check(id,m,3,40,1);
            ok &= Check(id,m,4,60,1);
            ok &= Check(id,m,5,4,0);
            ok &= Check(id,m,6,4,2);
        }
        return ok;
    }
    System.Collections.IEnumerator Start(){
        Application.runInBackground=true;
        Report("RAFT_MERGE_STAGE start");
        yield return null;
        try { Report(Test()?"RAFT_MERGE_PASS vulkan linear":"RAFT_MERGE_FAIL response"); }
        catch(System.Exception e){Report("RAFT_MERGE_FAIL "+e.GetType().Name.ToLowerInvariant());}
    }
}
