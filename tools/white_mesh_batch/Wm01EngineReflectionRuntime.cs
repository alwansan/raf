// Authored Android engine reflection binding diagnostic. No original assets.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class Row {public string label;public int probe_usage;public float reflection_intensity;public bool settings_exact,repeat_exact;public string[] field_base64;}
 [Serializable] class Receipt {public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,device_family,failure_category;public int guest_api;public bool android_player,linear,graphics_multi_threaded,half_supported,float_target,authored_control_exact,no_local_probes;public List<Row> rows=new List<Row>();}
 const int Width=18,Fields=13;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 engine reflection");}
 static Cubemap Cube(bool b){
   var c=new Cubemap(4,TextureFormat.RGBAHalf,3);c.filterMode=FilterMode.Point;c.anisoLevel=0;c.mipMapBias=0;
   Need(c.graphicsFormat==GraphicsFormat.R16G16B16A16_SFloat&&c.mipmapCount==3);
   for(int f=0;f<6;f++)for(int m=0;m<3;m++){
     int w=Math.Max(1,4>>m);var data=new ushort[w*w*4];int j=f*3+m;
     ushort red=(ushort)(b?0x4000+8*j:0x3c00+16*j);
     for(int k=0;k<w*w;k++){data[4*k]=red;data[4*k+1]=(ushort)(b?0x3400:0x3800);data[4*k+2]=(ushort)(b?0x4200:0x4000);data[4*k+3]=0x3c00;}
     c.SetPixelData(data,m,(CubemapFace)f,0);
   }
   c.Apply(false,false);return c;
 }
 static byte[] Capture(Camera cam,RenderTexture rt,Texture2D cpu,Material mat,int field){
   var prev=RenderTexture.active;
   try{
     mat.SetInt("_Field",field);Need(mat.GetInt("_Field")==field);cam.Render();RenderTexture.active=rt;
     cpu.ReadPixels(new Rect(0,0,Width,1),0,0,false);cpu.Apply(false,false);
     var raw=cpu.GetRawTextureData<byte>().ToArray();Need(raw.Length==Width*16);return raw;
   }finally{RenderTexture.active=prev;}
 }
 static bool Control(byte[] a){
   for(int j=0;j<Width;j++)if(BitConverter.ToSingle(a,j*16)!=1f+j/64f||BitConverter.ToSingle(a,j*16+4)!=.5f||BitConverter.ToSingle(a,j*16+8)!=2f||BitConverter.ToSingle(a,j*16+12)!=1f)return false;
   return true;
 }
 static bool Settings(Cubemap c,MeshRenderer mr,float intensity,ReflectionProbeUsage usage,Camera cam){
   return RenderSettings.defaultReflectionMode==DefaultReflectionMode.Custom&&RenderSettings.customReflection==c&&RenderSettings.reflectionIntensity==intensity&&mr.reflectionProbeUsage==usage&&mr.lightProbeUsage==LightProbeUsage.Off&&cam.actualRenderingPath==RenderingPath.Forward;
 }
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;
   string root=null;Cubemap a=null,b=null;Material mat=null;Mesh mesh=null;GameObject obj=null,camObj=null;Camera cam=null;RenderTexture rt=null;Texture2D cpu=null;
   var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};
   bool setup=false;
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     var boot=Resources.Load<TextAsset>("Wm01BootInput");Need(boot!=null);
     var q=JsonUtility.FromJson<BootInput>(boot.text);Need(q!=null&&!String.IsNullOrEmpty(q.run_id)&&q.expected_backend=="Vulkan");r.run_id=q.run_id;
     using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     var dev=SystemInfo.graphicsDeviceName??"";r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.guest_api==30&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2"&&!r.graphics_multi_threaded);
     r.phase="capability";r.half_supported=SystemInfo.SupportsTextureFormat(TextureFormat.RGBAHalf)&&SystemInfo.IsFormatSupported(GraphicsFormat.R16G16B16A16_SFloat,FormatUsage.Sample);
     Need(r.half_supported&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat));
     foreach(var c in FindObjectsOfType<Camera>())c.enabled=false;
     r.no_local_probes=FindObjectsOfType<ReflectionProbe>().Length==0;Need(r.no_local_probes);
     r.phase="setup";a=Cube(false);b=Cube(true);
     var shader=Resources.Load<Shader>("Wm01EngineReflectionProbe");Need(shader!=null&&shader.isSupported);mat=new Material(shader);
     obj=new GameObject("WM01 Authored Quad");var mr=obj.AddComponent<MeshRenderer>();var mf=obj.AddComponent<MeshFilter>();mesh=new Mesh();
     mesh.vertices=new[]{new Vector3(-9,-.5f,0),new Vector3(9,-.5f,0),new Vector3(9,.5f,0),new Vector3(-9,.5f,0)};
     mesh.uv=new[]{new Vector2(0,0),new Vector2(1,0),new Vector2(1,1),new Vector2(0,1)};mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
     mf.sharedMesh=mesh;mr.sharedMaterial=mat;mr.lightProbeUsage=LightProbeUsage.Off;mr.reflectionProbeUsage=ReflectionProbeUsage.BlendProbes;mr.shadowCastingMode=ShadowCastingMode.Off;mr.receiveShadows=false;
     Need((int)ReflectionProbeUsage.BlendProbes==1);camObj=new GameObject("WM01 Reflection Camera");cam=camObj.AddComponent<Camera>();cam.enabled=false;cam.transform.position=new Vector3(0,0,-2);
     cam.orthographic=true;cam.orthographicSize=.5f;cam.aspect=18;cam.nearClipPlane=.1f;cam.farClipPlane=10;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(-1,-1,-1,1);cam.renderingPath=RenderingPath.Forward;cam.allowHDR=true;cam.allowMSAA=false;
     rt=new RenderTexture(Width,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);rt.filterMode=FilterMode.Point;
     r.float_target=rt.Create()&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat;Need(r.float_target);cam.targetTexture=rt;
     cpu=new Texture2D(Width,1,TextureFormat.RGBAFloat,false,true);
     RenderSettings.skybox=null;RenderSettings.sun=null;RenderSettings.fog=false;RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=Color.black;RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;
     setup=true;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   if(setup){
     string[] labels={"a","b","a_rollback","zero_intensity","intensity_rollback","probes_off","probes_rollback"};
     for(int i=0;i<labels.Length;i++){
       var c=i==1?b:a;float intensity=i==3?0f:1f;var usage=i==5?ReflectionProbeUsage.Off:ReflectionProbeUsage.BlendProbes;
       var row=new Row{label=labels[i],reflection_intensity=intensity,probe_usage=(int)usage,field_base64=new string[Fields]};r.phase=labels[i];
       var mr=obj.GetComponent<MeshRenderer>();bool configured=false;
       try{RenderSettings.customReflection=c;RenderSettings.reflectionIntensity=intensity;mr.reflectionProbeUsage=usage;configured=true;}catch(Exception e){r.failure_category=e.GetType().Name;}
       if(!configured)break;
       yield return null;yield return null;yield return null;
       try{
         var control=Capture(cam,rt,cpu,mat,12);Need(Control(control));r.authored_control_exact=true;
         row.repeat_exact=true;
         for(int field=0;field<Fields;field++){
           var raw=Capture(cam,rt,cpu,mat,field);
           Need(raw.SequenceEqual(Capture(cam,rt,cpu,mat,field)));
           row.field_base64[field]=Convert.ToBase64String(raw);
         }
         Need(Control(Convert.FromBase64String(row.field_base64[12])));
         row.settings_exact=Settings(c,mr,intensity,usage,cam)&&mr.sharedMaterial==mat&&obj.GetComponent<MeshFilter>().sharedMesh==mesh;
         Need(row.settings_exact&&FindObjectsOfType<ReflectionProbe>().Length==0);r.rows.Add(row);
       }catch(Exception e){r.failure_category=e.GetType().Name;break;}
     }
     if(r.rows.Count==7){r.status="OBSERVED";r.phase="complete";}
   }
   try{RenderSettings.customReflection=null;if(cam!=null)cam.targetTexture=null;if(rt!=null){rt.Release();Destroy(rt);}if(cpu!=null)Destroy(cpu);if(obj!=null)Destroy(obj);if(camObj!=null)Destroy(camObj);if(mesh!=null)Destroy(mesh);if(mat!=null)Destroy(mat);if(a!=null)Destroy(a);if(b!=null)Destroy(b);}catch(Exception e){r.status="INCONCLUSIVE";r.phase="cleanup";r.failure_category=e.GetType().Name;}
   if(root!=null&&Directory.Exists(root)){try{File.WriteAllText(Path.Combine(root,"receipt.json.tmp"),JsonUtility.ToJson(r));File.Move(Path.Combine(root,"receipt.json.tmp"),Path.Combine(root,"receipt.json"));}catch(Exception){}}
   float end=Time.realtimeSinceStartup+90;
   while(root!=null&&!File.Exists(Path.Combine(root,"ack"))&&Time.realtimeSinceStartup<end)yield return null;
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity"))uiActivity.Call("finish");
     }));
   }
 }
}
