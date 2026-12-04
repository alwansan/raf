// Isolated source-derived readable mesh draw helper. Never a game scene or fix claim.
// Call only after verifying exact runtime prefab edges and source mip oracle collection.
// Original pixel payload is written to runner-private app storage, never logcat.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

public static class Wm01DirectSourceRaster {
    const int Size=128,Layer=30;
    static readonly int[] Ordinals=Enumerable.Range(0,17).ToArray();
    static readonly Vector3[] Directions={new Vector3(1,1,-2),new Vector3(-2,1,1)};
    [Serializable] public sealed class Frame {public string label,sha256;public int bytes;}
    [Serializable] public sealed class View {public int view;public List<Frame> frames=new List<Frame>();}
    [Serializable] public sealed class Row {
        public int material_ordinal;
        public bool canonical_mesh,canonical_material,canonical_shader,single_ordered_slot,readable,binding_unchanged,renderer_restored,forward_path;
        public List<View> views=new List<View>();
    }
    [Serializable] public sealed class Receipt {
        public string status="INCONCLUSIVE",phase="entry",run_id,material_bundle_sha256,mesh_bundle_sha256,input_sha256,backend,device_family,unity_version,format="RGBA8_LINEAR",failure_category;
        public bool android_player,isolated_layer,diagnostic_lighting_restored,targets_released;
        public int guest_api,width=Size,height=Size;
        public List<Row> rows=new List<Row>();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("WM01 raster gate");}
    static string Sha(byte[] b){using(var s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static bool Finite(float x){return !Single.IsNaN(x)&&!Single.IsInfinity(x);}
    static bool Bound(Bounds b){return Finite(b.center.x)&&Finite(b.center.y)&&Finite(b.center.z)&&Finite(b.extents.x)&&Finite(b.extents.y)&&Finite(b.extents.z)&&b.extents.magnitude>.001f&&b.extents.magnitude<1e5f;}
    static Frame Capture(Camera camera,RenderTexture target,Texture2D cpu,Stream file,string label){
        camera.Render();var old=RenderTexture.active;
        try{
            RenderTexture.active=target;
            cpu.ReadPixels(new Rect(0,0,Size,Size),0,0,false);cpu.Apply(false,false);
            var c=cpu.GetPixels32();Need(c.Length==Size*Size);
            var raw=new byte[c.Length*4];
            for(int i=0;i<c.Length;i++){int j=4*i;raw[j]=c[i].r;raw[j+1]=c[i].g;raw[j+2]=c[i].b;raw[j+3]=c[i].a;}
            file.Write(raw,0,raw.Length);
            return new Frame{label=label,bytes=raw.Length,sha256=Sha(raw)};
        }finally{RenderTexture.active=old;}
    }
    static bool Binding(MeshFilter f,MeshRenderer r,Mesh mesh,Material mat,Shader sh){
        return f!=null&&r!=null&&f.gameObject==r.gameObject&&f.sharedMesh==mesh&&r.sharedMaterials.Length==1&&r.sharedMaterial==mat&&mat.shader==sh&&mesh.isReadable;
    }
    public static Receipt Observe(string root,string run,string materialSha,string meshSha,string inputSha,string family,Mesh[] meshes,Material[] materials,Shader shader){
        var q=new Receipt{run_id=run,material_bundle_sha256=materialSha,mesh_bundle_sha256=meshSha,input_sha256=inputSha,
            backend=SystemInfo.graphicsDeviceType.ToString(),device_family=family,unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android};
        GameObject cameraObject=null,lightObject=null,rootObject=null;Camera cam=null;RenderTexture target=null;Texture2D cpu=null;MeshFilter filter=null;MeshRenderer renderer=null;
        var oldSun=RenderSettings.sun;var oldFog=RenderSettings.fog;var oldAmbient=RenderSettings.ambientMode;var oldColor=RenderSettings.ambientLight;var oldReflection=RenderSettings.reflectionIntensity;var oldLights=QualitySettings.pixelLightCount;
        var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
        string path=Path.Combine(root,"direct-raster-captures.rgba"),tmp=path+".tmp";bool wrote=false;
        try{
            q.phase="environment";
            using(var version=new AndroidJavaClass("android.os.Build$VERSION"))q.guest_api=version.GetStatic<int>("SDK_INT");
            Need(q.android_player&&q.guest_api==30&&q.backend=="Vulkan"&&family=="lavapipe"&&q.unity_version=="2021.3.45f2");
            Need(meshes!=null&&materials!=null&&meshes.Length==17&&materials.Length==17&&meshes.All(m=>m!=null&&m.isReadable&&m.subMeshCount==1)&&meshes.Distinct().Count()==14&&materials.All(m=>m!=null&&m.shader==shader)&&materials.Distinct().Count()==4);
            Need(shader!=null&&shader.isSupported&&shader.passCount==4&&shader.GetPropertyCount()==16&&!File.Exists(path)&&!File.Exists(tmp));
            Need(!UnityEngine.Object.FindObjectsOfType<Renderer>().Any(x=>x.gameObject.layer==Layer));
            Need(!UnityEngine.Object.FindObjectsOfType<Light>().Any(x=>x.enabled&&(x.cullingMask&(1<<Layer))!=0));
            q.isolated_layer=true;q.phase="setup";
            QualitySettings.pixelLightCount=1;RenderSettings.fog=false;
            LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);RenderSettings.reflectionIntensity=0;
            lightObject=new GameObject("WM01 diagnostic sun");var sun=lightObject.AddComponent<Light>();
            sun.type=LightType.Directional;sun.intensity=2;sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=1<<Layer;sun.shadows=LightShadows.None;sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
            rootObject=new GameObject("WM01 diagnostic original asset");rootObject.layer=Layer;
            filter=rootObject.AddComponent<MeshFilter>();renderer=rootObject.AddComponent<MeshRenderer>();renderer.enabled=false;
            renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=false;renderer.lightProbeUsage=LightProbeUsage.Off;renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
            cameraObject=new GameObject("WM01 isolated camera");cam=cameraObject.AddComponent<Camera>();cam.enabled=false;
            cam.orthographic=true;cam.aspect=1;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(0,0,0,1);cam.cullingMask=1<<Layer;
            cam.allowHDR=false;cam.allowMSAA=false;cam.useOcclusionCulling=false;cam.renderingPath=RenderingPath.Forward;
            target=new RenderTexture(Size,Size,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear){antiAliasing=1,useMipMap=false,autoGenerateMips=false};
            Need(target.Create()&&target.IsCreated());cam.targetTexture=target;cpu=new Texture2D(Size,Size,TextureFormat.RGBA32,false,true);
            q.phase="capture";
            using(var file=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
                for(int k=0;k<Ordinals.Length;k++){
                    var m=meshes[k];var mat=materials[k];var row=new Row{material_ordinal=Ordinals[k]};q.rows.Add(row);
                    filter.sharedMesh=m;renderer.sharedMaterials=new[]{mat};
                    row.canonical_mesh=filter.sharedMesh==m;row.canonical_material=renderer.sharedMaterial==mat;row.canonical_shader=mat.shader==shader;
                    row.single_ordered_slot=m.subMeshCount==1&&renderer.sharedMaterials.Length==1;row.readable=m.isReadable;
                    Need(Binding(filter,renderer,m,mat,shader)&&row.single_ordered_slot&&!renderer.enabled);
                    var bound=renderer.bounds;Need(Bound(bound));float rad=bound.extents.magnitude;
                    cam.orthographicSize=rad*1.25f;cam.nearClipPlane=Mathf.Max(.001f,rad*.01f);cam.farClipPlane=rad*10+1;
                    row.binding_unchanged=true;row.forward_path=true;
                    for(int v=0;v<Directions.Length;v++){
                        var view=new View{view=v};row.views.Add(view);
                        cam.transform.position=bound.center+Directions[v].normalized*(rad*3+1);cam.transform.LookAt(bound.center,Vector3.up);
                        Need(!renderer.enabled&&Binding(filter,renderer,m,mat,shader));
                        view.frames.Add(Capture(cam,target,cpu,file,"empty0"));
                        renderer.enabled=true;
                        view.frames.Add(Capture(cam,target,cpu,file,"draw"));
                        row.binding_unchanged&=Binding(filter,renderer,m,mat,shader);
                        view.frames.Add(Capture(cam,target,cpu,file,"repeat"));
                        row.binding_unchanged&=Binding(filter,renderer,m,mat,shader);
                        row.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;
                        renderer.enabled=false;view.frames.Add(Capture(cam,target,cpu,file,"empty1"));
                        row.binding_unchanged&=Binding(filter,renderer,m,mat,shader);
                    }
                    row.renderer_restored=!renderer.enabled&&Binding(filter,renderer,m,mat,shader);
                    Need(row.binding_unchanged&&row.renderer_restored&&row.forward_path);
                    filter.sharedMesh=null;renderer.sharedMaterials=new Material[0];
                }
                Need(file.Length==136L*Size*Size*4);file.Flush();
            }
            File.Move(tmp,path);wrote=true;q.phase="release";
        }catch(Exception e){q.failure_category=e.GetType().Name;}
        finally{
            try{
                if(renderer!=null){renderer.enabled=false;renderer.sharedMaterials=new Material[0];}
                if(filter!=null)filter.sharedMesh=null;if(cam!=null)cam.targetTexture=null;
                if(target!=null){target.Release();UnityEngine.Object.Destroy(target);}
                if(cpu!=null)UnityEngine.Object.Destroy(cpu);
                if(rootObject!=null){rootObject.SetActive(false);UnityEngine.Object.Destroy(rootObject);}
                if(cameraObject!=null)UnityEngine.Object.Destroy(cameraObject);
                if(lightObject!=null){lightObject.SetActive(false);UnityEngine.Object.Destroy(lightObject);}
                q.targets_released=true;
            }catch(Exception e){if(String.IsNullOrEmpty(q.failure_category))q.failure_category=e.GetType().Name;}
            try{
                RenderSettings.sun=oldSun;RenderSettings.fog=oldFog;RenderSettings.ambientMode=oldAmbient;RenderSettings.ambientLight=oldColor;RenderSettings.reflectionIntensity=oldReflection;QualitySettings.pixelLightCount=oldLights;
                LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;
                q.diagnostic_lighting_restored=RenderSettings.sun==oldSun&&RenderSettings.fog==oldFog&&RenderSettings.ambientMode==oldAmbient&&RenderSettings.ambientLight==oldColor&&RenderSettings.reflectionIntensity==oldReflection&&QualitySettings.pixelLightCount==oldLights&&LightmapSettings.lightmapsMode==oldMode&&LightmapSettings.lightmaps.SequenceEqual(oldMaps);
            }catch(Exception e){if(String.IsNullOrEmpty(q.failure_category))q.failure_category=e.GetType().Name;}
            if(!wrote&&File.Exists(tmp))try{File.Delete(tmp);}catch(Exception){}
        }
        if(wrote&&q.rows.Count==17&&q.isolated_layer&&q.targets_released&&q.diagnostic_lighting_restored&&String.IsNullOrEmpty(q.failure_category)){
            q.status="OBSERVED_DIRECT_SOURCE_ISOLATED_DRAW_ATTEMPTS";q.phase="complete";
        }
        return q;
    }
}


public sealed partial class Wm01AndroidNativeRuntime {
    partial void RunDirectRaster(string root,Input c,Receipt r,AssetBundle pack,Material[] materials,Shader shader){
        Need(c.direct_bindings.Sum(x=>x.source_instances)==1771);
        var meshes=new Mesh[17];var mats=new Material[17];var seen=new HashSet<GameObject>();
        for(int i=0;i<17;i++){
            var x=c.direct_bindings[i];
            Need(x.mesh>=0&&x.mesh<15&&x.material>=0&&x.material<5&&x.source_instances>0);
            var prefab=pack.LoadAsset<GameObject>("wm01_binding"+i);
            var m=pack.LoadAsset<Mesh>("wm01_mesh"+x.mesh);var mat=materials[x.material];
            Need(prefab!=null&&seen.Add(prefab)&&!prefab.activeSelf&&m!=null&&m.isReadable&&m.subMeshCount==1);
            var f=prefab.GetComponent<MeshFilter>();var rr=prefab.GetComponent<MeshRenderer>();
            Need(f!=null&&rr!=null&&f.sharedMesh==m&&!rr.enabled&&rr.sharedMaterials.Length==1&&rr.sharedMaterial==mat&&mat.shader==shader);
            meshes[i]=m;mats[i]=mat;
        }
        Mark("runtime_direct_binding_edges");
        var q=Wm01DirectSourceRaster.Observe(root,r.run_id,r.bundle_sha256,r.bundle_sha256,r.input_sha256,r.device_family,meshes,mats,shader);
        r.direct_raster_receipt_json=JsonUtility.ToJson(q);
        Mark("runtime_direct_raster_receipt");
    }
}
