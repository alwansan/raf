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
        if(!shader || !shader.isSupported) {Debug.Log("RAFT_EXCLUDE_FAIL shader "+id);return false;}
        var m=new Material(shader);
        // WaterRenderer.Render uses pass 0; RenderVolumes selects 1 when available.
        if(m.passCount!=2)return false;
        int volumePass=m.passCount==1?0:1;
        const int pass=0;
        if(id==862){
            m.EnableKeyword("_WAVES_FFT");
            m.SetTexture("_SubtractiveMask",Solid(Color.clear));
            m.SetVector("_WaterId",new Vector4(8,16,3.5f/256f,0));
        }
        m.SetVector("_WaterTileSizeInv",new Vector4(.0055f,.055f,.0016f,.00055f));
        m.SetFloat("_DetailFadeFactor",2);
        var zero=Solid(Color.clear);

        string[] maps={"_GlobalDisplacementMap","_GlobalDisplacementMap1","_GlobalDisplacementMap2","_GlobalDisplacementMap3"};
        foreach(string map in maps)m.SetTexture(map,zero);
        cam.Render();
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        var clear=reader.GetPixels();
        var baseline=Draw(m,pass);
        var volume=Draw(m,volumePass);
        int volumeCoverage=Changes(clear,volume);
        int coverage=Changes(clear,baseline);
        Debug.Log("RAFT_EXCLUDE_STAGE coverage "+coverage+" "+volumeCoverage);
        if(volumeCoverage!=coverage)return false;
        if(coverage<=0 || coverage>=N*N)return false;
        // Use the unbounded draw as the visible reference. The extra texture
        // must be present only in the bounded fragment configuration.
        m.EnableKeyword("_BOUNDED_WATER");
        var include=Solid(new Color(8,-1,2,0));
        var other=Solid(new Color(2,-1,2,0));
        var shared=Solid(new Color(10,-1,2,0));
        var outside=Solid(new Color(8,2,3,0));
        var bypass=Solid(new Color(8,-1,2,1));
        Texture2D[] add={other,include,outside,shared,shared,include,include,shared};
        Texture2D[] sub={zero,zero,zero,other,include,outside,bypass,zero};
        bool ok=true;
        for(int i=0;i<add.Length;i++){
            m.SetTexture("_AdditiveMask",add[i]);
            m.SetTexture("_SubtractiveMask",sub[i]);
            var result=Draw(m,pass);
            bool discard=i==0 || i==2 || i==4;
            int mismatch=Changes(discard?clear:baseline,result);
            mismatch+=Changes(volume,Draw(m,volumePass));
            int removed=Changes(baseline,result);
            m.SetTexture("_AdditiveMask",include);
            m.SetTexture("_SubtractiveMask",zero);
            int drift=Changes(baseline,Draw(m,pass));
            drift+=Changes(volume,Draw(m,volumePass));
            Debug.Log("RAFT_EXCLUDE_RGB "+(i+1)+" "+removed+" "+mismatch+" "+drift);
            ok &= mismatch==0 && drift==0 && removed==(discard?coverage:0);
        }
        return ok;
    }
    void Start() {
        Debug.Log("RAFT_EXCLUDE_STAGE pair");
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
            bool both=Test(862);
            Debug.Log(both?"RAFT_EXCLUDE_PASS vulkan linear":"RAFT_EXCLUDE_FAIL response");
        } catch(System.Exception){Debug.Log("RAFT_EXCLUDE_FAIL setup");}
    }
}
