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
    Material water;
    MaterialPropertyBlock props;
    RenderTexture copy;
    Color[] Read(RenderTexture target){
        RenderTexture.active=target;
        reader.ReadPixels(new Rect(0,0,N,N),0,0);
        RenderTexture.active=null;
        return reader.GetPixels();
    }
    Color[] Frame(Color background,bool enabled,Color[] expectedClear) {
        bool explicitCopy=expectedClear!=null;
        cam.backgroundColor=background;
        if(explicitCopy){
            // Capture the clear-only frame outside the camera command list. A Blit
            // inside the list can change the active color/depth attachments.
            cam.Render();
            Graphics.Blit(rt,copy);
            int badCopy=Changes(expectedClear,Read(copy));
            Debug.Log("RAFT_CMDWATER_RGB 8 "+badCopy);
            if(badCopy!=0)throw new System.InvalidOperationException();
            props.SetTexture("_RefractionTex",copy);
        }
        const CameraEvent evt=CameraEvent.BeforeImageEffectsOpaque;
        using(var cmd=new CommandBuffer()){
            if(enabled){
                // WaterRenderer.RenderWaterBeforeImageEffectsOpaque: targets 2,5 and passes 0,1.
                cmd.SetGlobalVector("_WorldSpaceLightPos0",new Vector4(0,1,0,0));
                cmd.SetGlobalColor("_LightColor0",Color.white);
                if(!explicitCopy){
                    cmd.SetRenderTarget(BuiltinRenderTextureType.CameraTarget,BuiltinRenderTextureType.ResolvedDepth);
                    cmd.DrawMesh(mesh,Matrix4x4.identity,water,0,0,props);
                }
                // Control uses the camera's already-bound color and depth pair.
                cmd.DrawMesh(mesh,Matrix4x4.identity,water,0,1,props);
                cam.AddCommandBuffer(evt,cmd);
            }
            try {cam.Render();}
            finally {if(enabled)cam.RemoveCommandBuffer(evt,cmd);}
        }
        return Read(rt);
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
        if(!shader || !shader.isSupported) {Debug.Log("RAFT_CMDWATER_FAIL shader "+id);return false;}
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
        if(pass!=1 || m.passCount!=3)return false;
        water=m;
        copy=new RenderTexture(N,N,0,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear);
        copy.Create();
        props=new MaterialPropertyBlock();
        props.SetVector("_SurfaceOffset",new Vector4(0,0,0,1));
        props.SetVector("_WaterId",new Vector4(2,4,1.5f/256f,0));
        Matrix4x4 vp=cam.projectionMatrix*cam.worldToCameraMatrix;
        props.SetMatrix("_WaterProjectorVP",vp);
        props.SetMatrix("_PlanarReflectionProj",Matrix4x4.TRS(new Vector3(.5f,.5f,0),Quaternion.identity,new Vector3(.5f,.5f,1))*vp);
        props.SetFloat("_PlanarReflectionMipBias",0);
        cam.depthTextureMode=DepthTextureMode.Depth;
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
        Debug.Log("RAFT_CMDWATER_RGB "+covered+" "+response+" "+unstable+" "+drift);
        return covered>0 && covered<N*N && response>0 && unstable==0 && drift==0;
    }
    System.Collections.IEnumerator Start() {
        var frames=new Color[8][];
        bool original=false;
        Color a=new Color(.12f,.3f,.62f,1),b=new Color(.8f,.18f,.09f,1);
        for(int i=0;i<8;i++){
            yield return null;
            try {
                if(i==0)Init();
                stage="frame"+i;
                bool useB=i==1||i==3||i==6;
                frames[i]=Frame(useB?b:a,i>=2,i>=5?frames[useB?1:0]:null);
                if(i==4){
                    Debug.Log("RAFT_CMDWATER_STAGE original");
                    original=Check(frames[2],frames[3],frames[0],frames[1],frames[4]);
                }
                if(i==7){
                    Debug.Log("RAFT_CMDWATER_STAGE control");
                    bool control=Check(frames[5],frames[6],frames[0],frames[1],frames[7]);
                    Debug.Log("RAFT_CMDWATER_RGB 7 "+Changes(frames[2],frames[5])+" "+Changes(frames[3],frames[6]));
                    int maskMismatch=0;
                    for(int k=0;k<2;k++)for(int j=0;j<N*N;j++){
                        Color clear=frames[k][j];
                        Vector4 originalDelta=frames[2+k][j]-clear,controlDelta=frames[5+k][j]-clear;
                        originalDelta.w=controlDelta.w=0;
                        if((originalDelta.sqrMagnitude>1e-6f)!=(controlDelta.sqrMagnitude>1e-6f))maskMismatch++;
                    }
                    Debug.Log("RAFT_CMDWATER_RGB 9 "+maskMismatch);
                    bool ok=original && control && maskMismatch==0;
                    Debug.Log(ok?"RAFT_CMDWATER_PASS vulkan linear":"RAFT_CMDWATER_FAIL response");
                }
            } catch(System.Exception e) {
                Debug.Log("RAFT_CMDWATER_FAIL "+stage+" "+e.GetType().Name.ToLowerInvariant());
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
