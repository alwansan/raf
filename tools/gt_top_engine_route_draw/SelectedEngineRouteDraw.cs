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
 [Serializable] public class EngineRouteReceipt {
   public string run_id;public int shader_errors,typed_clones,captures;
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
   string root=Directory.GetParent(Application.dataPath).FullName;
   var er=new EngineRouteReceipt{run_id=cfg.run_id,source_keyword_projection_empty=true,unchanged_material_keywords=true};
   Need(!source.shaderKeywords.Intersect(x.names).Any());
   var sourceKeywords=KeywordSnapshot(source);
   // The exact persistent imported assets survive scene creation. Construct
   // all transient clones only afterwards, as established in the G5 controls.
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   Need(source!=null&&mesh!=null);
   var mats=new Dictionary<int,Material>();Material routed=null,marker=null;
   Texture2D lm=null;RenderTexture rt=null;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;bool oldFog=RenderSettings.fog;
   var snapshots=new Dictionary<Material,string>();
   try {
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     var routedShader=ImportContextShader(root,priv,"engine.shader.bytes",x.routed_sha,"Assets/GTDraw/Engine/Routed.shader");
     var markerShader=ImportContextShader(root,priv,"marker.shader.bytes",x.marker_sha,"Assets/GTDraw/Engine/Marker.shader");
     routed=TypedTapClone(source,routedShader,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,false);
     Need(count==cfg.tap_expected_properties);er.typed_clones++;
     marker=new Material(markerShader);marker.renderQueue=source.renderQueue;marker.enableInstancing=false;
     foreach(var item in x.oracles){
       var s=ImportContextShader(root,priv,item.blob,item.sha,"Assets/GTDraw/Engine/Oracle"+item.mask+".shader");
       var m=TypedTapClone(source,s,tex,cfg.selected_property,cfg.tap_expected_properties,out count,false);
       Need(count==cfg.tap_expected_properties);mats.Add(item.mask,m);er.typed_clones++;
     }
     var all=mats.Values.Concat(new[]{routed,marker}).ToArray();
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
     var light=new GameObject("GT route directional").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1;
     light.color=Color.white;light.cullingMask=1<<30;light.shadows=LightShadows.None;light.transform.rotation=Quaternion.Euler(40,25,0);
     RenderSettings.sun=light;RenderSettings.fog=false;
     lm=RouteSolid(new Color(.5f,.5f,.5f,1));LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     string[] scenarios={"baseline","lightmap","restored"};
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int s=0;s<scenarios.Length;s++){
       LightmapSettings.lightmaps=s==1?new[]{new LightmapData{lightmapColor=lm}}:new LightmapData[0];
       rend.lightmapIndex=s==1?0:-1;rend.lightmapScaleOffset=new Vector4(1,1,0,0);
       for(int v=0;v<views.Length;v++){
         cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
         string prefix=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         Capture(cam,rend,null,rt,prefix+"clear.f32");
         Capture(cam,rend,marker,rt,prefix+"marker.f32");
         Capture(cam,rend,routed,rt,prefix+"routed.f32");
         foreach(var item in x.oracles)Capture(cam,rend,mats[item.mask],rt,prefix+"oracle-"+item.mask+".f32");
         Capture(cam,rend,routed,rt,prefix+"repeat.f32");er.captures+=12;
         er.unchanged_material_keywords &= KeywordSnapshot(source)==sourceKeywords &&
           all.All(m=>KeywordSnapshot(m)==snapshots[m]);
       }
     }
     er.shader_errors=all.Sum(m=>ShaderErrors(m.shader));
     Need(er.shader_errors==0&&er.unchanged_material_keywords);
     r.rendered_views=views.Length;
     File.WriteAllText(Path.Combine(priv,"engine-route-editor.json"),JsonUtility.ToJson(er));
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     foreach(var m in mats.Values.Concat(new[]{routed,marker}))if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     if(lm!=null)UnityEngine.Object.DestroyImmediate(lm);
   }
 }
}
#endif
