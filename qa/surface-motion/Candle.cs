using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=96;
    Camera cam;
    Mesh mesh;
    RenderTexture rt;
    Texture2D reader;
    Texture2D Solid(Color v) {
        var t=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        t.SetPixels(new[]{v,v,v,v}); t.Apply(false,true);
        return t;
    }
    Color[] Draw(Material mat,int pass,float uniformWaterScale=1f) {
        // WaterMaterials.OnWaterRender: (offset.x, water.y, offset.y, UniformWaterScale).
        var properties=new MaterialPropertyBlock();
        properties.SetVector("_SurfaceOffset",new Vector4(0,0,0,uniformWaterScale));
        using(var commands=new CommandBuffer()) {
            commands.DrawMesh(mesh,Matrix4x4.identity,mat,0,pass,properties);
            cam.AddCommandBuffer(CameraEvent.AfterEverything,commands);
            try { cam.Render(); }
            finally { cam.RemoveCommandBuffer(CameraEvent.AfterEverything,commands); }
        }
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Changes(Color[] a,Color[] b) {
        int count=0;
        for(int i=0;i<a.Length;i++) {
            Vector3 d=new Vector3(a[i].r-b[i].r,a[i].g-b[i].g,a[i].b-b[i].b);
            if(float.IsNaN(d.sqrMagnitude)||float.IsInfinity(d.sqrMagnitude))throw new System.Exception();
            if(d.sqrMagnitude>1e-8f) count++;
        }
        return count;
    }
    bool Test(int id) {
        var shader=Resources.Load<Shader>("D"+id);
        if(!shader || !shader.isSupported) {Debug.Log("RAFT_SURFMOVE_FAIL shader "+id);return false;}
        var m=new Material(shader);
        int pass=m.FindPass("Depth");
        if(pass<0)pass=m.FindPass("DEPTH");
        Debug.Log("RAFT_SURFMOVE_RGB "+id+" "+m.passCount+" "+(pass+1));
        if(pass<0)return false;
        m.EnableKeyword("_PROJECTION_GRID_OFF");
        m.EnableKeyword("_WATER_FRONT");
        m.EnableKeyword("_WATER_OVERLAYS");
        m.EnableKeyword("_WAVES_FFT");
        m.SetFloat("_Cull",0);
        // Keep the serialized tile inverses and detail fade. At this distance
        // none of the four displacement bands should be faded out.
        var zero=Solid(Color.clear);
        var shift=Solid(new Color(.22f,.12f,.14f,0));
        string[] maps={"_GlobalDisplacementMap","_GlobalDisplacementMap1","_GlobalDisplacementMap2","_GlobalDisplacementMap3"};
        foreach(string map in maps)m.SetTexture(map,zero);
        cam.Render();
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var clear=reader.GetPixels();
        var baseline=Draw(m,pass);
        int coverage=Changes(clear,baseline);
        Debug.Log("RAFT_SURFMOVE_RGB "+id+" 4 "+coverage);
        bool ok=coverage>0 && coverage<N*N;
        for(int i=0;i<4;i++){
            m.SetTexture(maps[i],shift);
            int muted=Changes(baseline,Draw(m,pass,0f));
            int moved=Changes(baseline,Draw(m,pass));
            m.SetTexture(maps[i],zero);
            int drift=Changes(baseline,Draw(m,pass));
            Debug.Log("RAFT_SURFMOVE_RGB "+id+" "+i+" "+moved+" "+drift+" "+muted);
            ok &= moved>0 && drift==0 && muted==0;
        }
        return ok;
    }
    void Start() {
        try {
            if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
                throw new System.Exception();
            rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
            cam=new GameObject("Offscreen").AddComponent<Camera>();
            cam.enabled=false;cam.cullingMask=0;cam.targetTexture=rt;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.25f,.5f,.75f,1);
            cam.orthographic=true;cam.orthographicSize=1.6f;cam.aspect=1;
            cam.transform.position=new Vector3(0,2,-2);cam.transform.LookAt(Vector3.zero);
            mesh=new Mesh();
            mesh.vertices=new[]{new Vector3(-.8f,0,-.8f),new Vector3(-.8f,0,.8f),new Vector3(.8f,0,.8f),new Vector3(.8f,0,-.8f)};
            mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
            bool both=Test(2408)&Test(2428);
            Debug.Log(both?"RAFT_SURFMOVE_PASS vulkan linear":"RAFT_SURFMOVE_FAIL response");
        } catch(System.Exception){Debug.Log("RAFT_SURFMOVE_FAIL setup");}
    }
}
