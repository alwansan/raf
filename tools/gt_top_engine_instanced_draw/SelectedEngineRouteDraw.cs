// Authored explicit command-buffer instancing harness; no original source bytes.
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
 [Serializable] public class BatchConfig {public string run_id,routed_sha,marker_sha;public string[] names;}
 [Serializable] public class BatchMeter {public string run_id,sha;}
 [Serializable] public class BatchReceipt {
   public string run_id;
   public bool source_instancing,supports_instancing,unchanged_material_keywords,settings_restored;
   public int shader_errors,typed_clones,captures,draw_commands,two_instance_commands,selected_submesh,mesh_submeshes;
 }
 static string BatchKeywords(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal));}
 static void BatchRead(Camera cam,RenderTexture rt,Mesh mesh,Material mat,Matrix4x4[] matrices,string path,BatchReceipt r){
   CommandBuffer cmd=null;
   try{
     if(mat!=null){
       Need(mat.enableInstancing&&matrices!=null&&matrices.Length>=1&&matrices.Length<=2);
       cmd=new CommandBuffer{name="GT explicit instanced draw"};
       cmd.DrawMeshInstanced(mesh,0,mat,0,matrices,matrices.Length);
       cam.AddCommandBuffer(CameraEvent.BeforeForwardOpaque,cmd);r.draw_commands++;
       if(matrices.Length==2)r.two_instance_commands++;
     }
     cam.Render();var old=RenderTexture.active;RenderTexture.active=rt;
     var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
     try{
       read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);read.Apply(false,false);
       using(var output=new BinaryWriter(new FileStream(path,FileMode.CreateNew,FileAccess.Write)))
         foreach(var p in read.GetPixels()){output.Write(p.r);output.Write(p.g);output.Write(p.b);output.Write(p.a);}
       r.captures++;
     }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}
   }finally{if(cmd!=null){cam.RemoveCommandBuffer(CameraEvent.BeforeForwardOpaque,cmd);cmd.Release();}}
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var x=JsonUtility.FromJson<BatchConfig>(File.ReadAllText(Path.Combine(priv,"engine-route-config.json")));
   var mc=JsonUtility.FromJson<BatchMeter>(File.ReadAllText(Path.Combine(priv,"engine-selfmask-config.json")));
   Need(x.run_id==cfg.run_id&&mc.run_id==cfg.run_id&&x.names.Length==5&&x.names.Contains("INSTANCING_ON"));
   Need(mesh!=null&&mesh.subMeshCount>=1&&source!=null&&source.enableInstancing&&SystemInfo.supportsInstancing);
   string originalKeywords=BatchKeywords(source);Need(!source.shaderKeywords.Intersect(x.names).Any());
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(mesh!=null&&source!=null);
   var br=new BatchReceipt{run_id=cfg.run_id,source_instancing=source.enableInstancing,supports_instancing=SystemInfo.supportsInstancing,
       unchanged_material_keywords=true,selected_submesh=0,mesh_submeshes=mesh.subMeshCount};
   Material marker=null,meter=null,normal=null;RenderTexture rt=null;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;bool oldFog=RenderSettings.fog;
   try{
     string root=Directory.GetParent(Application.dataPath).FullName;
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     var markerShader=ImportContextShader(root,priv,"marker.shader.bytes",x.marker_sha,"Assets/GTDraw/Batch/Marker.shader");
     var meterShader=ImportContextShader(root,priv,"engine-selfmask.shader.bytes",mc.sha,"Assets/GTDraw/Batch/Meter.shader");
     var normalShader=ImportContextShader(root,priv,"engine.shader.bytes",x.routed_sha,"Assets/GTDraw/Batch/Normal.shader");
     marker=new Material(markerShader);marker.enableInstancing=source.enableInstancing;marker.renderQueue=source.renderQueue;
     meter=TypedTapClone(source,meterShader,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,true);
     Need(count==cfg.tap_expected_properties);br.typed_clones++;
     normal=TypedTapClone(source,normalShader,tex,cfg.selected_property,cfg.tap_expected_properties,out count,false);
     Need(count==cfg.tap_expected_properties);br.typed_clones++;
     var all=new[]{marker,meter,normal};Need(all.All(m=>m.enableInstancing&&!m.shaderKeywords.Intersect(x.names).Any()));
     var keys=all.Select(BatchKeywords).ToArray();
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;RenderSettings.fog=false;
     var cam=new GameObject("GT explicit instance camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsNaN(radius)&&!float.IsInfinity(radius));
     cam.orthographicSize=radius*4.5f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*20+2;
     var light=new GameObject("GT directional").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1;
     light.color=Color.white;light.cullingMask=1<<30;light.shadows=LightShadows.None;light.transform.rotation=Quaternion.Euler(40,25,0);
     RenderSettings.sun=light;
     string[] cases={"left","right","pair","swap"};
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int v=0;v<views.Length;v++){
       cam.transform.position=views[v].normalized*(radius*8+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
       var center=Matrix4x4.Translate(-mesh.bounds.center);
       var left=Matrix4x4.TRS(-cam.transform.right*radius*1.9f,Quaternion.identity,Vector3.one)*center;
       var right=Matrix4x4.TRS(cam.transform.right*radius*1.9f,Quaternion.Euler(15,20,0),new Vector3(.85f,1.10f,.90f))*center;
       Matrix4x4[][] sets={new[]{left},new[]{right},new[]{left,right},new[]{right,left}};
       string prefix=Path.Combine(priv,"batch-"+v+"-");
       BatchRead(cam,rt,mesh,null,null,prefix+"clear.f32",br);
       for(int c=0;c<cases.Length;c++){
         string p=prefix+cases[c]+"-";var ms=sets[c];
         BatchRead(cam,rt,mesh,marker,ms,p+"marker.f32",br);
         TapMode(meter,2);BatchRead(cam,rt,mesh,meter,ms,p+"mask.f32",br);
         TapMode(meter,1);BatchRead(cam,rt,mesh,meter,ms,p+"tag.f32",br);
         TapMode(meter,0);BatchRead(cam,rt,mesh,meter,ms,p+"meter_normal.f32",br);
         BatchRead(cam,rt,mesh,normal,ms,p+"normal.f32",br);
       }
       br.unchanged_material_keywords &= BatchKeywords(source)==originalKeywords&&all.Select(BatchKeywords).SequenceEqual(keys);
     }
     br.shader_errors=all.Sum(m=>ShaderErrors(m.shader));
     br.settings_restored=source.enableInstancing&&all.All(m=>m.enableInstancing)&&BatchKeywords(source)==originalKeywords;
     Need(br.shader_errors==0&&br.unchanged_material_keywords&&br.settings_restored&&br.captures==63&&br.draw_commands==60&&br.two_instance_commands==30);
     r.rendered_views=views.Length;File.WriteAllText(Path.Combine(priv,"engine-instanced-editor.json"),JsonUtility.ToJson(br));
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     foreach(var m in new[]{marker,meter,normal})if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
   }
 }
}
#endif
