// Authored marker only. The source-defined keyword bit positions stay private.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class SelectedArrayUnity {
 [Serializable] public class Config { public string run_id, shader_sha; }
 [Serializable] public class Row {
   public string name; public int vertex,fragment,control,calibrated_pixels;
   public bool unchanged_material_keywords;
 }
 [Serializable] public class Receipt {
   public string run_id,version,backend,status="INCONCLUSIVE",failure_category;
   public bool private_log_guard; public int shader_errors=-1;
   public List<Row> rows=new List<Row>();
 }
 static void Need(bool b){if(!b)throw new InvalidOperationException("GT camera marker");}
 static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);return i>=0&&i+1<a.Length?a[i+1]:"";}
 static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Int(float x){Need(!float.IsNaN(x)&&!float.IsInfinity(x)&&Mathf.Abs(x-Mathf.Round(x))<.001f);return Mathf.RoundToInt(x);}
 static int Errors(Shader s){return ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error");}
 static Row Capture(string name,Camera camera,RenderTexture rt,Material material,string[] initial) {
   camera.Render();
   var prev=RenderTexture.active;RenderTexture.active=rt;
   var read=new Texture2D(4,4,TextureFormat.RGBAFloat,false,true);
   try {
     read.ReadPixels(new Rect(30,30,4,4),0,0,false);read.Apply(false,false);
     var p=read.GetPixels();Need(p.Length==16);
     int v=Int(p[0].r),f=Int(p[0].g),c=Int(p[0].b);
     foreach(var x in p)Need(Int(x.r)==v&&Int(x.g)==f&&Int(x.b)==c&&Mathf.Abs(x.a-1)<.001f);
     return new Row{name=name,vertex=v,fragment=f,control=c,calibrated_pixels=16,
          unchanged_material_keywords=material.shaderKeywords.OrderBy(x=>x).SequenceEqual(initial)};
   } finally {RenderTexture.active=prev;UnityEngine.Object.DestroyImmediate(read);}
 }
 static Texture2D Solid(Color c) {
   var t=new Texture2D(4,4,TextureFormat.RGBA32,false,true);
   t.SetPixels(Enumerable.Repeat(c,16).ToArray());t.Apply(false,false);return t;
 }
 public static void Run(){
   var r=new Receipt{run_id=Arg("-gtArrayRunId"),version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString()};
   string priv=Arg("-gtArrayPrivate"); int exit=2;
   Material mat=null;RenderTexture rt=null;Texture2D lm=null,dir=null;
   LightmapData[] oldMaps=null; LightmapsMode oldMode=LightmapsMode.NonDirectional;
   bool oldFog=false; FogMode oldFogMode=FogMode.Linear; int oldLights=0; bool sceneReady=false;
   try {
     Need(Application.isBatchMode&&r.version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.run_id);
     r.private_log_guard=true;
     var cfg=JsonUtility.FromJson<Config>(File.ReadAllText(Path.Combine(priv,"expected.json")));Need(cfg.run_id==r.run_id);
     byte[] bytes=File.ReadAllBytes(Path.Combine(priv,"marker.shader.bytes"));Need(Sha(bytes)==cfg.shader_sha);
     const string path="Assets/GTMarker.shader";Need(!File.Exists(path));File.WriteAllBytes(path,bytes);
     AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(shader!=null&&shader.isSupported&&shader.passCount==1&&Errors(shader)==0);
     // Create materials only after NewScene; previous GT lifecycle tests proved
     // that scene replacement may destroy temporary materials.
     EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     oldMaps=LightmapSettings.lightmaps;oldMode=LightmapSettings.lightmapsMode;oldFog=RenderSettings.fog;
     oldFogMode=RenderSettings.fogMode;oldLights=QualitySettings.pixelLightCount;sceneReady=true;
     QualitySettings.pixelLightCount=4;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     var go=GameObject.CreatePrimitive(PrimitiveType.Quad);go.transform.localScale=Vector3.one*2;
     var renderer=go.GetComponent<MeshRenderer>();mat=new Material(shader);renderer.sharedMaterial=mat;
     mat.enableInstancing=false;string[] initial=mat.shaderKeywords.OrderBy(x=>x).ToArray();Need(initial.Length==0);
     var cam=new GameObject("GT Camera").AddComponent<Camera>();cam.enabled=false;
     cam.transform.position=new Vector3(0,0,-3);cam.transform.rotation=Quaternion.identity;
     cam.orthographic=true;cam.orthographicSize=1.2f;cam.nearClipPlane=.1f;cam.farClipPlane=10;
     cam.renderingPath=RenderingPath.Forward;cam.clearFlags=CameraClearFlags.SolidColor;
     cam.backgroundColor=new Color(-1,-1,-1,0);cam.allowHDR=true;cam.allowMSAA=false;
     rt=new RenderTexture(64,64,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());cam.targetTexture=rt;
     var sun=new GameObject("GT Directional").AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=1;sun.shadows=LightShadows.None;RenderSettings.sun=sun;
     renderer.lightmapIndex=-1;
     r.rows.Add(Capture("baseline",cam,rt,mat,initial));
     lm=Solid(new Color(.5f,.5f,.5f,1));dir=Solid(new Color(.5f,.5f,1,1));
     LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     LightmapSettings.lightmaps=new[]{new LightmapData{lightmapColor=lm}};
     renderer.lightmapIndex=0;renderer.lightmapScaleOffset=new Vector4(1,1,0,0);
     r.rows.Add(Capture("lightmap",cam,rt,mat,initial));
     LightmapSettings.lightmapsMode=LightmapsMode.CombinedDirectional;
     LightmapSettings.lightmaps=new[]{new LightmapData{lightmapColor=lm,lightmapDir=dir}};
     renderer.lightmapIndex=0;
     r.rows.Add(Capture("directional",cam,rt,mat,initial));
     renderer.lightmapIndex=-1;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     r.rows.Add(Capture("restored",cam,rt,mat,initial));
     RenderSettings.fogMode=FogMode.Linear;RenderSettings.fogStartDistance=0;RenderSettings.fogEndDistance=10;RenderSettings.fog=true;
     r.rows.Add(Capture("fog",cam,rt,mat,initial));
     RenderSettings.fog=false;r.rows.Add(Capture("final",cam,rt,mat,initial));
     r.shader_errors=Errors(shader);Need(r.shader_errors==0&&r.rows.All(x=>x.unchanged_material_keywords));
     r.status="OBSERVED";exit=0;
   } catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{
     if(sceneReady){LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;RenderSettings.fogMode=oldFogMode;QualitySettings.pixelLightCount=oldLights;}
     foreach(var obj in new UnityEngine.Object[]{mat,rt,lm,dir})if(obj!=null)UnityEngine.Object.DestroyImmediate(obj);
     if(r.private_log_guard)File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r));
     EditorApplication.Exit(exit);
   }
 }
}
#endif
