// Private source-derived active keys on Android IL2CPP. No original scene.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Security.Cryptography;
using UnityEngine;
public sealed class Wm01NativeKeyHolder : ScriptableObject {
    public Gradient[] gradients;
    public AnimationCurve[] curves;
}
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
    [Serializable] public class BootInput {public string run_id,expected_backend;}
    [Serializable] sealed class Receipt {
        public string run_id,status="INCONCLUSIVE",phase="start",backend,unity_version,device_family,failure_category,input_sha256,active_readback_a,active_readback_b,grid_a,grid_b,grid_repeat;
        public bool android_player,linear,graphics_multi_threaded,independent_construction,boot_resource_loaded,boot_identity_checked;
        public int guest_api,gradient_samples,curve_samples,explicit_draw_count,authored_gpu_resource_count;
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 active keys Android");}
    static bool Finite(float x){return !Single.IsNaN(x)&&!Single.IsInfinity(x);}
    static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    [Serializable] sealed class ColorKeyRow {public int time;public float r,g,b;}
    [Serializable] sealed class AlphaKeyRow {public int time;public float alpha;}
    [Serializable] sealed class GradientRow {public int mode;public ColorKeyRow[] colors;public AlphaKeyRow[] alphas;}
    [Serializable] sealed class CurveKeyRow {public float time,value,inSlope,outSlope,inWeight,outWeight;public int weightedMode;}
    [Serializable] sealed class CurveRow {public int pre,post;public CurveKeyRow[] keys;}
    [Serializable] sealed class ActivePacket {public GradientRow[] gradients;public CurveRow[] curves;}
    static float Normalized(int t){Need(t>=0&&t<=65535);return t/65535f;}
    static int Quantized(float t){Need(Finite(t)&&t>=0f&&t<=1f);return Mathf.RoundToInt(t*65535f);}
    static Wm01NativeKeyHolder Construct(string raw){
        var p=JsonUtility.FromJson<ActivePacket>(raw);Need(p!=null&&p.gradients!=null&&p.curves!=null&&p.gradients.Length==3&&p.curves.Length==3);
        var h=ScriptableObject.CreateInstance<Wm01NativeKeyHolder>();
        h.gradients=p.gradients.Select(row=>{
            Need(row.colors!=null&&row.alphas!=null&&row.colors.Length>=2&&row.colors.Length<=8&&row.alphas.Length>=2&&row.alphas.Length<=8);
            Need(Enum.IsDefined(typeof(GradientMode),row.mode));
            var g=new Gradient();g.mode=(GradientMode)row.mode;
            g.SetKeys(row.colors.Select(k=>new GradientColorKey(new Color(k.r,k.g,k.b,1f),Normalized(k.time))).ToArray(),
                row.alphas.Select(k=>new GradientAlphaKey(k.alpha,Normalized(k.time))).ToArray());
            return g;
        }).ToArray();
        h.curves=p.curves.Select(row=>{
            Need(row.keys!=null&&row.keys.Length>=2&&row.keys.Length<=8192&&Enum.IsDefined(typeof(WrapMode),row.pre)&&Enum.IsDefined(typeof(WrapMode),row.post));
            var c=new AnimationCurve(row.keys.Select(k=>{
                Need(k.weightedMode>=0&&k.weightedMode<=3);
                var v=new Keyframe(k.time,k.value,k.inSlope,k.outSlope,k.inWeight,k.outWeight);v.weightedMode=(WeightedMode)k.weightedMode;return v;
            }).ToArray());
            c.preWrapMode=(WrapMode)row.pre;c.postWrapMode=(WrapMode)row.post;return c;
        }).ToArray();
        return h;
    }
    static string ActiveReadback(Wm01NativeKeyHolder h){
        var p=new ActivePacket{
            gradients=h.gradients.Select(g=>new GradientRow{mode=(int)g.mode,
                colors=g.colorKeys.Select(k=>new ColorKeyRow{time=Quantized(k.time),r=k.color.r,g=k.color.g,b=k.color.b}).ToArray(),
                alphas=g.alphaKeys.Select(k=>new AlphaKeyRow{time=Quantized(k.time),alpha=k.alpha}).ToArray()}).ToArray(),
            curves=h.curves.Select(c=>new CurveRow{pre=(int)c.preWrapMode,post=(int)c.postWrapMode,
                keys=c.keys.Select(k=>new CurveKeyRow{time=k.time,value=k.value,inSlope=k.inTangent,outSlope=k.outTangent,
                    inWeight=k.inWeight,outWeight=k.outWeight,weightedMode=(int)k.weightedMode}).ToArray()}).ToArray()
        };
        return JsonUtility.ToJson(p);
    }

    static byte[] Grid(Wm01NativeKeyHolder h){
        Need(h.gradients.Length==3&&h.curves.Length==3);
        var values=new float[255];int j=0;
        for(int i=0;i<3;i++)for(int k=0;k<=16;k++){
            float t=k/16f;Color c=h.gradients[i].Evaluate(t);float f=h.curves[i].Evaluate(t);
            Need(Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a)&&Finite(f));
            values[j++]=c.r;values[j++]=c.g;values[j++]=c.b;values[j++]=c.a;values[j++]=f;
        }
        Need(j==values.Length&&BitConverter.IsLittleEndian);
        var raw=new byte[values.Length*4];Buffer.BlockCopy(values,0,raw,0,raw.Length);return raw;
    }

    IEnumerator Start(){
        Application.runInBackground=true;yield return null;
        string root=null;
        var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,
            android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,
            graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};
        try{
            r.phase="storage";
            using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
            using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
            using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
            Need(!Directory.Exists(root));Directory.CreateDirectory(root);
            r.phase="boot_resource";var boot=Resources.Load<TextAsset>("Wm01BootInput");Need(boot!=null);r.boot_resource_loaded=true;
            r.phase="boot_identity";var b=JsonUtility.FromJson<BootInput>(boot.text);Need(b!=null&&!String.IsNullOrEmpty(b.run_id)&&b.expected_backend=="Vulkan");r.run_id=b.run_id;r.boot_identity_checked=true;
            r.phase="android_api";using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
            r.phase="device_family";var dev=SystemInfo.graphicsDeviceName??"";
            r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
            r.phase="android_platform";Need(r.android_player);
            r.phase="linear_space";Need(r.linear);
            r.phase="vulkan_backend";Need(r.backend=="Vulkan");
            r.phase="api_level";Need(r.guest_api==30);
            r.phase="lavapipe_device";Need(r.device_family=="lavapipe");
            r.phase="unity_version";Need(r.unity_version=="2021.3.45f2");
            r.phase="single_threaded";Need(!r.graphics_multi_threaded);
            r.phase="setup";foreach(var camera in FindObjectsOfType<Camera>())camera.enabled=false;
            r.phase="active_resource";var input=Resources.Load<TextAsset>("Wm01ActiveKeys");Need(input!=null&&input.bytes.Length>0&&input.bytes.Length<=1024*1024);
            r.input_sha256=Hash(input.bytes);r.phase="first_construct";var a=Construct(input.text);r.phase="second_construct";var c=Construct(input.text);
            r.phase="readback";r.active_readback_a=ActiveReadback(a);r.active_readback_b=ActiveReadback(c);
            r.phase="evaluate";var g=Grid(a);var w=Grid(c);var repeat=Grid(a);
            Need(g.SequenceEqual(w)&&g.SequenceEqual(repeat));
            r.grid_a=Convert.ToBase64String(g);r.grid_b=Convert.ToBase64String(w);r.grid_repeat=Convert.ToBase64String(repeat);
            r.independent_construction=true;r.gradient_samples=51;r.curve_samples=51;
            Destroy(a);Destroy(c);r.status="OBSERVED";r.phase="complete";
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        if(root!=null&&Directory.Exists(root)){
            try{File.WriteAllText(Path.Combine(root,"receipt.json.tmp"),JsonUtility.ToJson(r));File.Move(Path.Combine(root,"receipt.json.tmp"),Path.Combine(root,"receipt.json"));}catch(Exception){}
        }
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
