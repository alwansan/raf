// Disposable editor-only source registration. Never load the serialized asset.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
public static class GradientOriginalImportValidation {
    [Serializable] public class Query {
        public string runId,assembly,fullName,root,scriptPath,scriptSha,scriptMetaSha,scriptGuid,assetSha,metaSha;
        public long scriptId; public int scriptType; public string[] fields;
    }
    [Serializable] public class Result {
        public string runId,unityVersion;
        public int phase,exactGradientArrayFields;
        public bool guardVerified,sourceBytesExact,sourceMetaExact,monoImporter,scriptFound,scriptGuidExact,scriptLocalIdExact,
            scriptClassExact,compiledAssemblyExact,scriptableConcrete,rootFieldFound,sourceAssetUnchanged,completed;
    }
    static void Need(bool v){if(!v)throw new InvalidOperationException("GT source projection check");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(string p){using(var s=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
    static FieldInfo Field(Type t,string n){return t.GetField(n,BindingFlags.DeclaredOnly|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic);}
    public static void Run(){
        var r=new Result{phase=1,unityVersion=global::UnityEngine.Application.unityVersion};string dir=null;int exit=1;
        try{
            dir=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");
            var q=global::UnityEngine.JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(dir,"query.json")));
            Need(q!=null&&q.runId==r.runId&&q.assembly=="Assembly-CSharp"&&q.scriptId==11500000&&q.scriptType==3&&q.fields.Length==3&&q.fields.Distinct().Count()==3&&r.unityVersion=="2021.3.45f2");
            Need(File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.runId);r.guardVerified=true;
            r.phase=2;r.sourceBytesExact=Sha(q.scriptPath)==q.scriptSha;r.sourceMetaExact=Sha(q.scriptPath+".meta")==q.scriptMetaSha;
            Need(r.sourceBytesExact&&r.sourceMetaExact);
            r.phase=3;r.monoImporter=global::UnityEditor.AssetImporter.GetAtPath(q.scriptPath) is global::UnityEditor.MonoImporter;
            var script=global::UnityEditor.AssetDatabase.LoadAssetAtPath<global::UnityEditor.MonoScript>(q.scriptPath);r.scriptFound=script!=null;Need(r.monoImporter&&r.scriptFound);
            string guid;long id;
            Need(global::UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id));
            r.scriptGuidExact=guid==q.scriptGuid&&global::UnityEditor.AssetDatabase.AssetPathToGUID(q.scriptPath)==guid&&global::UnityEditor.AssetDatabase.GUIDToAssetPath(guid)==q.scriptPath;
            r.scriptLocalIdExact=id==q.scriptId;Need(r.scriptGuidExact&&r.scriptLocalIdExact);
            r.phase=4;var t=script.GetClass();
            r.scriptClassExact=t!=null&&t.FullName==q.fullName&&t.Assembly.GetName().Name==q.assembly;Need(r.scriptClassExact);
            var matches=AppDomain.CurrentDomain.GetAssemblies().Where(x=>x.GetName().Name==q.assembly).ToArray();
            r.compiledAssemblyExact=matches.Length==1&&matches[0]==t.Assembly&&Sha(t.Assembly.Location)==Sha("Library/ScriptAssemblies/Assembly-CSharp.dll");
            r.scriptableConcrete=typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(t)&&!t.IsAbstract&&!t.ContainsGenericParameters&&t.IsClass;
            Need(r.compiledAssemblyExact&&r.scriptableConcrete);
            File.WriteAllText(Path.Combine(dir,"loaded-assembly.sha"),Sha(t.Assembly.Location));
            r.phase=5;var field=Field(t,q.root);r.rootFieldFound=field!=null;Need(r.rootFieldFound);
            foreach(var n in q.fields){
                var f=Field(field.FieldType,n);
                if(f!=null&&f.FieldType==typeof(global::UnityEngine.Gradient[]))r.exactGradientArrayFields++;
            }
            r.phase=6;
            r.sourceAssetUnchanged=Sha(Path.Combine(dir,"source.asset"))==q.assetSha&&Sha(Path.Combine(dir,"source.asset.meta"))==q.metaSha;
            Need(r.sourceAssetUnchanged&&r.exactGradientArrayFields==3&&Sha(q.scriptPath)==q.scriptSha&&Sha(q.scriptPath+".meta")==q.scriptMetaSha);
            r.completed=true;r.phase=0;exit=0;
        }catch(Exception){}
        finally{
            if(dir!=null&&Directory.Exists(dir))File.WriteAllText(Path.Combine(dir,"source-projection-result.json"),global::UnityEngine.JsonUtility.ToJson(r));
            global::UnityEditor.EditorApplication.Exit(exit);
        }
    }
}
