// Authored isolated harness; source programs and assets remain private.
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
 [Serializable] public class EngineRouteItem { public int mask; public string blob,sha; }
 [Serializable] public class EngineRouteConfig {
   public string run_id,routed_sha,marker_sha;public string[] names;public int[] paired,orphan;
   public EngineRouteItem[] oracles;
 }
 [Serializable] public class VertexLightItem {public string name,blob,sha;}
 [Serializable] public class VertexLightConfig {public string run_id;public VertexLightItem[] shaders;}
 [Serializable] public class VertexLightSlotsConfig {public string run_id;public VertexLightItem[] probes;}
 [Serializable] public class VertexLightSourceConfig {public string run_id;public VertexLightItem source_uniform;}
 [Serializable] public class EngineRouteReceipt {
   public string run_id;public int shader_errors,typed_clones,captures,actual_forward_views;
   public bool source_keyword_projection_empty,unchanged_material_keywords;
 }
 static string KeywordSnapshot(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal));}
 static Texture2D RouteSolid(Color c){
   var t=new Texture2D(4,4,TextureFormat.RGBA32,false,true);t.SetPixels(Enumerable.Repeat(c,16).ToArray());t.Apply(false,false);return t;
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var x=JsonUtility.FromJson<EngineRouteConfig>(File.ReadAllText(Path.Combine(priv,"engine-route-config.json")));
   Need(x.run_id==cfg.run_id&&x.names.Length==5&&x.paired.Length==8&&x.oracles.Length==8&&x.orphan.Length==8&&
        x.paired.Distinct().Count()==8&&x.oracles.Select(o=>o.mask).SequenceEqual(x.paired));
   var vc=JsonUtility.FromJson<VertexLightConfig>(File.ReadAllText(Path.Combine(priv,"vertexlight-config.json")));
   Need(vc.run_id==x.run_id&&vc.shaders.Select(i=>i.name).SequenceEqual(new[]{"candidate","meter","swapped","envelope"}));
   var pc=JsonUtility.FromJson<VertexLightSlotsConfig>(File.ReadAllText(Path.Combine(priv,"vertexlight-slots-config.json")));
   Need(pc.run_id==x.run_id&&pc.probes.Select(i=>i.name).SequenceEqual(new[]{"slots","lighting"}));
   var sc=JsonUtility.FromJson<VertexLightSourceConfig>(File.ReadAllText(Path.Combine(priv,"vertexlight-source-uniform-config.json")));
   Need(sc.run_id==x.run_id&&sc.source_uniform.name=="sourceUniform");
   Need(source.enableInstancing&&ObjectId(source.shader,cfg.shader_guid,4800000));
   string root=Directory.GetParent(Application.dataPath).FullName;
   var er=new EngineRouteReceipt{run_id=cfg.run_id,source_keyword_projection_empty=true,unchanged_material_keywords=true};
   Need(!source.shaderKeywords.Intersect(x.names).Any());
   var sourceKeywords=KeywordSnapshot(source);
   // The exact persistent imported assets survive scene creation. Construct
   // all transient clones only afterwards, as established in the G5 controls.
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   Need(source!=null&&mesh!=null);
   var mats=new Dictionary<string,Material>();Material marker=null;
   RenderTexture rt=null;int oldPixelLights=QualitySettings.pixelLightCount;var oldSun=RenderSettings.sun;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;bool oldFog=RenderSettings.fog;
   var snapshots=new Dictionary<Material,string>();
   try {
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     var markerShader=ImportContextShader(root,priv,"marker.shader.bytes",x.marker_sha,"Assets/GTDraw/Engine/Marker.shader");
     marker=new Material(markerShader);marker.renderQueue=source.renderQueue;marker.enableInstancing=source.enableInstancing;
     foreach(var item in vc.shaders.Concat(pc.probes).Concat(new[]{sc.source_uniform})){
       var sh=ImportContextShader(root,priv,item.blob,item.sha,"Assets/GTDraw/Engine/VertexLight-"+item.name+".shader");
       var m=TypedTapClone(source,sh,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,(item.name=="meter"||item.name=="sourceUniform"));
       Need(count==cfg.tap_expected_properties&&m.enableInstancing);mats.Add(item.name,m);er.typed_clones++;
     }
     var all=mats.Values.Concat(new[]{marker}).ToArray();
     foreach(var m in all){Need(!m.shaderKeywords.Intersect(x.names).Any());snapshots.Add(m,KeywordSnapshot(m));}
     var go=new GameObject("GT selected source mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;
     var cam=new GameObject("GT route camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     var light=new GameObject("GT route directional").AddComponent<Light>();light.type=LightType.Directional;light.intensity=3;light.renderMode=LightRenderMode.ForcePixel;
     light.color=Color.white;light.cullingMask=1<<30;light.shadows=LightShadows.None;light.transform.rotation=Quaternion.Euler(40,25,0);
     RenderSettings.sun=light;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     rend.lightmapIndex=-1;rend.lightmapScaleOffset=new Vector4(1,1,0,0);
     var extras=new Light[2];
     Vector3[] positions={new Vector3(1,2,-1),new Vector3(-1,.5f,2)};
     for(int i=0;i<extras.Length;i++){
       var e=new GameObject("GT vertex point "+i).AddComponent<Light>();extras[i]=e;
       e.type=LightType.Point;e.enabled=false;e.shadows=LightShadows.None;e.cullingMask=1<<30;
       e.color=i==0?new Color(1,.4f,.2f,1):new Color(.2f,.7f,1,1);
       e.range=radius*8+1;e.transform.position=positions[i].normalized*(radius*2+.01f);
     }
     string[] scenarios={"off","vertex_a","vertex_b","pixel_a","pixel_b","restored"};
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int s=0;s<scenarios.Length;s++){
       QualitySettings.pixelLightCount=(s==3||s==4)?4:1;
       foreach(var e in extras){
         e.enabled=false;e.renderMode=(s==3||s==4)?LightRenderMode.ForcePixel:LightRenderMode.ForceVertex;
         e.intensity=(s==2||s==4)?2.5f:1f;e.enabled=s>=1&&s<=4;
       }
       for(int v=0;v<views.Length;v++){
         cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
         string prefix=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         Capture(cam,rend,null,rt,prefix+"clear.f32");
         Capture(cam,rend,marker,rt,prefix+"marker.f32");
         Capture(cam,rend,mats["envelope"],rt,prefix+"envelope.f32");
         Capture(cam,rend,mats["candidate"],rt,prefix+"candidate.f32");
         TapMode(mats["meter"],0);Capture(cam,rend,mats["meter"],rt,prefix+"meter-normal.f32");
         TapMode(mats["meter"],1);Capture(cam,rend,mats["meter"],rt,prefix+"meter-tag.f32");
         Capture(cam,rend,mats["swapped"],rt,prefix+"swapped.f32");
         Capture(cam,rend,mats["candidate"],rt,prefix+"repeat.f32");
         Capture(cam,rend,mats["slots"],rt,prefix+"slots.f32");
         Capture(cam,rend,mats["lighting"],rt,prefix+"lighting.f32");
         TapMode(mats["sourceUniform"],0);Capture(cam,rend,mats["sourceUniform"],rt,prefix+"source-normal.f32");
         TapMode(mats["sourceUniform"],1);Capture(cam,rend,mats["sourceUniform"],rt,prefix+"source-tag.f32");
         TapMode(mats["sourceUniform"],2);Capture(cam,rend,mats["sourceUniform"],rt,prefix+"source-slots.f32");er.captures+=13;
         Need(cam.actualRenderingPath==RenderingPath.Forward);er.actual_forward_views++;
         er.unchanged_material_keywords &= KeywordSnapshot(source)==sourceKeywords&&source.enableInstancing&&
            all.All(m=>KeywordSnapshot(m)==snapshots[m]&&m.enableInstancing);
       }
     }
     er.shader_errors=all.Sum(m=>ShaderErrors(m.shader));
     Need(er.shader_errors==0&&er.unchanged_material_keywords&&er.captures==234&&er.actual_forward_views==18);
     r.rendered_views=views.Length;
     File.WriteAllText(Path.Combine(priv,"vertexlight-editor.json"),JsonUtility.ToJson(er));
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     foreach(var m in mats.Values.Concat(new[]{marker}))if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     QualitySettings.pixelLightCount=oldPixelLights;RenderSettings.sun=oldSun;
   }
 }
}
#endif
