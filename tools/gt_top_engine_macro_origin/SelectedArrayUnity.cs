// Authored factorial macro probe. Source names and raw masks stay private.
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
 [Serializable] public class Item {public string name,blob,sha;}
 [Serializable] public class Config {public string run_id;public Item[] items;}
 [Serializable] public class Row {
   public string scenario,name;public int[] values;public int calibrated_pixels;
   public bool unchanged_material_keywords,finite_integer;
 }
 [Serializable] public class Receipt {
   public string run_id,version,backend,status="INCONCLUSIVE",phase="environment",failure_category;
   public bool private_log_guard;public int shader_errors=-1;public List<Row> rows=new List<Row>();
 }
 static void Need(bool b){if(!b)throw new InvalidOperationException("GT macro factor");}
 static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);return i>=0&&i+1<a.Length?a[i+1]:"";}
 static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Errors(Shader s){return ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error");}
 static int Int(float x){Need(!float.IsNaN(x)&&!float.IsInfinity(x)&&Mathf.Abs(x-Mathf.Round(x))<.001f);return Mathf.RoundToInt(x);}
 static int[] Values(Color p){return new[]{Int(p.r),Int(p.g),Int(p.b),Int(p.a)};}
 static string[] Keywords(Material m){return m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).ToArray();}
 static Texture2D Solid(Color c){var t=new Texture2D(4,4,TextureFormat.RGBA32,false,true);t.SetPixels(Enumerable.Repeat(c,16).ToArray());t.Apply(false,false);return t;}
 static Row Capture(string scenario,string name,Camera camera,MeshRenderer renderer,RenderTexture rt,Material mat,string[] initial){
   renderer.sharedMaterial=mat;camera.Render();
   var prev=RenderTexture.active;RenderTexture.active=rt;
   var read=new Texture2D(4,4,TextureFormat.RGBAFloat,false,true);
   try{
     read.ReadPixels(new Rect(30,30,4,4),0,0,false);read.Apply(false,false);
     var p=read.GetPixels();Need(p.Length==16);var v=Values(p[0]);
     foreach(var x in p)Need(Values(x).SequenceEqual(v));
     Need(v.All(x=>x>=0&&x<32));
     return new Row{scenario=scenario,name=name,values=v,calibrated_pixels=16,
          finite_integer=true,unchanged_material_keywords=Keywords(mat).SequenceEqual(initial)};
   }finally{RenderTexture.active=prev;UnityEngine.Object.DestroyImmediate(read);}
 }
 public static void Run(){
   var r=new Receipt{run_id=Arg("-gtArrayRunId"),version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString()};
   string priv=Arg("-gtArrayPrivate");int exit=2;var shaders=new List<Shader>();var materials=new List<Material>();
   RenderTexture rt=null;Texture2D lm=null,dir=null;bool async=ShaderUtil.allowAsyncCompilation;
   LightmapData[] oldMaps=null;LightmapsMode oldMode=LightmapsMode.NonDirectional;bool oldFog=false;
   FogMode oldFogMode=FogMode.Linear;int oldLights=0;bool sceneReady=false;
   try{
     Need(Application.isBatchMode&&r.version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.run_id);r.private_log_guard=true;
     var cfg=JsonUtility.FromJson<Config>(File.ReadAllText(Path.Combine(priv,"expected.json")));
     Need(cfg.run_id==r.run_id&&cfg.items.Length==9&&cfg.items[0].name=="reference"&&cfg.items.Select(x=>x.name).Distinct().Count()==9);
     ShaderUtil.allowAsyncCompilation=false;r.phase="import";
     for(int i=0;i<cfg.items.Length;i++){
       var item=cfg.items[i];var bytes=File.ReadAllBytes(Path.Combine(priv,item.blob));Need(Sha(bytes)==item.sha);
       string path="Assets/GTMacro"+i+".shader";Need(!File.Exists(path));File.WriteAllBytes(path,bytes);
       AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
       var s=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(s!=null&&s.isSupported&&s.passCount==1&&Errors(s)==0);shaders.Add(s);
     }
     EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     oldMaps=LightmapSettings.lightmaps;oldMode=LightmapSettings.lightmapsMode;oldFog=RenderSettings.fog;
     oldFogMode=RenderSettings.fogMode;oldLights=QualitySettings.pixelLightCount;sceneReady=true;
     QualitySettings.pixelLightCount=4;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     var go=GameObject.CreatePrimitive(PrimitiveType.Quad);go.transform.localScale=Vector3.one*2;
     var renderer=go.GetComponent<MeshRenderer>();
     foreach(var s in shaders){var m=new Material(s);m.enableInstancing=false;Need(Keywords(m).Length==0);materials.Add(m);}
     var initial=materials.Select(Keywords).ToArray();
     var cam=new GameObject("GT Camera").AddComponent<Camera>();cam.enabled=false;
     cam.transform.position=new Vector3(0,0,-3);cam.transform.rotation=Quaternion.identity;
     cam.orthographic=true;cam.orthographicSize=1.2f;cam.nearClipPlane=.1f;cam.farClipPlane=10;
     cam.renderingPath=RenderingPath.Forward;cam.clearFlags=CameraClearFlags.SolidColor;
     cam.backgroundColor=new Color(-1,-1,-1,0);cam.allowHDR=true;cam.allowMSAA=false;
     rt=new RenderTexture(64,64,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());cam.targetTexture=rt;
     var sun=new GameObject("GT Directional").AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=1;sun.shadows=LightShadows.None;RenderSettings.sun=sun;
     lm=Solid(new Color(.5f,.5f,.5f,1));dir=Solid(new Color(.5f,.5f,1,1));
     string[] scenarios={"baseline","lightmap","directional","restored","fog","final"};
     for(int j=0;j<scenarios.Length;j++){
       r.phase="capture_"+scenarios[j];RenderSettings.fog=j==4;
       if(j==4){RenderSettings.fogMode=FogMode.Linear;RenderSettings.fogStartDistance=0;RenderSettings.fogEndDistance=10;}
       LightmapSettings.lightmapsMode=j==2?LightmapsMode.CombinedDirectional:LightmapsMode.NonDirectional;
       LightmapSettings.lightmaps=j==1?new[]{new LightmapData{lightmapColor=lm}}:j==2?new[]{new LightmapData{lightmapColor=lm,lightmapDir=dir}}:new LightmapData[0];
       renderer.lightmapIndex=(j==1||j==2)?0:-1;renderer.lightmapScaleOffset=new Vector4(1,1,0,0);
       for(int i=0;i<materials.Count;i++)r.rows.Add(Capture(scenarios[j],cfg.items[i].name,cam,renderer,rt,materials[i],initial[i]));
     }
     r.shader_errors=shaders.Sum(Errors);Need(r.shader_errors==0&&r.rows.Count==54&&r.rows.All(x=>x.unchanged_material_keywords));
     r.phase="complete";r.status="OBSERVED";exit=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{
     ShaderUtil.allowAsyncCompilation=async;
     if(sceneReady){LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;RenderSettings.fogMode=oldFogMode;QualitySettings.pixelLightCount=oldLights;}
     foreach(var m in materials)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     foreach(var t in new[]{lm,dir})if(t!=null)UnityEngine.Object.DestroyImmediate(t);
     if(r.private_log_guard)File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r));
     EditorApplication.Exit(exit);
   }
 }
}
#endif
