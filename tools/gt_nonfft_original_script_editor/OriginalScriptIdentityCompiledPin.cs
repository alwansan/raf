// Private, batch-only compiled original MonoScript identity probe.
 // No scene load, object instantiation, dispatch, or asset mutation.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class OriginalScriptIdentityValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Query {
        public string runId,path,sha,metaSha,guid,assembly,fullName;
        public string[] fields;
    }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,sourceBytesExact,metaBytesExact,monoImporter,scriptAssetLoaded,
            guidExact,localFileIdExact,compiledClassFound,fullNameExact,assemblyExact,
            monoBehaviourClass,sourceUnchanged,metaUnchanged;
        public int rows,uniqueDeclaredFields,exactComputeShaderTypeRows,serializablePublicInstanceRows;
    }
    static void Need(bool ok){if(!ok)throw new InvalidOperationException("GT_original_script_identity");}
    static string Arg(string key){
        var a=Environment.GetCommandLineArgs();
        var ix=Enumerable.Range(0,a.Length).Where(i=>a[i]==key).ToArray();
        Need(ix.Length==1&&ix[0]+1<a.Length);return a[ix[0]+1];
    }
    static bool Match(string s,string p)=>s!=null&&Regex.IsMatch(s,p,RegexOptions.CultureInvariant);
    static string Hash(string p){
        var f=new FileInfo(p);
        Need(f.Exists&&f.Length>0&&f.Length<=8*1024*1024&&(f.Attributes&FileAttributes.ReparsePoint)==0);
        using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();
    }
    static string AssetPath(string p){
        Need(p!=null&&p.Length<=1024&&p.EndsWith(".cs",StringComparison.Ordinal)&&
            (p.StartsWith("Assets/Scripts/",StringComparison.Ordinal)||p.StartsWith("Assets/Plugins/",StringComparison.Ordinal))&&
            p.Split('/').All(s=>Match(s,@"^[A-Za-z0-9_.-]{1,256}$")&&s!="."&&s!=".."));
        var absolute=Path.GetFullPath(Path.Combine(Application.dataPath,p.Substring("Assets/".Length)));
        Need(absolute.StartsWith(Path.GetFullPath(Application.dataPath)+Path.DirectorySeparatorChar,StringComparison.Ordinal));
        for(var d=new DirectoryInfo(Path.GetDirectoryName(absolute));d!=null;d=d.Parent){
            Need(d.Exists&&(d.Attributes&FileAttributes.ReparsePoint)==0);
            if(d.FullName==Path.GetFullPath(Application.dataPath))return absolute;
        }
        throw new InvalidOperationException("GT_original_script_identity_path");
    }
    [Serializable] sealed class CompiledPin {
        public string runId,sha256;
        public long bytes;
    }
    static void PinLoadedAssembly(Type t,Query q){
        // A private same-run observation, never publish paths or digest.
        var root=Path.GetFullPath(Path.Combine(Application.dataPath,"../Library/ScriptAssemblies"));
        var want=Path.GetFullPath(Path.Combine(root,q.assembly+".dll"));
        Need(Path.GetFullPath(t.Assembly.Location)==want&&Path.GetDirectoryName(want)==root);
        var file=new FileInfo(want);
        Need(file.Exists&&file.Length>0&&file.Length<=128L*1024*1024&&(file.Attributes&FileAttributes.ReparsePoint)==0);
        string hash;
        using(var h=SHA256.Create())using(var input=file.OpenRead())
            hash=BitConverter.ToString(h.ComputeHash(input)).Replace("-","").ToLowerInvariant();
        using(var stream=new FileStream(Path.Combine(Priv,"compiled-assembly-pin.json"),FileMode.CreateNew,FileAccess.Write))
        using(var writer=new StreamWriter(stream))writer.Write(JsonUtility.ToJson(new CompiledPin{runId=q.runId,sha256=hash,bytes=file.Length},true));
    }
    public static void Run(){
        // Never write an output file until the private-run guard is satisfied.
        var r=new Result{unityVersion=Application.unityVersion,phase="guard"};
        bool guarded=false;
        try{
            r.runId=Arg("-gtMipRunId");
            Need(Application.isBatchMode&&r.unityVersion=="2021.3.45f2"&&
                Match(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&
                Arg("-gtMipPrivate")==Priv&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            Need(File.Exists(Path.Combine(Priv,"query.json"))&&new FileInfo(Path.Combine(Priv,"query.json")).Length<=65536&&
                !File.Exists(Path.Combine(Priv,"script-identity-result.json")));
            r.guardVerified=guarded=true;r.phase="query";
            var q=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json")));
            Need(q!=null&&q.runId==r.runId&&Match(q.sha,@"^[0-9a-f]{64}$")&&Match(q.metaSha,@"^[0-9a-f]{64}$")&&
                Match(q.guid,@"^[0-9a-f]{32}$")&&q.guid.Any(c=>c!='0')&&
                Match(q.assembly,@"^[A-Za-z_][A-Za-z0-9_.-]{0,127}$")&&
                Match(q.fullName,@"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$")&&q.fullName.Length<=768&&
                q.fields!=null&&q.fields.Length==9&&q.fields.All(f=>Match(f,@"^[A-Za-z_][A-Za-z0-9_]{0,255}$")));
            var p=AssetPath(q.path);r.rows=q.fields.Length;
            r.sourceBytesExact=Hash(p)==q.sha;r.metaBytesExact=Hash(p+".meta")==q.metaSha;
            Need(r.sourceBytesExact&&r.metaBytesExact);r.phase="imported_identity";
            r.monoImporter=AssetImporter.GetAtPath(q.path) is MonoImporter;
            var script=AssetDatabase.LoadAssetAtPath<MonoScript>(q.path);
            r.scriptAssetLoaded=script!=null;
            r.guidExact=AssetDatabase.AssetPathToGUID(q.path)==q.guid&&AssetDatabase.GUIDToAssetPath(q.guid)==q.path;
            if(script!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out string g,out long id))
                r.localFileIdExact=g==q.guid&&id==11500000;
            Need(r.monoImporter&&r.scriptAssetLoaded&&r.guidExact&&r.localFileIdExact);
            r.phase="compiled_type";
            var t=script.GetClass();r.compiledClassFound=t!=null;
            if(t!=null){
                r.fullNameExact=t.FullName==q.fullName;
                r.assemblyExact=t.Assembly.GetName().Name==q.assembly;
                r.monoBehaviourClass=t.IsClass&&!t.IsAbstract&&!t.ContainsGenericParameters&&typeof(MonoBehaviour).IsAssignableFrom(t);
            }
            Need(r.compiledClassFound&&r.fullNameExact&&r.assemblyExact&&r.monoBehaviourClass);
            r.phase="declared_fields";
            var declared=t.GetFields(BindingFlags.DeclaredOnly|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static);
            foreach(var name in q.fields){
                var matches=declared.Where(f=>f.Name==name).ToArray();
                if(matches.Length!=1)continue;
                r.uniqueDeclaredFields++;var f=matches[0];
                if(f.FieldType==typeof(ComputeShader))r.exactComputeShaderTypeRows++;
                if(f.FieldType==typeof(ComputeShader)&&f.IsPublic&&!f.IsStatic&&!f.IsInitOnly&&!f.IsLiteral&&!f.IsNotSerialized)
                    r.serializablePublicInstanceRows++;
            }
            r.sourceUnchanged=Hash(p)==q.sha;r.metaUnchanged=Hash(p+".meta")==q.metaSha;
            Need(r.uniqueDeclaredFields==9&&r.exactComputeShaderTypeRows==9&&r.serializablePublicInstanceRows==9&&r.sourceUnchanged&&r.metaUnchanged);
            PinLoadedAssembly(t,q);
            r.phase="complete";
        }catch(Exception){}
        finally{
            try{
                if(guarded){
                    using(var stream=new FileStream(Path.Combine(Priv,"script-identity-result.json"),FileMode.CreateNew,FileAccess.Write))
                    using(var writer=new StreamWriter(stream))writer.Write(JsonUtility.ToJson(r,true));
                }
            }finally{EditorApplication.Exit(r.phase=="complete"?0:1);}
        }
    }
}
