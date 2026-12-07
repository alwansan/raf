// Editor-only diagnostic. Never build a player or write an original resource.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class GradientOriginalImportValidation {
    [Serializable] public class Entry { public int mode; public float[] rgb,alpha; public int[] ct,at; }
    [Serializable] public class Query {
        public string runId,plugin,pluginSha,assembly,fullName,root,assetGuid,scriptGuid,assetSha,metaSha;
        public string[] fields; public Entry[] entries; public long assetId,scriptId; public int scriptType;
    }
    [Serializable] public class Result {
        public string runId,unityVersion;
        public bool guardVerified,originalPluginBytes,scriptClassExact,scriptTupleKnown,originalPointerUnchanged,projectionPointerChanged,assetMetaExact,assetGuidExact,assetLocalIdExact,assetClassExact,assetScriptExact,sourcePrivateUnchanged,completed;
        public int failureStage,arrays,gradients,colorCountExact,alphaCountExact,modeExact,colorValuesExact,alphaValuesExact,colorTimesQuantizedExact,alphaTimesQuantizedExact;
    }
    static void Need(bool v) { if (!v) throw new InvalidOperationException("GT gradient diagnostic check"); }
    static string Arg(string name) { var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1]; }
    static string Sha(string p) { using(var s=File.OpenRead(p))using(var h=SHA256.Create()) return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant(); }
    static bool Bits(float a,float b) { return BitConverter.ToInt32(BitConverter.GetBytes(a),0)==BitConverter.ToInt32(BitConverter.GetBytes(b),0); }
    static bool Quant(float t,int q) { return !float.IsNaN(t)&&!float.IsInfinity(t)&&t>=0f&&t<=1f&&global::UnityEngine.Mathf.RoundToInt(t*65535f)==q; }
    static FieldInfo Field(Type t,string name) { return t.GetField(name,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly); }
    static void Compare(global::UnityEngine.Gradient g,Entry e,Result r) {
        if(g==null)return;
        r.gradients++;
        var ck=g.colorKeys;var ak=g.alphaKeys;
        if((int)g.mode==e.mode)r.modeExact++;
        if(ck.Length==e.ct.Length && e.rgb.Length==3*ck.Length) {
            r.colorCountExact++;
            if(ck.Select((k,i)=>Bits(k.color.r,e.rgb[3*i])&&Bits(k.color.g,e.rgb[3*i+1])&&Bits(k.color.b,e.rgb[3*i+2])).All(x=>x))r.colorValuesExact++;
            if(ck.Select((k,i)=>Quant(k.time,e.ct[i])).All(x=>x))r.colorTimesQuantizedExact++;
        }
        if(ak.Length==e.at.Length && e.alpha.Length==ak.Length) {
            r.alphaCountExact++;
            if(ak.Select((k,i)=>Bits(k.alpha,e.alpha[i])).All(x=>x))r.alphaValuesExact++;
            if(ak.Select((k,i)=>Quant(k.time,e.at[i])).All(x=>x))r.alphaTimesQuantizedExact++;
        }
    }
    public static void Run() {
        var r=new Result{unityVersion=global::UnityEngine.Application.unityVersion,failureStage=1}; string dir=null; int exit=1;
        try {
            dir=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");
            Need(File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.runId);
            var q=global::UnityEngine.JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(dir,"query.json")));
            Need(q.runId==r.runId&&q.entries.Length==9&&q.fields.Length==3&&r.unityVersion=="2021.3.45f2");r.guardVerified=true;
            r.failureStage=2;
            r.originalPluginBytes=Sha(q.plugin)==q.pluginSha;Need(r.originalPluginBytes);
            r.failureStage=3;
            var ms=global::UnityEditor.AssetDatabase.LoadAllAssetsAtPath(q.plugin).OfType<global::UnityEditor.MonoScript>().Where(s=>{var t=s.GetClass();return t!=null&&t.FullName==q.fullName&&t.Assembly.GetName().Name==q.assembly&&typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(t);}).ToArray();
            Need(ms.Length==1);var script=ms[0];var type=script.GetClass();r.scriptClassExact=true;
            r.failureStage=4;
            string guid;long id;Need(global::UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id)&&Regex.IsMatch(guid,"^[0-9a-f]{32}$")&&id!=0);r.scriptTupleKnown=true;
            r.failureStage=5;
            string original=Path.Combine(dir,"source.asset"),meta=original+".meta";
            Need(Sha(original)==q.assetSha&&Sha(meta)==q.metaSha);
            r.failureStage=6;
            const string rel="Assets/GTGradientOriginal.asset";Need(!File.Exists(rel)&&!File.Exists(rel+".meta"));
            if(guid==q.scriptGuid&&id==q.scriptId&&q.scriptType==3) { File.Copy(original,rel);r.originalPointerUnchanged=true; }
            else {
                // Only a disposable copy gets an evidence-based script pointer.
                string yaml=File.ReadAllText(original);
                var pat=new Regex(@"(?m)^([ \t]*m_Script:[ \t]*)\{fileID:[ \t]*"+Regex.Escape(q.scriptId.ToString(System.Globalization.CultureInfo.InvariantCulture))+@",[ \t]*guid:[ \t]*"+Regex.Escape(q.scriptGuid)+@",[ \t]*type:[ \t]*"+q.scriptType+@"\}([ \t]*\r?)$");
                Need(pat.Matches(yaml).Count==1);
                string changed=pat.Replace(yaml,m=>m.Groups[1].Value+"{fileID: "+id.ToString(System.Globalization.CultureInfo.InvariantCulture)+", guid: "+guid+", type: 3}"+m.Groups[2].Value);
                Need(changed!=yaml);File.WriteAllText(rel,changed,new System.Text.UTF8Encoding(false));r.projectionPointerChanged=true;
            }
            File.Copy(meta,rel+".meta");r.assetMetaExact=Sha(rel+".meta")==q.metaSha;Need(r.assetMetaExact);
            r.failureStage=7;
            global::UnityEditor.AssetDatabase.ImportAsset(rel,global::UnityEditor.ImportAssetOptions.ForceSynchronousImport|global::UnityEditor.ImportAssetOptions.ForceUpdate);
            var obj=global::UnityEditor.AssetDatabase.LoadAssetAtPath<global::UnityEngine.ScriptableObject>(rel);Need(obj!=null);
            r.failureStage=8;
            string ag;long ai;Need(global::UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out ag,out ai));
            r.assetGuidExact=ag==q.assetGuid;r.assetLocalIdExact=ai==q.assetId;r.assetClassExact=obj.GetType()==type;r.assetScriptExact=global::UnityEditor.MonoScript.FromScriptableObject(obj)==script;
            Need(r.assetGuidExact&&r.assetLocalIdExact&&r.assetClassExact&&r.assetScriptExact);
            r.failureStage=9;
            var root=Field(type,q.root);Need(root!=null);var data=root.GetValue(obj);Need(data!=null);
            r.failureStage=10;
            for(int i=0;i<3;i++) {
                var f=Field(data.GetType(),q.fields[i]);Need(f!=null&&f.FieldType==typeof(global::UnityEngine.Gradient[]));
                var arr=f.GetValue(data) as global::UnityEngine.Gradient[];Need(arr!=null&&arr.Length==3);r.arrays++;
                for(int j=0;j<3;j++)Compare(arr[j],q.entries[3*i+j],r);
            }
            r.failureStage=11;
            r.sourcePrivateUnchanged=Sha(original)==q.assetSha&&Sha(meta)==q.metaSha;
            Need(r.sourcePrivateUnchanged);r.completed=true;r.failureStage=0;exit=0;
        } catch(Exception) { /* Private result only, no original names or values. */ }
        finally {
            if(dir!=null&&Directory.Exists(dir))File.WriteAllText(Path.Combine(dir,"gradient-editor-result.json"),global::UnityEngine.JsonUtility.ToJson(r));
            global::UnityEditor.EditorApplication.Exit(exit);
        }
    }
}
