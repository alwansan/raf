// Authored-only Android Vulkan layer attachment and route calibration.
// No original game data, material, or shader code is present.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class Sample {public string marker,sha256;public int covered,correct,unexpected;}
 [Serializable] class Receipt {public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,device_family,failure_category;public int guest_api;public bool android_player,linear;public Sample[] rows;}
 const int Size=32;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 authored route capture");}
 static string Hash(byte[] x){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(x)).Replace("-","").ToLowerInvariant();}
 static void Write(string path,string s){Need(!File.Exists(path)&&!File.Exists(path+".tmp"));File.WriteAllText(path+".tmp",s);File.Move(path+".tmp",path);}
 static Sample Draw(string root,string marker,Mesh mesh,Material mat,RenderTexture rt,Texture2D cpu,bool blue){
   string p=Path.Combine(root,"marker");Need(!File.Exists(p));Write(p,marker);
   var old=RenderTexture.active;
   try{
     using(var cmd=new CommandBuffer()){
       cmd.SetRenderTarget(rt);cmd.ClearRenderTarget(true,true,Color.black);
       cmd.DrawMesh(mesh,Matrix4x4.identity,mat,0,0);
       Graphics.ExecuteCommandBuffer(cmd);
     }
     RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,Size,Size),0,0,false);cpu.Apply(false,false);
     var pixels=cpu.GetPixels32();var bytes=new byte[pixels.Length*4];var r=new Sample{marker=marker};Need(pixels.Length==Size*Size);
     for(int i=0;i<pixels.Length;i++){
       var c=pixels[i];bytes[i*4]=c.r;bytes[i*4+1]=c.g;bytes[i*4+2]=c.b;bytes[i*4+3]=c.a;
       if(c.r!=0||c.g!=0||c.b!=0){r.covered++;bool good=blue?c.r==0&&c.g==0&&c.b==255:c.r==255&&c.g==0&&c.b==0;if(good)r.correct++;else r.unexpected++;}
     }
     r.sha256=Hash(bytes);Need(r.covered>0&&r.correct==r.covered&&r.unexpected==0);return r;
   }finally{RenderTexture.active=old;File.Delete(p);}
 }
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;
   string root=null;Mesh mesh=null;Material a=null,b=null;RenderTexture rt=null;Texture2D cpu=null;
   var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear};
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     var asset=Resources.Load<TextAsset>("Wm01BootInput");Need(asset!=null);var q=JsonUtility.FromJson<BootInput>(asset.text);Need(q!=null&&!String.IsNullOrEmpty(q.run_id)&&q.expected_backend=="Vulkan");r.run_id=q.run_id;
     using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     var dev=SystemInfo.graphicsDeviceName??"";r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.guest_api==30&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2");
     foreach(var camera in FindObjectsOfType<Camera>())camera.enabled=false;
     r.phase="setup";var shader=Resources.Load<Shader>("Wm01LayerCanary");Need(shader!=null&&shader.isSupported&&shader.passCount==1);
     a=new Material(shader);b=new Material(shader);a.DisableKeyword("WM01_BLUE");b.EnableKeyword("WM01_BLUE");Need(!a.IsKeywordEnabled("WM01_BLUE")&&b.IsKeywordEnabled("WM01_BLUE"));
     mesh=new Mesh();mesh.vertices=new[]{new Vector3(-.75f,-.75f,0),new Vector3(.75f,-.75f,0),new Vector3(0,.75f,0)};mesh.triangles=new[]{0,1,2};mesh.RecalculateBounds();
     rt=new RenderTexture(Size,Size,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear){antiAliasing=1};Need(rt.Create());cpu=new Texture2D(Size,Size,TextureFormat.RGBA32,false,true);
     r.phase="draw";r.rows=new[]{Draw(root,"a0",mesh,a,rt,cpu,false),Draw(root,"b0",mesh,b,rt,cpu,true),Draw(root,"a1",mesh,a,rt,cpu,false)};
     Need(r.rows[0].sha256==r.rows[2].sha256&&r.rows[0].sha256!=r.rows[1].sha256&&r.rows.Select(x=>x.covered).Distinct().Count()==1);
     r.status="OBSERVED";r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{if(rt!=null){rt.Release();Destroy(rt);}if(cpu!=null)Destroy(cpu);if(mesh!=null)Destroy(mesh);if(a!=null)Destroy(a);if(b!=null)Destroy(b);}
   if(root!=null&&Directory.Exists(root)){try{Write(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));}catch(Exception){}}
   float end=Time.realtimeSinceStartup+90;while(root!=null&&!File.Exists(Path.Combine(root,"ack"))&&Time.realtimeSinceStartup<end)yield return null;
   // Diagnostic intervention: use normal Android Activity lifecycle instead
   // of invoking Unity Application.Quit directly on UnityMain. The host still
   // requires actual process exit and rejects every fatal marker.
   Debug.Log("WM01_LAYER_SHUTDOWN_REQUEST=ANDROID_ACTIVITY_FINISH");
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       // Obtain a fresh JNI reference in the callback; do not capture a
       // disposed AndroidJavaObject from the coroutine.
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity")){
         uiActivity.Call("finish");
       }
     }));
   }
 }
}
