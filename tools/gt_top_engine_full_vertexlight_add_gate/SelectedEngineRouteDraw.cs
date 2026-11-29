// Isolated actual camera ForwardAdd controls; no original source bytes.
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
 [Serializable] public class AddItem {public string name,blob,sha;}
 [Serializable] public class AddConfig {public string run_id,source_sha;public string[] names;public AddItem[] shaders;}
 [Serializable] public class AddReceipt {
   public string run_id;public int captures,typed_clones,shader_errors,actual_forward_views;
   public bool source_instancing,unchanged_material_keywords,source_guid_identity,source_material_unchanged;
 }
 static string AddKeywords(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static Shader ImportFour(string root,string priv,AddItem item){
   byte[] raw=File.ReadAllBytes(Path.Combine(priv,item.blob));Need(Sha(raw)==item.sha);
   string rel="Assets/GTDraw/Add/"+item.name+".shader",dst=AssetPath(root,rel);
   Directory.CreateDirectory(Path.GetDirectoryName(dst));Need(!File.Exists(dst));
   File.WriteAllBytes(dst,raw);AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var s=AssetDatabase.LoadAssetAtPath<Shader>(rel);
   Need(s!=null&&s.isSupported&&s.passCount==4&&ShaderErrors(s)==0);return s;
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var ac=JsonUtility.FromJson<AddConfig>(File.ReadAllText(Path.Combine(priv,"forwardadd-config.json")));
   Need(ac.run_id==cfg.run_id&&ac.names.Length==9&&ac.shaders.Select(x=>x.name).SequenceEqual(new[]{"noadd","marker","tag","meter"}));
   Need(mesh!=null&&source!=null&&source.shader.passCount==4&&source.enableInstancing&&ObjectId(source.shader,cfg.shader_guid,4800000));
   Need(!source.shaderKeywords.Intersect(ac.names).Any());string originalKeys=AddKeywords(source);
   var srcShader=source.shader;string root=Directory.GetParent(Application.dataPath).FullName;
   string sourcePath=AssetPath(root,AssetDatabase.GetAssetPath(source));
   string matHash=Sha(File.ReadAllBytes(sourcePath));
   Need(Sha(File.ReadAllBytes(AssetPath(root,cfg.shader_path)))==ac.source_sha);
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(source!=null&&source.shader==srcShader&&mesh!=null);
   var ar=new AddReceipt{run_id=cfg.run_id,source_instancing=source.enableInstancing,unchanged_material_keywords=true};
   var clones=new List<Material>();RenderTexture rt=null;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapsMode.NonDirectional;bool oldFog=RenderSettings.fog;
   int oldLights=QualitySettings.pixelLightCount;
   try{
     oldMode=LightmapSettings.lightmapsMode;
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     foreach(var item in ac.shaders){
       var s=ImportFour(root,priv,item);var m=TypedTapClone(source,s,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,item.name=="meter");
       Need(count==cfg.tap_expected_properties&&m.enableInstancing&&!m.shaderKeywords.Intersect(ac.names).Any());
       clones.Add(m);ar.typed_clones++;
     }
     string[] keys=clones.Select(AddKeywords).ToArray();
     QualitySettings.pixelLightCount=4;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     var go=new GameObject("GT add selected mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;rend.lightmapIndex=-1;
     var cam=new GameObject("GT add camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     var sun=new GameObject("GT add primary").AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=2;
     sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=1<<30;sun.shadows=LightShadows.None;
     sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
     var extra=new GameObject("GT add secondary").AddComponent<Light>();extra.enabled=false;
     extra.renderMode=LightRenderMode.ForcePixel;extra.color=new Color(.4f,.8f,.6f,1);extra.intensity=1;
     extra.cullingMask=1<<30;extra.shadows=LightShadows.None;extra.range=radius*8+1;extra.spotAngle=100;
     extra.transform.position=new Vector3(1,1,-2).normalized*(radius*3+.01f);extra.transform.LookAt(Vector3.zero);
     string[] scenarios={"baseline","vertex","point","spot","restored"};
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int s=0;s<scenarios.Length;s++){
       extra.enabled=false;extra.type=s==3?LightType.Spot:LightType.Point;
       QualitySettings.pixelLightCount=s==1?1:4;
       extra.renderMode=s==1?LightRenderMode.ForceVertex:LightRenderMode.ForcePixel;extra.enabled=s>=1&&s<=3;
       for(int v=0;v<views.Length;v++){
         cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
         string p=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         Capture(cam,rend,null,rt,p+"clear.f32");Capture(cam,rend,source,rt,p+"full.f32");
         Capture(cam,rend,clones[0],rt,p+"noadd.f32");Capture(cam,rend,clones[1],rt,p+"marker.f32");
         Capture(cam,rend,clones[2],rt,p+"tag.f32");
         var meter=clones[3];TapMode(meter,0);Capture(cam,rend,meter,rt,p+"meter.f32");
         for(int i=1;i<=13;i++){
           TapMode(meter,i);Capture(cam,rend,meter,rt,p+"meter-"+i+".f32");
         }
         TapMode(meter,0);Capture(cam,rend,meter,rt,p+"meter-repeat.f32");ar.captures+=20;
         Need(cam.actualRenderingPath==RenderingPath.Forward);ar.actual_forward_views++;
         ar.unchanged_material_keywords &= AddKeywords(source)==originalKeys&&clones.Select(AddKeywords).SequenceEqual(keys)&&source.enableInstancing&&clones.All(m=>m.enableInstancing);
       }
     }
     ar.source_guid_identity=source.shader==srcShader&&ObjectId(srcShader,cfg.shader_guid,4800000);
     ar.source_material_unchanged=Sha(File.ReadAllBytes(sourcePath))==matHash;
     ar.shader_errors=ShaderErrors(srcShader)+clones.Sum(m=>ShaderErrors(m.shader));
     Need(ar.captures==300&&ar.actual_forward_views==15&&ar.shader_errors==0&&ar.source_guid_identity&&ar.source_material_unchanged&&ar.unchanged_material_keywords);
     r.rendered_views=views.Length;File.WriteAllText(Path.Combine(priv,"forwardadd-editor.json"),JsonUtility.ToJson(ar));
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;QualitySettings.pixelLightCount=oldLights;
     foreach(var m in clones)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
   }
 }
}
#endif
