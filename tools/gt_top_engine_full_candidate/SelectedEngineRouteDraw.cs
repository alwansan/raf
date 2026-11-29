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
 [Serializable] public class FullConfig {public string run_id,sha;public FullPass[] passes;}
 [Serializable] public class FullBaseConfig {public string run_id,routed_sha;public string[] names;}
 [Serializable] public class FullPassReceipt {public string mode;public int requested,admitted,rejected,duplicate,contained;}
 [Serializable] public class FullReceipt {
   public string run_id;public int shader_errors,shader_passes,properties,captures,typed_clones;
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
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   var x=JsonUtility.FromJson<FullConfig>(File.ReadAllText(Path.Combine(priv,"full-candidate-config.json")));
   var b=JsonUtility.FromJson<FullBaseConfig>(File.ReadAllText(Path.Combine(priv,"engine-route-config.json")));
   Need(x.run_id==cfg.run_id&&b.run_id==cfg.run_id&&x.passes.Length==4&&x.passes.Select(p=>p.variants.Length).SequenceEqual(new[]{8,13,8,4}));
   Need(mesh!=null&&source!=null&&source.shader.passCount==4&&source.enableInstancing&&ObjectId(source.shader,cfg.shader_guid,4800000));
   var fr=new FullReceipt{run_id=cfg.run_id,shader_passes=source.shader.passCount,properties=source.shader.GetPropertyCount(),
      source_instancing=source.enableInstancing,original_guid_identity=true,unchanged_material_keywords=true};
   Need(fr.properties==35&&!source.shaderKeywords.Intersect(b.names).Any());
   var keywords=FullKeywords(source);var originalShader=source.shader;
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   Need(source!=null&&mesh!=null&&source.shader==originalShader);
   Material single=null;Texture2D lm=null;RenderTexture rt=null;ShaderVariantCollection collection=null;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;bool oldFog=RenderSettings.fog;
   try{
     string root=Directory.GetParent(Application.dataPath).FullName;
     var tex=source.GetTexture(cfg.selected_property) as Texture2DArray;Need(tex!=null&&ObjectId(tex,cfg.array_guid,18700000));
     var bs=ImportContextShader(root,priv,"engine.shader.bytes",b.routed_sha,"Assets/GTDraw/Full/IndependentBase.shader");
     single=TypedTapClone(source,bs,tex,cfg.selected_property,cfg.tap_expected_properties,out int count,false);
     Need(count==cfg.tap_expected_properties&&single.enableInstancing);fr.typed_clones++;
     string singleKeys=FullKeywords(single);Need(!single.shaderKeywords.Intersect(b.names).Any());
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
     var go=new GameObject("GT full candidate mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;
     var cam=new GameObject("GT full candidate camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(cfg.size,cfg.size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     var light=new GameObject("GT full directional").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1;
     light.color=Color.white;light.cullingMask=1<<30;light.shadows=LightShadows.None;light.transform.rotation=Quaternion.Euler(40,25,0);
     RenderSettings.sun=light;RenderSettings.fog=false;
     lm=new Texture2D(4,4,TextureFormat.RGBA32,false,true);lm.SetPixels(Enumerable.Repeat(new Color(.5f,.5f,.5f,1),16).ToArray());lm.Apply(false,false);
     LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     string[] scenarios={"baseline","lightmap","restored"};
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int s=0;s<scenarios.Length;s++){
       LightmapSettings.lightmaps=s==1?new[]{new LightmapData{lightmapColor=lm}}:new LightmapData[0];
       rend.lightmapIndex=s==1?0:-1;rend.lightmapScaleOffset=new Vector4(1,1,0,0);
       for(int v=0;v<views.Length;v++){
         cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
         string p=Path.Combine(priv,scenarios[s]+"-"+v+"-");
         Capture(cam,rend,null,rt,p+"clear.f32");
         Capture(cam,rend,source,rt,p+"full.f32");
         Capture(cam,rend,single,rt,p+"base.f32");
         Capture(cam,rend,source,rt,p+"repeat.f32");fr.captures+=4;
         fr.unchanged_material_keywords &= FullKeywords(source)==keywords&&FullKeywords(single)==singleKeys&&
              source.enableInstancing&&single.enableInstancing;
       }
     }
     fr.shader_errors=ShaderErrors(source.shader)+ShaderErrors(single.shader);
     fr.original_guid_identity=source.shader==originalShader&&ObjectId(source.shader,cfg.shader_guid,4800000);
     Need(fr.shader_errors==0&&fr.unchanged_material_keywords&&fr.original_guid_identity&&fr.captures==36);
     r.rendered_views=views.Length;
     File.WriteAllText(Path.Combine(priv,"full-candidate-editor.json"),JsonUtility.ToJson(fr));
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     if(single!=null)UnityEngine.Object.DestroyImmediate(single);
     if(collection!=null)UnityEngine.Object.DestroyImmediate(collection);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     if(lm!=null)UnityEngine.Object.DestroyImmediate(lm);
   }
 }
}
#endif
