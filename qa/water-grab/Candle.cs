using UnityEngine;
using UnityEngine.Rendering;

public class Candle : MonoBehaviour
{
    const int N=96;
    string stage="init";
    Camera cam;
    Mesh mesh;
    RenderTexture rt;
    Texture2D reader;
    Texture2D Solid(Color v) {
        var t=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
        t.SetPixels(new[]{v,v,v,v}); t.Apply(false,true);
        return t;
    }
    MeshRenderer surface;
    Color[] Frame(Color background,bool enabled) {
        surface.enabled=enabled;
        cam.backgroundColor=background;
        cam.Render();
        RenderTexture.active=rt;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    int Changes(Color[] a,Color[] b) {
        int count=0;
        for(int i=0;i<a.Length;i++) {
            Vector3 d=new Vector3(a[i].r-b[i].r,a[i].g-b[i].g,a[i].b-b[i].b);
            if(float.IsNaN(d.sqrMagnitude)||float.IsInfinity(d.sqrMagnitude))throw new System.ArithmeticException();
            if(d.sqrMagnitude>1e-8f) count++;
        }
        return count;
    }
    bool Setup(int id) {
        stage="load";
        var shader=Resources.Load<Shader>("D"+id);
        if(!shader || !shader.isSupported) {Debug.Log("RAFT_GRAB_FAIL shader "+id);return false;}
        var m=new Material(shader);
        int pass=m.FindPass("FORWARD");
        if(pass<0)return false;
        m.EnableKeyword("DIRECTIONAL");
        m.EnableKeyword("_PROJECTION_GRID_OFF");
        m.EnableKeyword("_WATER_FRONT");
        m.EnableKeyword("_WATER_OVERLAYS");
        m.EnableKeyword("_WAVES_FFT");
        m.SetFloat("_Cull",0);
        // Keep the serialized tile inverses and detail fade. At this distance
        // none of the four displacement bands should be faded out.
        stage="bindings";
        var zero=Solid(Color.clear);
        var normal=Solid(new Color(.5f,.5f,1,1));
        foreach(string suffix in new[]{"","1","2","3"}){
            m.SetTexture("_GlobalDisplacementMap"+suffix,zero);
            m.SetTexture("_GlobalNormalMap"+suffix,normal);
        }
        m.SetTexture("_LocalDiffuseMap",zero);
        m.SetTexture("_FoamMap",zero);
        m.SetTexture("_FoamNormalMap",normal);
        m.SetTexture("_FoamTex",zero);
        // Supply valid finite background depth at ten world units.
        float near=cam.nearClipPlane,far=cam.farClipPlane;
        float depth=(1f-near/10f)/(1f-near/far);
        if(SystemInfo.usesReversedZBuffer)depth=1f-depth;
        m.SetTexture("_WaterlessDepthTexture",Solid(new Color(depth,depth,depth,1)));
        m.SetColor("_ReflectionColor",Color.white);
        m.SetFloat("_SrcBlend",1);
        m.SetFloat("_DstBlend",0);
        m.SetTexture("_PlanarReflectionTex",Texture2D.blackTexture);
        // Leave _RefractionTex unbound: only the named GrabPass can supply it.
        var obj=new GameObject("Water");
        obj.layer=8;
        obj.AddComponent<MeshFilter>().sharedMesh=mesh;
        surface=obj.AddComponent<MeshRenderer>();
        surface.sharedMaterial=m;
        var props=new MaterialPropertyBlock();
        props.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        props.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
        Matrix4x4 vp=cam.projectionMatrix*cam.worldToCameraMatrix;
        props.SetMatrix("_WaterProjectorVP",vp);
        props.SetMatrix("_PlanarReflectionProj",Matrix4x4.TRS(new Vector3(.5f,.5f,0),Quaternion.identity,new Vector3(.5f,.5f,1))*vp);
        props.SetFloat("_PlanarReflectionMipBias",0);
        surface.SetPropertyBlock(props);
        cam.cullingMask=1<<8;
        cam.renderingPath=RenderingPath.Forward;
        var sun=new GameObject("Sun").AddComponent<Light>();
        sun.type=LightType.Directional;
        sun.transform.rotation=Quaternion.Euler(60,20,0);
        return true;
    }
    bool Check(Color[] a,Color[] b,Color[] clearA,Color[] clearB,Color[] repeat){
        int covered=0,response=0,unstable=0;
        for(int i=0;i<a.Length;i++){
            Vector4 da=a[i]-clearA[i],db=b[i]-clearB[i],delta=a[i]-b[i];
            da.w=db.w=delta.w=0;
            float total=da.sqrMagnitude+db.sqrMagnitude+delta.sqrMagnitude;
            if(float.IsNaN(total)||float.IsInfinity(total))throw new System.ArithmeticException();
            bool inside=da.sqrMagnitude>1e-6f;
            if(inside!=(db.sqrMagnitude>1e-6f))unstable++;
            if(!inside)continue;
            covered++;
            if(delta.sqrMagnitude>1e-6f)response++;
        }
        int drift=Changes(a,repeat);
        Debug.Log("RAFT_GRAB_RGB "+covered+" "+response+" "+unstable+" "+drift);
        return covered>0 && covered<N*N && response>0 && unstable==0 && drift==0;
    }
    System.Collections.IEnumerator Start() {
        var frames=new Color[5][];
        Color a=new Color(.12f,.3f,.62f,1),b=new Color(.8f,.18f,.09f,1);
        for(int i=0;i<5;i++){
            yield return null;
            try {
                if(i==0)Init();
                stage="frame"+i;
                frames[i]=Frame(i==1||i==3?b:a,i>=2);
                if(i==4){
                    bool ok=Check(frames[2],frames[3],frames[0],frames[1],frames[4]);
                    Debug.Log(ok?"RAFT_GRAB_PASS vulkan linear":"RAFT_GRAB_FAIL response");
                }
            } catch(System.Exception e) {
                Debug.Log("RAFT_GRAB_FAIL "+stage+" "+e.GetType().Name.ToLowerInvariant());
                yield break;
            }
        }
    }
    void Init() {
            if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan || QualitySettings.activeColorSpace!=ColorSpace.Linear)
                throw new System.Exception();
            rt=new RenderTexture(N,N,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
            reader=new Texture2D(N,N,TextureFormat.RGBAFloat,false,true);
            cam=new GameObject("Offscreen").AddComponent<Camera>();
            cam.enabled=false;cam.cullingMask=0;cam.targetTexture=rt;
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.25f,.5f,.75f,1);
            cam.orthographic=false;cam.fieldOfView=60;cam.aspect=1;
            cam.nearClipPlane=.1f;cam.farClipPlane=100f;
            cam.transform.position=new Vector3(0,2,-2);cam.transform.LookAt(Vector3.zero);
            mesh=new Mesh();
            mesh.vertices=new[]{new Vector3(-.8f,0,-.8f),new Vector3(-.8f,0,.8f),new Vector3(.8f,0,.8f),new Vector3(.8f,0,-.8f)};
            mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
            if(!Setup(2408))throw new System.InvalidOperationException();
    }
}
