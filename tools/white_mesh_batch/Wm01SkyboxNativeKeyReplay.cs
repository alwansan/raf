// Private native-key diagnostic. No original assemblies or scene executed.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;
using UnityEditor;

public sealed class Wm01NativeKeyHolder : ScriptableObject {
    public Gradient[] gradients;
    public AnimationCurve[] curves;
}
public static class Wm01SkyboxNativeKeyReplay {
    [Serializable] sealed class Receipt {
        public string run_id,unity_version,phase="entry",failure_category,input_sha256;
        public bool private_guard,authored_roundtrip,authored_evaluation,original_objects_loaded,complete;
        public int gradients,curves,gradient_samples,curve_samples,finite_gradient_samples,finite_curve_samples;
        public int identical_gradient_samples,identical_curve_samples,changed_gradient_intervals,changed_curve_intervals;
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 native replay");}
    static bool Finite(float v){return !Single.IsNaN(v)&&!Single.IsInfinity(v);}
    static bool Same(float a,float b){return BitConverter.ToInt32(BitConverter.GetBytes(a),0)==BitConverter.ToInt32(BitConverter.GetBytes(b),0);}
    static bool Same(Color a,Color b){return Same(a.r,b.r)&&Same(a.g,b.g)&&Same(a.b,b.b)&&Same(a.a,b.a);}
    static bool Finite(Color c){return Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a);}
    static Wm01NativeKeyHolder Read(string s){
        var h=ScriptableObject.CreateInstance<Wm01NativeKeyHolder>();
        EditorJsonUtility.FromJsonOverwrite(s,h);
        Need(h.gradients!=null&&h.curves!=null&&h.gradients.All(x=>x!=null)&&h.curves.All(x=>x!=null));
        return h;
    }
    static void Control(Receipt r){
        r.phase="authored_create";
        var a=ScriptableObject.CreateInstance<Wm01NativeKeyHolder>();
        var g=new Gradient();g.mode=GradientMode.Blend;
        g.SetKeys(new[]{new GradientColorKey(Color.red,0f),new GradientColorKey(Color.blue,1f)},
            new[]{new GradientAlphaKey(.25f,0f),new GradientAlphaKey(.75f,1f)});
        var c=new AnimationCurve(new Keyframe(0f,0f,1f,1f),new Keyframe(1f,1f,1f,1f));
        c.preWrapMode=WrapMode.ClampForever;c.postWrapMode=WrapMode.Loop;
        a.gradients=new[]{g};a.curves=new[]{c};
        r.phase="authored_native_overwrite";
        var b=Read(EditorJsonUtility.ToJson(a));
        r.phase="authored_array_counts";
        Need(b.gradients.Length==1&&b.curves.Length==1);
        var q=b.gradients[0];var w=b.curves[0];
        r.phase="authored_key_modes";
        Need(q.mode==g.mode&&q.colorKeys.Length==2&&q.alphaKeys.Length==2&&w.length==2);
        r.phase="authored_wrap_modes";
        Need(w.preWrapMode==c.preWrapMode&&w.postWrapMode==c.postWrapMode);
        r.authored_roundtrip=true;
        r.phase="authored_repeat";
        for(int i=0;i<=16;i++){
            float t=i/16f;
            Need(Same(g.Evaluate(t),q.Evaluate(t))&&Same(c.Evaluate(t),w.Evaluate(t)));
        }
        r.phase="authored_midpoint";
        Need(Mathf.Abs(q.Evaluate(.5f).a-.5f)<.0001f&&Mathf.Abs(w.Evaluate(.5f)-.5f)<.0001f);
        r.authored_evaluation=true;
        UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);
    }
    // Calibrate the exact native JSON transport in the first, already
    // guarded Unity invocation. All values here are authored; only array
    // extents follow the admitted semantic census, never source key values.
    public static void CalibrateAndBuild(){
        string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-skybox-private"));
        var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-gtMipRunId");
        string run=arg>=0&&arg+1<args.Length?args[arg+1]:"";
        try{
            Need(Application.isBatchMode&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&
                Application.unityVersion=="2021.3.45f2"&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
            var h=ScriptableObject.CreateInstance<Wm01NativeKeyHolder>();
            int[] gn={6,3,2},cn={6,2,2};
            h.gradients=gn.Select(n=>{
                var g=new Gradient();g.mode=GradientMode.Blend;
                g.SetKeys(Enumerable.Range(0,n).Select(j=>new GradientColorKey(new Color(j/(n-1f),.2f,.8f-j/(2f*n),1f),j/(n-1f))).ToArray(),
                    new[]{new GradientAlphaKey(.25f,0f),new GradientAlphaKey(.75f,1f)});
                Need(g.colorKeys.Length==n&&g.alphaKeys.Length==2);return g;
            }).ToArray();
            h.curves=cn.Select(n=>{
                var c=new AnimationCurve(Enumerable.Range(0,n).Select(j=>{
                    var k=new Keyframe(j/(n-1f),j/(n-1f),1f,1f,.25f,.25f);k.weightedMode=WeightedMode.Both;return k;
                }).ToArray());c.preWrapMode=WrapMode.ClampForever;c.postWrapMode=WrapMode.Loop;Need(c.length==n);return c;
            }).ToArray();
            string json=EditorJsonUtility.ToJson(h);
            var b=Read(json);
            Need(b.gradients.Select(g=>g.colorKeys.Length).SequenceEqual(gn)&&b.gradients.All(g=>g.alphaKeys.Length==2)&&b.curves.Select(c=>c.length).SequenceEqual(cn));
            File.WriteAllText(Path.Combine(root,"native-keys-authored-template.json"),json);
            File.WriteAllText(Path.Combine(root,"native-keys-template-run-id"),run+"\n");
            UnityEngine.Object.DestroyImmediate(h);UnityEngine.Object.DestroyImmediate(b);
        }catch(Exception){EditorApplication.Exit(2);return;}
        Wm01SkyboxBindingDrift.Run();
    }
    public static void Run(){
        string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-skybox-private"));
        var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");
        string run=i>=0&&i+1<args.Length?args[i+1]:"";
        var r=new Receipt{run_id=run,unity_version=Application.unityVersion};int rc=2;
        try{
            r.phase="private_guard";
            Need(Application.isBatchMode&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&r.unity_version=="2021.3.45f2"&&run.Length>0&&
                File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run&&File.ReadAllText(Path.Combine(root,"native-keys-run-id")).Trim()==run);
            r.private_guard=true;r.phase="authored_control";Control(r);
            r.phase="native_input_digest";
            var bytes=File.ReadAllBytes(Path.Combine(root,"native-keys-adapted.json"));Need(bytes.Length>0&&bytes.Length<=1024*1024);
            using(var sha=SHA256.Create())r.input_sha256=BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
            Need(r.input_sha256==File.ReadAllText(Path.Combine(root,"native-keys-adapted.sha256")).Trim()&&
                File.ReadAllText(Path.Combine(root,"native-keys-template-run-id")).Trim()==run);
            string raw=Encoding.UTF8.GetString(bytes);
            r.phase="native_first_load";var a=Read(raw);
            r.phase="native_second_load";var b=Read(raw);
            r.phase="native_array_counts";
            Need(a.gradients.Length==3&&a.curves.Length==3&&b.gradients.Length==3&&b.curves.Length==3);
            r.gradients=3;r.curves=3;r.original_objects_loaded=true;
            r.phase="native_reserialize";
            File.WriteAllText(Path.Combine(root,"native-keys-roundtrip-a.json"),EditorJsonUtility.ToJson(a));
            File.WriteAllText(Path.Combine(root,"native-keys-roundtrip-b.json"),EditorJsonUtility.ToJson(b));
            r.phase="evaluate_grid";
            for(int j=0;j<3;j++){
                Color prev=default(Color);float prevF=0f;
                for(int k=0;k<=16;k++){
                    float t=k/16f;
                    Color v=a.gradients[j].Evaluate(t),w=b.gradients[j].Evaluate(t);
                    float x=a.curves[j].Evaluate(t),y=b.curves[j].Evaluate(t);
                    r.gradient_samples++;r.curve_samples++;
                    if(Finite(v)&&Finite(w))r.finite_gradient_samples++;
                    if(Finite(x)&&Finite(y))r.finite_curve_samples++;
                    if(Same(v,w)&&Same(v,a.gradients[j].Evaluate(t)))r.identical_gradient_samples++;
                    if(Same(x,y)&&Same(x,a.curves[j].Evaluate(t)))r.identical_curve_samples++;
                    if(k>0&&!Same(v,prev))r.changed_gradient_intervals++;
                    if(k>0&&!Same(x,prevF))r.changed_curve_intervals++;
                    prev=v;prevF=x;
                }
            }
            Need(r.gradient_samples==51&&r.curve_samples==51&&r.finite_gradient_samples==51&&r.finite_curve_samples==51&&
                r.identical_gradient_samples==51&&r.identical_curve_samples==51);
            UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);
            r.complete=true;r.phase="complete";rc=0;
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        try{File.WriteAllText(Path.Combine(root,"native-keys-engine-receipt.json"),JsonUtility.ToJson(r));}catch{rc=2;}
        EditorApplication.Exit(rc);
    }
}
