// Private four-pass import harness. VariantCollection admission is not execution.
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
 [Serializable] public class FullVariant {public string[] keywords;}
 [Serializable] public class FullPass {public string mode;public FullVariant[] variants;}
 [Serializable] public class FullProjectedItem {public string name,blob,sha;}
 [Serializable] public class FullConfig {public string run_id,sha;public FullPass[] passes;public FullProjectedItem[] projected_variants;}
 [Serializable] public class FullBaseConfig {public string run_id,routed_sha,marker_sha;public string[] names;}
 [Serializable] public class FullPassReceipt {public string mode;public int requested,admitted,rejected,duplicate,contained;}
 [Serializable] public class FullReceipt {
   public string run_id,phase="initial",failure_category="";public int shader_errors,shader_passes,properties,captures,typed_clones,actual_forward_views;
   public int single_pass_imports,four_pass_imports;
   public bool source_instancing,unchanged_material_keywords,original_guid_identity;
   public List<FullPassReceipt> passes=new List<FullPassReceipt>();
 }
 static string FullKeywords(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static PassType FullPassType(string name){
   switch(name){
     case "ForwardBase":return PassType.ForwardBase;
     case "ForwardAdd":return PassType.ForwardAdd;
     case "Deferred":return PassType.Deferred;
     case "ShadowCaster":return PassType.ShadowCaster;
     default:throw new InvalidOperationException("GT full candidate pass");
   }
 }
 // Keep the shared single-pass import helper unchanged. This one private
 // diagnostic clone must carry all four serialized pass states.
 static Shader ImportFullNoAdd(string root,string priv,FullProjectedItem item){
   Need(item.name=="noadd"||item.name=="multiUniform"||item.name=="multiEnvelope"||item.name=="multiSwap"||item.name=="fullSwap"||item.name=="fullClone");
   byte[] raw=File.ReadAllBytes(Path.Combine(priv,item.blob));Need(Sha(raw)==item.sha);
   string rel="Assets/GTDraw/Full/"+item.name+".shader";
   string dst=AssetPath(root,rel);Directory.CreateDirectory(Path.GetDirectoryName(dst));Need(!File.Exists(dst));
   File.WriteAllBytes(dst,raw);
   AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var shader=AssetDatabase.LoadAssetAtPath<Shader>(rel);
   Need(shader!=null&&shader.isSupported&&shader.passCount==4&&ShaderErrors(shader)==0);
   return shader;
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var x=JsonUtility.FromJson<FullConfig>(File.ReadAllText(Path.Combine(priv,"full-candidate-config.json")));
   var b=JsonUtility.FromJson<FullBaseConfig>(File.ReadAllText(Path.Combine(priv,"engine-route-config.json")));
   Need(x.run_id==cfg.run_id&&b.run_id==cfg.run_id&&x.passes.Length==4&&x.passes.Select(p=>p.variants.Length).SequenceEqual(new[]{16,13,8,4}));
   Need(mesh!=null&&source!=null&&source.shader.passCount==4&&source.enableInstancing&&ObjectId(source.shader,cfg.shader_guid,4800000));
   var fr=new FullReceipt{run_id=cfg.run_id,shader_passes=source.shader.passCount,properties=source.shader.GetPropertyCount(),
      source_instancing=source.enableInstancing,original_guid_identity=true,unchanged_material_keywords=true};
   Need(fr.properties==35&&!source.shaderKeywords.Intersect(b.names).Any());
   var keywords=FullKeywords(source);var originalShader=source.shader;
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   Need(source!=null&&mesh!=null&&source.shader==originalShader);
   var mats=new Dictionary<string,Material>();Material marker=null;RenderTexture rt=null;ShaderVariantCollection collection=null;
   int oldPixelLights=QualitySettings.pixelLightCount;var oldSun=RenderSettings.sun;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;bool oldFog=RenderSettings.fog;
   try{
     fr.phase="marker_import";
     string root=Directory.GetParent(Application.dataPath).FullName;
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     Need(x.projected_variants.Select(i=>i.name).SequenceEqual(new[]{"base","meter","swapped","envelope","singleUniform","noadd","multiUniform","multiEnvelope","multiSwap","fullSwap","fullClone"}));
     var markerShader=ImportContextShader(root,priv,"marker.shader.bytes",b.marker_sha,"Assets/GTDraw/Full/Marker.shader");
     marker=new Material(markerShader);marker.renderQueue=source.renderQueue;marker.enableInstancing=source.enableInstancing;
     foreach(var item in x.projected_variants){
       fr.phase="import_"+item.name;
       bool four=item.name=="noadd"||item.name=="multiUniform"||item.name=="multiEnvelope"||item.name=="multiSwap"||item.name=="fullSwap"||item.name=="fullClone";
       var sh=four?ImportFullNoAdd(root,priv,item):ImportContextShader(root,priv,item.blob,item.sha,"Assets/GTDraw/Full/"+item.name+".shader");
       if(four)fr.four_pass_imports++;else fr.single_pass_imports++;
       fr.phase="clone_"+item.name;
       var m=TypedTapClone(source,sh,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,item.name=="meter"||item.name=="singleUniform"||item.name=="multiUniform");
       Need(count==cfg.tap_expected_properties&&m.enableInstancing);mats.Add(item.name,m);fr.typed_clones++;
     }
     var all=mats.Values.Concat(new[]{marker}).ToArray();
     var snapshots=all.ToDictionary(m=>m,m=>FullKeywords(m));
     Need(all.All(m=>!m.shaderKeywords.Intersect(b.names).Any()));
     fr.phase="collection";
     Need(fr.single_pass_imports==5&&fr.four_pass_imports==6);
     collection=new ShaderVariantCollection();
     foreach(var pass in x.passes){
       var pr=new FullPassReceipt{mode=pass.mode,requested=pass.variants.Length};
       foreach(var row in pass.variants){
         try{
           Need(row.keywords!=null&&row.keywords.Distinct().Count()==row.keywords.Length);
           var v=new ShaderVariantCollection.ShaderVariant(source.shader,FullPassType(pass.mode),row.keywords);
           if(collection.Add(v)){pr.admitted++;if(collection.Contains(v))pr.contained++;}
           else pr.duplicate++;
         }catch(ArgumentException){pr.rejected++;}
       }
       fr.passes.Add(pr);
     }
     // No player or bundle build. Collection admission alone cannot prove a
     // runtime route. Independently draw full vs already proved base shader.
     fr.phase="camera_setup";
     var go=new GameObject("GT full candidate mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;
     var cam=new GameObject("GT full candidate camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     var light=new GameObject("GT full directional").AddComponent<Light>();light.type=LightType.Directional;light.intensity=3;light.renderMode=LightRenderMode.ForcePixel;
     light.color=Color.white;light.cullingMask=1<<30;light.shadows=LightShadows.None;light.transform.rotation=Quaternion.Euler(40,25,0);
     RenderSettings.sun=light;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     rend.lightmapIndex=-1;rend.lightmapScaleOffset=new Vector4(1,1,0,0);
     var extras=new Light[2];Vector3[] positions={new Vector3(1,2,-1),new Vector3(-1,.5f,2)};
     for(int i=0;i<extras.Length;i++){
       var e=new GameObject("GT full vertex point "+i).AddComponent<Light>();extras[i]=e;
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
         string p=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         fr.phase="capture";
         Capture(cam,rend,null,rt,p+"clear.f32");
         Capture(cam,rend,marker,rt,p+"marker.f32");
         Capture(cam,rend,mats["envelope"],rt,p+"envelope.f32");
         Capture(cam,rend,mats["base"],rt,p+"base.f32");
         TapMode(mats["meter"],0);Capture(cam,rend,mats["meter"],rt,p+"meter-normal.f32");
         TapMode(mats["meter"],1);Capture(cam,rend,mats["meter"],rt,p+"meter-tag.f32");
         Capture(cam,rend,mats["swapped"],rt,p+"swapped.f32");
         Capture(cam,rend,source,rt,p+"full.f32");
         Capture(cam,rend,mats["noadd"],rt,p+"noadd.f32");
         Capture(cam,rend,source,rt,p+"repeat.f32");
         foreach(string side in new[]{"single","multi"}){
           var meter=mats[side+"Uniform"];
           TapMode(meter,0);Capture(cam,rend,meter,rt,p+side+"-normal.f32");
           TapMode(meter,1);Capture(cam,rend,meter,rt,p+side+"-tag.f32");
           TapMode(meter,2);Capture(cam,rend,meter,rt,p+side+"-slots.f32");
         }
         Capture(cam,rend,mats["multiEnvelope"],rt,p+"multi-envelope.f32");
         Capture(cam,rend,mats["multiSwap"],rt,p+"multi-swap.f32");
         Capture(cam,rend,mats["fullSwap"],rt,p+"full-swap.f32");
         Capture(cam,rend,mats["fullClone"],rt,p+"full-clone.f32");fr.captures+=20;
         Need(cam.actualRenderingPath==RenderingPath.Forward);fr.actual_forward_views++;
         fr.unchanged_material_keywords &= FullKeywords(source)==keywords&&source.enableInstancing&&
            all.All(m=>FullKeywords(m)==snapshots[m]&&m.enableInstancing);
       }
     }
     fr.phase="final_checks";
     fr.shader_errors=ShaderErrors(source.shader)+all.Sum(m=>ShaderErrors(m.shader));
     fr.original_guid_identity=source.shader==originalShader&&ObjectId(source.shader,cfg.shader_guid,4800000);
     Need(fr.shader_errors==0&&fr.unchanged_material_keywords&&fr.original_guid_identity&&fr.captures==360&&fr.actual_forward_views==18);
     r.rendered_views=views.Length;
     fr.phase="complete";
   }catch(Exception e){fr.failure_category=e.GetType().Name;throw;}
   finally{
     File.WriteAllText(Path.Combine(priv,"full-candidate-editor.json"),JsonUtility.ToJson(fr));
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     foreach(var m in mats.Values.Concat(new[]{marker}))if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     QualitySettings.pixelLightCount=oldPixelLights;RenderSettings.sun=oldSun;
     if(collection!=null)UnityEngine.Object.DestroyImmediate(collection);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
   }
 }
}
#endif
