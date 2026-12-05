// Source-free diagnostic control. No explicit draw, shader, material, mesh,
 // texture, command buffer or GPU-resource allocation or release in this player.
 // The shared editor still authors its normal boot scene/camera.
using System;
using System.IO;
using System.Collections;
using UnityEngine;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,device_family,failure_category;
   public int guest_api,explicit_draw_count,authored_gpu_resource_count;
   public bool android_player,linear,no_draw_control;
 }
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 no-draw lifecycle contract");}
 static void Write(string path,string s){Need(!File.Exists(path)&&!File.Exists(path+".tmp"));File.WriteAllText(path+".tmp",s);File.Move(path+".tmp",path);}
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;
   string root=null;
   var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,no_draw_control=true};
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     var asset=Resources.Load<TextAsset>("Wm01BootInput");Need(asset!=null);
     var q=JsonUtility.FromJson<BootInput>(asset.text);Need(q!=null&&!String.IsNullOrEmpty(q.run_id)&&q.expected_backend=="Vulkan");r.run_id=q.run_id;
     using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     var dev=SystemInfo.graphicsDeviceName??"";
     r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.guest_api==30&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2");
     foreach(var camera in FindObjectsOfType<Camera>())camera.enabled=false;
     r.status="OBSERVED";r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   if(root!=null&&Directory.Exists(root)){try{Write(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));}catch(Exception){}}
   float end=Time.realtimeSinceStartup+90;
   while(root!=null&&!File.Exists(Path.Combine(root,"ack"))&&Time.realtimeSinceStartup<end)yield return null;
   Debug.Log("WM01_NODRAW_SHUTDOWN_REQUEST=ANDROID_ACTIVITY_FINISH");
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity"))uiActivity.Call("finish");
     }));
   }
 }
}
