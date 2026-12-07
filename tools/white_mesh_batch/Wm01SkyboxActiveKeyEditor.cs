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
    [Serializable] sealed class ModeRow {public int public_mode;public string native_json;}
    [Serializable] sealed class ModePacket {public string run_id;public ModeRow[] gradient,curve_pre,curve_post;}
    static void SaveModes(string root,string run){
        var holder=ScriptableObject.CreateInstance<Wm01NativeKeyHolder>();
        var p=new ModePacket{run_id=run};
        holder.curves=new AnimationCurve[0];
        p.gradient=Enum.GetValues(typeof(GradientMode)).Cast<GradientMode>().Distinct().Select(v=>{
            var g=new Gradient();g.mode=v;holder.gradients=new[]{g};
            return new ModeRow{public_mode=(int)g.mode,native_json=EditorJsonUtility.ToJson(holder)};
        }).ToArray();
        holder.gradients=new Gradient[0];
        var modes=Enum.GetValues(typeof(WrapMode)).Cast<WrapMode>().Distinct().ToArray();
        p.curve_pre=modes.Select(v=>{
            var c=new AnimationCurve(new Keyframe(0f,0f),new Keyframe(1f,1f));c.preWrapMode=v;holder.curves=new[]{c};
            return new ModeRow{public_mode=(int)c.preWrapMode,native_json=EditorJsonUtility.ToJson(holder)};
        }).ToArray();
        p.curve_post=modes.Select(v=>{
            var c=new AnimationCurve(new Keyframe(0f,0f),new Keyframe(1f,1f));c.postWrapMode=v;holder.curves=new[]{c};
            return new ModeRow{public_mode=(int)c.postWrapMode,native_json=EditorJsonUtility.ToJson(holder)};
        }).ToArray();
        File.WriteAllText(Path.Combine(root,"native-keys-authored-modes.json"),JsonUtility.ToJson(p));
        UnityEngine.Object.DestroyImmediate(holder);
    }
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
            SaveModes(root,run);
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
            r.phase="native_first_load";var a=Construct(raw);
            r.phase="native_second_load";var b=Construct(raw);
            r.phase="native_array_counts";
            Need(a.gradients.Length==3&&a.curves.Length==3&&b.gradients.Length==3&&b.curves.Length==3);
            r.gradients=3;r.curves=3;r.original_objects_loaded=true;
            r.phase="native_reserialize";
            File.WriteAllText(Path.Combine(root,"native-keys-roundtrip-a.json"),ActiveReadback(a));
            File.WriteAllText(Path.Combine(root,"native-keys-roundtrip-b.json"),ActiveReadback(b));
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
            var grid=Grid(a);Need(grid.SequenceEqual(Grid(b))&&grid.SequenceEqual(Grid(a)));
            File.WriteAllBytes(Path.Combine(root,"native-keys-editor-grid.bytes"),grid);
            UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);
            r.complete=true;r.phase="complete";rc=0;
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        try{File.WriteAllText(Path.Combine(root,"native-keys-engine-receipt.json"),JsonUtility.ToJson(r));}catch{rc=2;}
        EditorApplication.Exit(rc);
    }
}
