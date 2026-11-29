// Authored independent shadow receiver controls; private original shader data.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
public static partial class SelectedArrayUnity {
 [Serializable] public class ShadowItem {public string name,blob,sha;}
 [Serializable] public class ShadowConfig {public string run_id,source_sha;public string[] names;public ShadowItem[] shaders;}
 [Serializable] public class ShadowReceipt {
   public string run_id;public int captures,typed_clones,shader_errors;
   public bool source_instancing,unchanged_material_keywords,source_guid_identity,source_material_unchanged;
   public bool shadow_only_caster,receiver_enabled,supports_shadows;
 }
 static string ShadowKeywords(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static Shader ImportShadowFour(string root,string priv,ShadowItem item){
   byte[] raw=File.ReadAllBytes(Path.Combine(priv,item.blob));Need(Sha(raw)==item.sha);
   string rel="Assets/GTDraw/Shadow/"+item.name+".shader",dst=AssetPath(root,rel);
   Directory.CreateDirectory(Path.GetDirectoryName(dst));Need(!File.Exists(dst));
   File.WriteAllBytes(dst,raw);AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var s=AssetDatabase.LoadAssetAtPath<Shader>(rel);
   Need(s!=null&&s.isSupported&&s.passCount==4&&ShaderErrors(s)==0);return s;
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var sc=JsonUtility.FromJson<ShadowConfig>(File.ReadAllText(Path.Combine(priv,"shadow-config.json")));
   Need(sc.run_id==cfg.run_id&&sc.names.Length==4&&sc.shaders.Select(x=>x.name).SequenceEqual(new[]{"meter","marker"}));
   Need(mesh!=null&&source!=null&&source.shader.passCount==4&&source.enableInstancing&&ObjectId(source.shader,cfg.shader_guid,4800000));
   Need(SystemInfo.supportsShadows&&!source.shaderKeywords.Intersect(sc.names).Any());
   string originalKeys=ShadowKeywords(source);var srcShader=source.shader;
   string root=Directory.GetParent(Application.dataPath).FullName;
   string sourcePath=AssetPath(root,AssetDatabase.GetAssetPath(source));string matHash=Sha(File.ReadAllBytes(sourcePath));
   Need(Sha(File.ReadAllBytes(AssetPath(root,cfg.shader_path)))==sc.source_sha);
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(source!=null&&source.shader==srcShader&&mesh!=null);
   var sr=new ShadowReceipt{run_id=cfg.run_id,source_instancing=source.enableInstancing,unchanged_material_keywords=true,
       supports_shadows=SystemInfo.supportsShadows};
   var clones=new List<Material>();Material receiver=null;RenderTexture rt=null;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
   var oldAmbient=RenderSettings.ambientMode;var oldColor=RenderSettings.ambientLight;float oldReflection=RenderSettings.reflectionIntensity;
   bool oldFog=RenderSettings.fog;int oldLights=QualitySettings.pixelLightCount;
   var oldShadows=QualitySettings.shadows;var oldRes=QualitySettings.shadowResolution;
   int oldCascades=QualitySettings.shadowCascades;float oldDistance=QualitySettings.shadowDistance;
   try{
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     foreach(var item in sc.shaders){
       var s=ImportShadowFour(root,priv,item);
       var m=TypedTapClone(source,s,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,true);
       Need(count==cfg.tap_expected_properties&&m.enableInstancing&&!m.shaderKeywords.Intersect(sc.names).Any());
       TapMode(m,0);clones.Add(m);sr.typed_clones++;
     }
     string[] keys=clones.Select(ShadowKeywords).ToArray();
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     QualitySettings.pixelLightCount=4;QualitySettings.shadows=ShadowQuality.All;
     QualitySettings.shadowResolution=ShadowResolution.High;QualitySettings.shadowCascades=0;QualitySettings.shadowDistance=radius*25+5;
     RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);
     RenderSettings.reflectionIntensity=0;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     var go=new GameObject("GT source shadow-only mesh");go.layer=30;
     go.transform.position=Vector3.up*radius*1.5f-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var caster=go.AddComponent<MeshRenderer>();
     caster.shadowCastingMode=ShadowCastingMode.ShadowsOnly;caster.receiveShadows=false;caster.lightmapIndex=-1;
     var plane=GameObject.CreatePrimitive(PrimitiveType.Plane);plane.name="GT independent receiver";plane.layer=30;
     plane.transform.localScale=Vector3.one*(radius*1.6f);
     var pr=plane.GetComponent<MeshRenderer>();pr.shadowCastingMode=ShadowCastingMode.Off;pr.receiveShadows=true;pr.lightmapIndex=-1;
     var standard=Shader.Find("Standard");Need(standard!=null&&standard.isSupported&&ShaderErrors(standard)==0);
     receiver=new Material(standard);receiver.SetColor("_Color",new Color(.65f,.65f,.65f,1));
     receiver.SetFloat("_Metallic",0);receiver.SetFloat("_Glossiness",0);pr.sharedMaterial=receiver;
     sr.shadow_only_caster=caster.shadowCastingMode==ShadowCastingMode.ShadowsOnly;
     sr.receiver_enabled=pr.enabled&&pr.receiveShadows&&pr.shadowCastingMode==ShadowCastingMode.Off;
     var cam=new GameObject("GT shadow receiver camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     cam.orthographicSize=radius*3.5f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*25+5;
     var light=new GameObject("GT shadow light").AddComponent<Light>();
     light.type=LightType.Directional;light.intensity=1.5f;light.color=Color.white;light.renderMode=LightRenderMode.ForcePixel;
     light.cullingMask=1<<30;light.shadows=LightShadows.Hard;light.shadowStrength=1;
     light.shadowBias=.025f;light.shadowNormalBias=.05f;light.shadowNearPlane=Mathf.Max(.01f,radius*.02f);
     light.range=radius*12+1;light.transform.position=new Vector3(.5f,4f,-.5f)*radius;
     light.transform.LookAt(Vector3.zero);RenderSettings.sun=light;
     string[] scenarios={"directional","point"};
     Vector3[] views={new Vector3(1,4,-2),new Vector3(-2,3,-1),new Vector3(0,4,2)};
     for(int s=0;s<scenarios.Length;s++){
       light.type=s==0?LightType.Directional:LightType.Point;RenderSettings.sun=s==0?light:null;
       for(int v=0;v<views.Length;v++){
         cam.transform.position=views[v].normalized*(radius*8+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
         string p=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         Capture(cam,caster,null,rt,p+"clear.f32");Capture(cam,caster,source,rt,p+"full.f32");
         for(int m=0;m<clones.Count;m++){
           string label=m==0?"meter":"marker";var mat=clones[m];
           TapMode(mat,0);Capture(cam,caster,mat,rt,p+label+".f32");
           for(int k=1;k<=4;k++){TapMode(mat,k);Capture(cam,caster,mat,rt,p+label+"-"+k+".f32");}
           TapMode(mat,0);Capture(cam,caster,mat,rt,p+label+"-repeat.f32");
         }
         sr.captures+=14;
         sr.unchanged_material_keywords &= ShadowKeywords(source)==originalKeys&&clones.Select(ShadowKeywords).SequenceEqual(keys)&&source.enableInstancing&&clones.All(m=>m.enableInstancing);
       }
     }
     sr.source_guid_identity=source.shader==srcShader&&ObjectId(srcShader,cfg.shader_guid,4800000);
     sr.source_material_unchanged=Sha(File.ReadAllBytes(sourcePath))==matHash;
     sr.shader_errors=ShaderErrors(srcShader)+ShaderErrors(standard)+clones.Sum(m=>ShaderErrors(m.shader));
     Need(sr.captures==84&&sr.shader_errors==0&&sr.source_guid_identity&&sr.source_material_unchanged&&sr.unchanged_material_keywords);
     r.rendered_views=views.Length;File.WriteAllText(Path.Combine(priv,"shadow-editor.json"),JsonUtility.ToJson(sr));
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     RenderSettings.ambientMode=oldAmbient;RenderSettings.ambientLight=oldColor;RenderSettings.reflectionIntensity=oldReflection;
     QualitySettings.pixelLightCount=oldLights;QualitySettings.shadows=oldShadows;QualitySettings.shadowResolution=oldRes;
     QualitySettings.shadowCascades=oldCascades;QualitySettings.shadowDistance=oldDistance;
     foreach(var m in clones)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     if(receiver!=null)UnityEngine.Object.DestroyImmediate(receiver);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
   }
 }
}
#endif
