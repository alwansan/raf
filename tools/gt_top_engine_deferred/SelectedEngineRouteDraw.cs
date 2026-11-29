// Actual built-in deferred GBuffer snapshots before lighting; authored harness only.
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
 [Serializable] public class DeferredItem {public string name,blob,sha;}
 [Serializable] public class DeferredConfig {public string run_id,source_sha;public string[] names;public DeferredItem[] shaders;}
 [Serializable] public class DeferredReceipt {
   public string run_id,phase,failure_category,orthographic_control_path,perspective_control_path,last_actual_path;
   public int renders,captures,typed_clones,shader_errors=-1,GBuffer_copies_per_render,supported_render_target_count,calibration_renders,non_deferred_renders;
   public bool source_instancing,unchanged_material_keywords,source_guid_identity,source_material_unchanged,actual_deferred_path_all_renders;
 }
 static string DeferredKeywords(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static Shader ImportDeferredFour(string root,string priv,DeferredItem item){
   byte[] raw=File.ReadAllBytes(Path.Combine(priv,item.blob));Need(Sha(raw)==item.sha);
   string rel="Assets/GTDraw/Deferred/"+item.name+".shader",dst=AssetPath(root,rel);
   Directory.CreateDirectory(Path.GetDirectoryName(dst));Need(!File.Exists(dst));
   File.WriteAllBytes(dst,raw);AssetDatabase.ImportAsset(rel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var s=AssetDatabase.LoadAssetAtPath<Shader>(rel);
   Need(s!=null&&s.isSupported&&s.passCount==4&&ShaderErrors(s)==0);return s;
 }
 static void DeferredRead(RenderTexture rt,string path){
   var old=RenderTexture.active;RenderTexture.active=rt;
   var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
   try{
     read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);read.Apply(false,false);
     using(var output=new BinaryWriter(new FileStream(path,FileMode.CreateNew,FileAccess.Write)))
       foreach(var p in read.GetPixels()){output.Write(p.r);output.Write(p.g);output.Write(p.b);output.Write(p.a);}
   }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}
 }
 static void DeferredCapture(Camera cam,MeshRenderer rend,Material m,RenderTexture[] planes,RenderTexture final,string prefix,DeferredReceipt dr){
   rend.enabled=m!=null;if(m!=null)rend.sharedMaterial=m;
   cam.Render();dr.renders++;
   dr.last_actual_path=cam.actualRenderingPath.ToString();
   if(cam.actualRenderingPath!=RenderingPath.DeferredShading){dr.non_deferred_renders++;dr.actual_deferred_path_all_renders=false;Need(false);}
   for(int i=0;i<planes.Length;i++){DeferredRead(planes[i],prefix+"-g"+i+".f32");dr.captures++;}
   DeferredRead(final,prefix+"-final.f32");dr.captures++;
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var dr=new DeferredReceipt{run_id=cfg.run_id,phase="config",supported_render_target_count=SystemInfo.supportedRenderTargetCount,
      actual_deferred_path_all_renders=true,unchanged_material_keywords=true};
   try {
   var dc=JsonUtility.FromJson<DeferredConfig>(File.ReadAllText(Path.Combine(priv,"deferred-config.json")));
   Need(dc.run_id==cfg.run_id&&dc.names.Length==3&&dc.shaders.Select(x=>x.name).SequenceEqual(new[]{"meter","marker"}));
   Need(mesh!=null&&source!=null&&source.shader.passCount==4&&source.enableInstancing&&ObjectId(source.shader,cfg.shader_guid,4800000));
   Need(SystemInfo.supportedRenderTargetCount>=4&&!source.shaderKeywords.Intersect(dc.names).Any());
   string originalKeys=DeferredKeywords(source);var srcShader=source.shader;
   string root=Directory.GetParent(Application.dataPath).FullName;
   string sourcePath=AssetPath(root,AssetDatabase.GetAssetPath(source)),matHash=Sha(File.ReadAllBytes(sourcePath));
   Need(Sha(File.ReadAllBytes(AssetPath(root,cfg.shader_path)))==dc.source_sha);
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(source!=null&&source.shader==srcShader&&mesh!=null);
   dr.source_instancing=source.enableInstancing;dr.phase="clone_import";
   var clones=new List<Material>();RenderTexture rt=null;var planes=new RenderTexture[4];CommandBuffer cmd=null;
   Camera cam=null;Texture2D lm=null;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
   bool oldFog=RenderSettings.fog;int oldAA=QualitySettings.antiAliasing;
   try{
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     foreach(var item in dc.shaders){
       var s=ImportDeferredFour(root,priv,item);
       var m=TypedTapClone(source,s,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,true);
       Need(count==cfg.tap_expected_properties&&m.enableInstancing&&!m.shaderKeywords.Intersect(dc.names).Any());
       TapMode(m,0);clones.Add(m);dr.typed_clones++;
     }
     string[] keys=clones.Select(DeferredKeywords).ToArray();dr.phase="camera_setup";
     QualitySettings.antiAliasing=0;RenderSettings.fog=false;
     LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     lm=new Texture2D(4,4,TextureFormat.RGBA32,false,true);
     lm.SetPixels(Enumerable.Repeat(new Color(.5f,.5f,.5f,1),16).ToArray());lm.Apply(false,false);
     var go=new GameObject("GT selected deferred mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;rend.lightmapIndex=-1;
     cam=new GameObject("GT actual deferred camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     // Unity 2021.3 orthographic projection falls back to Forward.
     // https://docs.unity3d.com/2021.3/Documentation/ScriptReference/Camera-orthographic.html
     cam.orthographic=false;cam.fieldOfView=45;cam.aspect=1;cam.cullingMask=~0;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.DeferredShading;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsNaN(radius)&&!float.IsInfinity(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     var light=new GameObject("GT deferred directional").AddComponent<Light>();light.type=LightType.Directional;
     light.intensity=1;light.renderMode=LightRenderMode.ForcePixel;light.color=Color.white;light.cullingMask=~0;
     light.shadows=LightShadows.None;light.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=light;
     // Calibrate actual paths before attaching any Deferred-only commands.
     // Only the selected mesh exists in this disposable empty scene.
     dr.phase="projection_calibration";rend.enabled=false;
     LightmapSettings.lightmaps=new LightmapData[0];
     cam.transform.position=new Vector3(1,1,-2).normalized*(radius*3+1);
     cam.transform.LookAt(Vector3.zero,Vector3.up);
     cam.orthographic=true;cam.Render();dr.calibration_renders++;dr.orthographic_control_path=cam.actualRenderingPath.ToString();
     cam.orthographic=false;cam.Render();dr.calibration_renders++;dr.perspective_control_path=cam.actualRenderingPath.ToString();
     Need(dr.orthographic_control_path=="Forward"&&dr.perspective_control_path=="DeferredShading");
     dr.phase="gbuffer_setup";
     cmd=new CommandBuffer{name="GT capture actual GBuffer before lighting"};
     var buffers=new[]{BuiltinRenderTextureType.GBuffer0,BuiltinRenderTextureType.GBuffer1,BuiltinRenderTextureType.GBuffer2,BuiltinRenderTextureType.GBuffer3};
     for(int i=0;i<planes.Length;i++){
       planes[i]=new RenderTexture(cfg.size,cfg.size,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
       Need(planes[i].Create());
       cmd.Blit(new RenderTargetIdentifier(buffers[i]),new RenderTargetIdentifier(planes[i]));dr.GBuffer_copies_per_render++;
     }
     cam.AddCommandBuffer(CameraEvent.AfterGBuffer,cmd);dr.phase="capture_matrix";
     string[] scenarios={"baseline","lightmap","restored"};
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int s=0;s<scenarios.Length;s++){
       LightmapSettings.lightmaps=s==1?new[]{new LightmapData{lightmapColor=lm}}:new LightmapData[0];
       rend.lightmapIndex=s==1?0:-1;rend.lightmapScaleOffset=new Vector4(1,1,0,0);
       for(int v=0;v<views.Length;v++){
         cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
         string p=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         DeferredCapture(cam,rend,null,planes,rt,p+"clear",dr);DeferredCapture(cam,rend,source,planes,rt,p+"full",dr);
         for(int m=0;m<clones.Count;m++){
           string label=m==0?"meter":"marker";var mat=clones[m];
           TapMode(mat,0);DeferredCapture(cam,rend,mat,planes,rt,p+label,dr);
           for(int k=1;k<=8;k++){TapMode(mat,k);DeferredCapture(cam,rend,mat,planes,rt,p+label+"-"+k,dr);}
           TapMode(mat,0);DeferredCapture(cam,rend,mat,planes,rt,p+label+"-repeat",dr);
         }
         DeferredCapture(cam,rend,null,planes,rt,p+"clear-repeat",dr);
         dr.unchanged_material_keywords &= DeferredKeywords(source)==originalKeys&&clones.Select(DeferredKeywords).SequenceEqual(keys)&&source.enableInstancing&&clones.All(m=>m.enableInstancing);
       }
     }
     dr.phase="final_controls";
     dr.source_guid_identity=source.shader==srcShader&&ObjectId(srcShader,cfg.shader_guid,4800000);
     dr.source_material_unchanged=Sha(File.ReadAllBytes(sourcePath))==matHash;
     dr.shader_errors=ShaderErrors(srcShader)+clones.Sum(m=>ShaderErrors(m.shader));
     Need(dr.calibration_renders==2&&dr.non_deferred_renders==0&&dr.renders==207&&dr.captures==1035&&dr.shader_errors==0&&dr.source_guid_identity&&dr.source_material_unchanged&&dr.unchanged_material_keywords&&dr.actual_deferred_path_all_renders);
     r.rendered_views=views.Length;dr.phase="complete";
   }finally{
     if(cmd!=null){if(cam!=null)cam.RemoveCommandBuffer(CameraEvent.AfterGBuffer,cmd);cmd.Release();}
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;QualitySettings.antiAliasing=oldAA;
     foreach(var m in clones)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     foreach(var p in planes)if(p!=null){p.Release();UnityEngine.Object.DestroyImmediate(p);}
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     if(lm!=null)UnityEngine.Object.DestroyImmediate(lm);
   }
   }catch(Exception e){dr.failure_category=e.GetType().Name;throw;}
   finally{File.WriteAllText(Path.Combine(priv,"deferred-editor.json"),JsonUtility.ToJson(dr));}
 }
}
#endif
