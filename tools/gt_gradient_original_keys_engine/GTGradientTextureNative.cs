// Authored isolated engine probe. Original code and original assets never enter Assets.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;

public static class GTGradientTextureNative {
    const string Asset="Assets/GTGradientKeys.asset";
    [Serializable] sealed class Entry { public int mode; public float[] rgb,alpha; public int[] ct,at; }
    [Serializable] sealed class Query { public string runId;public Entry[] entries; }
    [Serializable] sealed class Row {
        public int slot,phase;
        public bool modeSupported,created,initialCounts,initialMode,initialRgb,initialAlpha,initialTimes,
            reloaded,reloadCounts,reloadMode,reloadRgb,reloadAlpha,reloadTimes,evaluationExact,evaluationFinite;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion;
        public int phase,exceptionKind;
        public bool guard,isolated,queryExact,saved,reopened,complete;
        public Row[] rows=new Row[9];
    }
    static void Need(bool v){if(!v)throw new InvalidOperationException("contract");}
    static string Arg(string key){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,key);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Hash(string path){using(var h=SHA256.Create())using(var s=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
    static int Bits(float f)=>BitConverter.ToInt32(BitConverter.GetBytes(f),0);
    static bool Finite(float x)=>!float.IsNaN(x)&&!float.IsInfinity(x);
    static int Time(float x)=>Mathf.RoundToInt(x*65535f);
    static void Save(string dir,Report r)=>File.WriteAllText(Path.Combine(dir,"gradient-keys-result.json"),JsonUtility.ToJson(r));
    static bool ColorBits(Color a,Color b)=>Bits(a.r)==Bits(b.r)&&Bits(a.g)==Bits(b.g)&&Bits(a.b)==Bits(b.b)&&Bits(a.a)==Bits(b.a);
    static bool ColorFinite(Color c)=>Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a);
    static void Check(Gradient g,Entry e,Row row,bool reload){
        var c=g.colorKeys;var a=g.alphaKeys;
        bool counts=c.Length==e.ct.Length&&a.Length==e.at.Length;
        bool mode=(int)g.mode==e.mode;
        bool rgb=counts&&c.SelectMany(x=>new[]{Bits(x.color.r),Bits(x.color.g),Bits(x.color.b)}).SequenceEqual(e.rgb.Select(Bits));
        bool alpha=counts&&a.Select(x=>Bits(x.alpha)).SequenceEqual(e.alpha.Select(Bits));
        bool times=counts&&c.Select(x=>Time(x.time)).SequenceEqual(e.ct)&&a.Select(x=>Time(x.time)).SequenceEqual(e.at);
        if(reload){row.reloadCounts=counts;row.reloadMode=mode;row.reloadRgb=rgb;row.reloadAlpha=alpha;row.reloadTimes=times;}
        else{row.initialCounts=counts;row.initialMode=mode;row.initialRgb=rgb;row.initialAlpha=alpha;row.initialTimes=times;}
    }
    public static void Run(){
        var r=new Report{phase=1,unityVersion=Application.unityVersion};string dir=null;int exit=2;
        try{
            dir=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");
            string qp=Path.Combine(dir,"texture-query.json"),pin=Hash(qp);
            var q=JsonUtility.FromJson<Query>(File.ReadAllText(qp));
            Need(q!=null&&q.runId==r.runId&&q.entries.Length==9&&r.unityVersion=="2021.3.45f2");
            r.guard=File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.runId;
            r.isolated=Directory.GetFiles("Assets","*.cs",SearchOption.AllDirectories).Length==2&&Directory.GetFiles("Assets","*.dll",SearchOption.AllDirectories).Length==0&&Directory.GetFiles("Assets","*.asset",SearchOption.AllDirectories).Length==0;
            Need(r.guard&&r.isolated);EditorSettings.serializationMode=SerializationMode.ForceText;
            var obj=ScriptableObject.CreateInstance<GTTextureReferenceWitness>();
            obj.first=new Gradient[3];obj.second=new Gradient[3];obj.third=new Gradient[3];
            var arrays=new[]{obj.first,obj.second,obj.third};var samples=new Color[9,17];
            r.phase=2;
            for(int i=0;i<9;i++){
                var e=q.entries[i];var row=new Row{slot=i,phase=1};r.rows[i]=row;Save(dir,r);
                Need(e.ct.Length>=2&&e.ct.Length<=8&&e.at.Length>=2&&e.at.Length<=8&&e.rgb.Length==3*e.ct.Length&&e.alpha.Length==e.at.Length);
                row.modeSupported=Enum.IsDefined(typeof(GradientMode),e.mode);Need(row.modeSupported);
                var c=Enumerable.Range(0,e.ct.Length).Select(k=>new GradientColorKey(new Color(e.rgb[3*k],e.rgb[3*k+1],e.rgb[3*k+2],1f),e.ct[k]/65535f)).ToArray();
                var a=Enumerable.Range(0,e.at.Length).Select(k=>new GradientAlphaKey(e.alpha[k],e.at[k]/65535f)).ToArray();
                var g=new Gradient();g.SetKeys(c,a);g.mode=(GradientMode)e.mode;arrays[i/3][i%3]=g;row.created=true;
                Check(g,e,row,false);row.evaluationFinite=true;
                for(int k=0;k<17;k++){var v=g.Evaluate(k/16f);samples[i,k]=v;row.evaluationFinite&=ColorFinite(v);}
                row.phase=2;Save(dir,r);
            }
            r.phase=3;AssetDatabase.CreateAsset(obj,Asset);AssetDatabase.SaveAssets();
            AssetDatabase.ForceReserializeAssets(new[]{Asset},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
            r.saved=File.Exists(Asset)&&File.Exists(Asset+".meta");Need(r.saved);Resources.UnloadAsset(obj);obj=null;
            AssetDatabase.ImportAsset(Asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            obj=AssetDatabase.LoadAssetAtPath<GTTextureReferenceWitness>(Asset);r.reopened=obj!=null;Need(r.reopened);
            arrays=new[]{obj.first,obj.second,obj.third};Need(arrays.All(x=>x!=null&&x.Length==3));r.phase=4;
            for(int i=0;i<9;i++){
                var row=r.rows[i];var g=arrays[i/3][i%3];row.reloaded=g!=null;Need(row.reloaded);
                Check(g,q.entries[i],row,true);row.evaluationExact=true;
                for(int k=0;k<17;k++){var v=g.Evaluate(k/16f);row.evaluationFinite&=ColorFinite(v);row.evaluationExact&=ColorBits(v,samples[i,k]);}
                row.phase=0;Save(dir,r);
            }
            r.queryExact=Hash(qp)==pin;
            r.complete=r.queryExact&&r.rows.All(x=>x.modeSupported&&x.created&&x.initialCounts&&x.initialMode&&x.initialRgb&&x.initialAlpha&&x.initialTimes&&x.reloaded&&x.reloadCounts&&x.reloadMode&&x.reloadRgb&&x.reloadAlpha&&x.reloadTimes&&x.evaluationExact&&x.evaluationFinite);
            r.phase=0;exit=r.complete?0:2;
        }catch(Exception e){r.exceptionKind=e is InvalidOperationException?1:e is IOException?2:e is ArgumentException?3:e is NullReferenceException?4:5;}
        finally{if(dir!=null&&Directory.Exists(dir))Save(dir,r);EditorApplication.Exit(exit);}
    }
}
