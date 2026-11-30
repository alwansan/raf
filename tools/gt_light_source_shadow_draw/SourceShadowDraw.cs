// Authored receiver and counterfactual controls. The source Light is the
// exact imported component, never a replacement or duplicate. Do not save.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UObject=UnityEngine.Object;

public static partial class GTPrivateLightImport {
    [Serializable] public class SourceShadowInput {public string run_id,id;public int size,views,light_type;}
    [Serializable] public class SourceShadowReceipt {
        public string run_id,commitment_sha256,status="INCONCLUSIVE",phase="environment",failure_category,backend,color_space;
        public bool private_guard,identity_exact,supports_shadows,shader_supported,source_restored,transform_restored,isolation_restored,global_settings_restored;
        public int captures,isolated_lights,isolated_renderers,isolated_other_components,shader_errors;
    }
    static void ShadowCapture(Camera cam,RenderTexture rt,string label,SourceShadowReceipt r){
        cam.Render();
        var old=RenderTexture.active;RenderTexture.active=rt;var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
        try{
            read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
            using(var writer=new BinaryWriter(new FileStream(Path.Combine(FreshPrivate,label+".f32"),FileMode.CreateNew,FileAccess.Write)))
                foreach(var c in read.GetPixels()){writer.Write(c.r);writer.Write(c.g);writer.Write(c.b);writer.Write(c.a);}
        }finally{RenderTexture.active=old;UObject.DestroyImmediate(read);}
        r.captures++;
    }
    static bool ShadowFinite(Vector3 v){
        return !Single.IsNaN(v.x)&&!Single.IsNaN(v.y)&&!Single.IsNaN(v.z)&&!Single.IsInfinity(v.x)&&!Single.IsInfinity(v.y)&&!Single.IsInfinity(v.z);
    }
    static void ObserveSourceShadowDraw(string guid,Dictionary<string,UObject> found){
        var r=new SourceShadowReceipt{run_id=FreshExpected.run_id,commitment_sha256=FreshDigest,private_guard=true,
             backend=SystemInfo.graphicsDeviceType.ToString(),color_space=QualitySettings.activeColorSpace.ToString()};
        Light source=null;string initialJson=null;Matrix4x4 initialWorld=Matrix4x4.identity;
        bool initialEnabled=false,globalTouched=false;LightShadows initialShadows=LightShadows.None;
        var restore=new List<Action>();var checks=new List<Func<bool>>();var made=new List<GameObject>();
        Material material=null;RenderTexture rt=null;
        var ambientMode=RenderSettings.ambientMode;var ambientColor=RenderSettings.ambientLight;
        var fog=RenderSettings.fog;var reflection=RenderSettings.reflectionIntensity;var sun=RenderSettings.sun;var sky=RenderSettings.skybox;
        var maps=LightmapSettings.lightmaps;var mapMode=LightmapSettings.lightmapsMode;
        var qualityShadows=QualitySettings.shadows;var resolution=QualitySettings.shadowResolution;
        var cascades=QualitySettings.shadowCascades;var distance=QualitySettings.shadowDistance;var pixelLights=QualitySettings.pixelLightCount;
        try{
            r.supports_shadows=SystemInfo.supportsShadows;
            FreshNeed(r.backend=="Vulkan"&&r.supports_shadows&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat));
            r.phase="identity";
            string file=Path.Combine(FreshPrivate,"source-shadow-draw.json");FreshNeed(FreshSha(file)==FreshExpected.draw);
            var spec=JsonUtility.FromJson<SourceShadowInput>(File.ReadAllText(file));
            FreshNeed(spec!=null&&spec.run_id==r.run_id&&spec.size==128&&spec.views==2&&found.TryGetValue(spec.id,out UObject o)&&o is Light);
            source=(Light)found[spec.id];r.identity_exact=Id(source,guid)==spec.id;
            FreshNeed(r.identity_exact&&source.isActiveAndEnabled&&source.shadows==LightShadows.Soft&&source.cookie==null&&(int)source.type==spec.light_type);
            initialJson=EditorJsonUtility.ToJson(source);initialWorld=source.transform.localToWorldMatrix;
            initialEnabled=source.enabled;initialShadows=source.shadows;
            r.phase="geometry";
            FreshNeed(source.type==LightType.Directional||source.type==LightType.Point||source.type==LightType.Spot);
            uint mask=unchecked((uint)source.cullingMask);FreshNeed(mask!=0);
            int layer=0;while((mask&(1u<<layer))==0)layer++;
            int layerMask=unchecked((int)(1u<<layer));
            Vector3 f=source.transform.forward.normalized,up=source.transform.up.normalized;
            FreshNeed(ShadowFinite(f)&&ShadowFinite(up)&&f.sqrMagnitude>.9f);
            Vector3 side=Vector3.Cross(up,f).normalized;FreshNeed(side.sqrMagnitude>.9f);
            float radius=4f;Vector3 center=source.transform.position;
            if(source.type!=LightType.Directional){
                float range=source.range;FreshNeed(!Single.IsInfinity(range)&&!Single.IsNaN(range)&&range>0);
                float d=Mathf.Min(range*.45f,80f);radius=Mathf.Min(d*.25f,20f);
                if(source.type==LightType.Spot)radius=Mathf.Min(radius,Mathf.Tan(Mathf.Clamp(source.spotAngle*.5f,0.1f,85f)*Mathf.Deg2Rad)*d*.32f);
                center+=f*d;
            }
            FreshNeed(ShadowFinite(center)&&center.sqrMagnitude<1e12f&&radius>=.05f&&radius<=20f);
            r.phase="isolate";
            // The source component and complete hierarchy remain in their
            // imported scene. Isolate only in-memory rendering state.
            var roots=SceneManager.GetActiveScene().GetRootGameObjects();
            foreach(var root in roots){
                foreach(var light in root.GetComponentsInChildren<Light>(true)){
                    if(light==source)continue;
                    var q=light;bool old=q.enabled;checks.Add(()=>q!=null&&q.enabled==old);
                    if(old){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_lights++;}
                }
                foreach(var renderer in root.GetComponentsInChildren<Renderer>(true)){
                    var q=renderer;bool old=q.enabled;checks.Add(()=>q!=null&&q.enabled==old);
                    if(old){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_renderers++;}
                }
                foreach(var q0 in root.GetComponentsInChildren<Terrain>(true)){
                    var q=q0;bool old=q.enabled;checks.Add(()=>q!=null&&q.enabled==old);
                    if(old){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_other_components++;}
                }
                foreach(var q0 in root.GetComponentsInChildren<Canvas>(true)){
                    var q=q0;bool old=q.enabled;checks.Add(()=>q!=null&&q.enabled==old);
                    if(old){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_other_components++;}
                }
                foreach(var q0 in root.GetComponentsInChildren<Projector>(true)){
                    var q=q0;bool old=q.enabled;checks.Add(()=>q!=null&&q.enabled==old);
                    if(old){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_other_components++;}
                }
            }
            FreshNeed(source.isActiveAndEnabled&&Id(source,guid)==spec.id&&EditorJsonUtility.ToJson(source)==initialJson);
            globalTouched=true;
            QualitySettings.pixelLightCount=4;QualitySettings.shadows=ShadowQuality.All;
            QualitySettings.shadowResolution=ShadowResolution.High;QualitySettings.shadowCascades=0;
            QualitySettings.shadowDistance=Mathf.Max(30f,radius*20+5);
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);
            RenderSettings.fog=false;RenderSettings.reflectionIntensity=0;RenderSettings.skybox=null;
            RenderSettings.sun=source.type==LightType.Directional?source:null;
            LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
            r.phase="fixture";
            var shader=Shader.Find("Standard");FreshNeed(shader!=null&&shader.isSupported);
            r.shader_supported=true;material=new Material(shader);material.SetColor("_Color",new Color(.65f,.65f,.65f,1));
            material.SetFloat("_Metallic",0);material.SetFloat("_Glossiness",0);
            var plane=GameObject.CreatePrimitive(PrimitiveType.Plane);made.Add(plane);plane.layer=layer;
            plane.transform.position=center;plane.transform.rotation=Quaternion.FromToRotation(Vector3.up,-f);
            plane.transform.localScale=Vector3.one*(radius*.2f);
            var receiver=plane.GetComponent<MeshRenderer>();receiver.sharedMaterial=material;receiver.receiveShadows=true;
            receiver.shadowCastingMode=ShadowCastingMode.Off;receiver.lightmapIndex=-1;
            var cube=GameObject.CreatePrimitive(PrimitiveType.Cube);made.Add(cube);cube.layer=layer;
            cube.transform.position=center-f*(radius*.8f);cube.transform.rotation=Quaternion.LookRotation(f,up);
            cube.transform.localScale=Vector3.one*(radius*.5f);
            var caster=cube.GetComponent<MeshRenderer>();caster.sharedMaterial=material;caster.shadowCastingMode=ShadowCastingMode.ShadowsOnly;
            caster.receiveShadows=false;caster.lightmapIndex=-1;caster.enabled=false;
            var cameraObject=new GameObject("GT authored receiver camera");made.Add(cameraObject);
            var camera=cameraObject.AddComponent<Camera>();camera.enabled=false;
            rt=new RenderTexture(spec.size,spec.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);FreshNeed(rt.Create());
            camera.targetTexture=rt;camera.clearFlags=CameraClearFlags.SolidColor;
            camera.backgroundColor=new Color(.173f,.217f,.389f,.67f);camera.cullingMask=layerMask;camera.orthographic=true;
            camera.aspect=1;camera.orthographicSize=radius*1.4f;camera.nearClipPlane=Mathf.Max(.001f,radius*.01f);
            camera.farClipPlane=radius*12+5;camera.allowHDR=true;camera.allowMSAA=false;camera.renderingPath=RenderingPath.Forward;
            var controlObject=new GameObject("GT authored positive light");made.Add(controlObject);
            var control=controlObject.AddComponent<Light>();control.enabled=false;control.type=LightType.Directional;
            controlObject.transform.rotation=Quaternion.LookRotation(f,up);controlObject.transform.position=center-f*(radius*2);
            control.cullingMask=layerMask;control.color=Color.white;control.intensity=1.5f;control.renderMode=LightRenderMode.ForcePixel;
            control.shadows=LightShadows.Hard;control.shadowStrength=1;control.shadowBias=.025f;
            control.shadowNormalBias=.05f;control.shadowNearPlane=Mathf.Max(.01f,radius*.02f);
            r.phase="capture";
            for(int v=0;v<spec.views;v++){
                camera.transform.position=center-f*(radius*4)+side*(radius*(v==0?.25f:-.45f))+up*(radius*.15f);
                camera.transform.LookAt(center,up);string prefix="view-"+v+"-";
                source.enabled=false;control.enabled=false;RenderSettings.sun=null;
                receiver.enabled=false;caster.enabled=false;ShadowCapture(camera,rt,prefix+"clear",r);
                receiver.enabled=true;ShadowCapture(camera,rt,prefix+"dark",r);
                source.enabled=initialEnabled;source.shadows=initialShadows;
                RenderSettings.sun=source.type==LightType.Directional?source:null;
                FreshNeed(source.isActiveAndEnabled&&Id(source,guid)==spec.id&&EditorJsonUtility.ToJson(source)==initialJson);
                ShadowCapture(camera,rt,prefix+"source_lit",r);
                caster.enabled=true;ShadowCapture(camera,rt,prefix+"source_shadow",r);
                source.shadows=LightShadows.None;ShadowCapture(camera,rt,prefix+"source_no_shadow",r);
                source.shadows=initialShadows;ShadowCapture(camera,rt,prefix+"source_restored",r);
                FreshNeed(EditorJsonUtility.ToJson(source)==initialJson);
                source.enabled=false;RenderSettings.sun=null;caster.enabled=false;ShadowCapture(camera,rt,prefix+"dark_repeat",r);
                control.enabled=true;RenderSettings.sun=control;ShadowCapture(camera,rt,prefix+"control_lit",r);
                caster.enabled=true;ShadowCapture(camera,rt,prefix+"control_shadow",r);
                caster.enabled=false;ShadowCapture(camera,rt,prefix+"control_repeat",r);
                control.enabled=false;source.enabled=initialEnabled;RenderSettings.sun=source.type==LightType.Directional?source:null;
            }
            r.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");
            FreshNeed(r.shader_errors==0&&r.captures==20);
            r.status="OBSERVED";
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        finally{
            string failedPhase=r.phase;
            try{
                if(source!=null&&initialJson!=null){source.shadows=initialShadows;source.enabled=initialEnabled;}
                for(int i=made.Count-1;i>=0;i--)if(made[i]!=null)UObject.DestroyImmediate(made[i]);
                if(rt!=null){rt.Release();UObject.DestroyImmediate(rt);}
                if(material!=null)UObject.DestroyImmediate(material);
                if(globalTouched){
                    LightmapSettings.lightmaps=maps;LightmapSettings.lightmapsMode=mapMode;
                    RenderSettings.sun=sun;RenderSettings.skybox=sky;RenderSettings.fog=fog;RenderSettings.reflectionIntensity=reflection;
                    RenderSettings.ambientMode=ambientMode;RenderSettings.ambientLight=ambientColor;
                    QualitySettings.pixelLightCount=pixelLights;QualitySettings.shadows=qualityShadows;
                    QualitySettings.shadowResolution=resolution;QualitySettings.shadowCascades=cascades;QualitySettings.shadowDistance=distance;
                }
                for(int i=restore.Count-1;i>=0;i--)restore[i]();
                r.source_restored=source!=null&&initialJson!=null&&EditorJsonUtility.ToJson(source)==initialJson;
                r.transform_restored=source!=null&&source.transform.localToWorldMatrix.Equals(initialWorld);
                r.isolation_restored=checks.All(q=>q());
                r.global_settings_restored=RenderSettings.sun==sun&&RenderSettings.skybox==sky&&RenderSettings.fog==fog
                    &&RenderSettings.reflectionIntensity==reflection&&RenderSettings.ambientMode==ambientMode&&RenderSettings.ambientLight==ambientColor
                    &&QualitySettings.pixelLightCount==pixelLights&&QualitySettings.shadows==qualityShadows
                    &&QualitySettings.shadowResolution==resolution&&QualitySettings.shadowCascades==cascades&&QualitySettings.shadowDistance==distance
                    &&LightmapSettings.lightmapsMode==mapMode&&LightmapSettings.lightmaps.Length==maps.Length;
                r.phase=r.status=="OBSERVED"&&r.source_restored&&r.transform_restored&&r.isolation_restored&&r.global_settings_restored?"complete":failedPhase;
            }catch(Exception e){r.phase="restore";r.status="INCONCLUSIVE";r.failure_category=e.GetType().Name;}
            if(r.phase!="complete")r.status="INCONCLUSIVE";
            File.WriteAllText(Path.Combine(FreshPrivate,"source-shadow-receipt.json"),JsonUtility.ToJson(r));
        }
    }
}
