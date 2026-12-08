// Isolated original assembly and MonoScript lookup census. No object instantiation,
// script invocation, asset import, game build, or raw identities in the receipt.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
public static class GTGradientPackageSmoke {
    [Serializable] public class Query {
        public string run,assembly,fullName,plugin,sha;
        public string[] closure;
    }
    [Serializable] public class ScriptCounts {
        public int objects,monoScripts,nullClasses,getClassErrors,fullNameMatches,assemblyMatches,scriptableMatches,exactByteMatches,validTupleMatches,exactPluginPathMatches;
    }
    [Serializable] public class Result {
        public string run,version;
        public bool completed,pluginBytesExact,pluginImporterPresent,pluginEditorCompatible,pluginAnyPlatform,pluginAndroidCompatible,pluginNative,mainAssetPresent;
        public int failureStage,loadedAssemblyCount,closureLoadedNames,targetLoadedAssemblies,targetLoadedBytesExact,targetLoadedLocationsReadable,reflectionTypeMatches,reflectionScriptableMatches,reflectionAbstractMatches,reflectionGenericMatches,reflectionErrors;
        public int runtimeIndexState,editorIndexState,representationState,allAssetsState;
        public ScriptCounts allAssets=new ScriptCounts(),representations=new ScriptCounts(),runtimeIndex=new ScriptCounts(),editorIndex=new ScriptCounts();
    }
    static void Need(bool v) { if(!v)throw new InvalidOperationException("GT lookup check"); }
    static string Arg(string name) { var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1]; }
    static string Sha(string p) { using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant(); }
    static bool ExactAssemblyBytes(Assembly a,Query q,out bool readable) {
        readable=false;
        try { string p=a.Location;if(string.IsNullOrEmpty(p)||!File.Exists(p))return false;var sha=Sha(p);readable=true;return sha==q.sha; }
        catch(Exception) { return false; }
    }
    static ScriptCounts Count(global::UnityEngine.Object[] assets,Query q) {
        var c=new ScriptCounts();Need(assets!=null&&assets.Length<=200000);c.objects=assets.Length;
        foreach(var obj in assets) {
            var s=obj as global::UnityEditor.MonoScript;if(s==null)continue;c.monoScripts++;
            Type t;
            try { t=s.GetClass(); } catch(Exception) { c.getClassErrors++;continue; }
            if(t==null){c.nullClasses++;continue;}
            if(t.FullName!=q.fullName)continue;c.fullNameMatches++;
            if(t.Assembly.GetName().Name!=q.assembly)continue;c.assemblyMatches++;
            if(!typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(t))continue;c.scriptableMatches++;
            bool readable;if(ExactAssemblyBytes(t.Assembly,q,out readable))c.exactByteMatches++;
            string guid;long local;
            if(global::UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(s,out guid,out local)&&!string.IsNullOrEmpty(guid)&&local!=0)c.validTupleMatches++;
            if(global::UnityEditor.AssetDatabase.GetAssetPath(s)==q.plugin)c.exactPluginPathMatches++;
        }
        return c;
    }
    // The public runtime/editor script index API is optional, resolved by exact signature.
    static int Index(string method,Query q,out ScriptCounts counts) {
        counts=new ScriptCounts();
        var m=typeof(global::UnityEditor.MonoImporter).GetMethod(method,BindingFlags.Public|BindingFlags.Static,null,Type.EmptyTypes,null);
        if(m==null||m.ReturnType!=typeof(global::UnityEditor.MonoScript[]))return 0;
        try { counts=Count((global::UnityEditor.MonoScript[])m.Invoke(null,null),q);return 1; }
        catch(Exception) { return 2; }
    }
    public static void Run() {
        var r=new Result{version=global::UnityEngine.Application.unityVersion,failureStage=1};string dir=null;int exit=1;
        try {
            dir=Arg("-gtMipPrivate");r.run=Arg("-gtMipRunId");
            Need(File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.run&&r.version=="2021.3.45f2");
            Need(typeof(GradientOriginalImportValidation).Assembly==typeof(GTGradientPackageSmoke).Assembly);
            var q=global::UnityEngine.JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(dir,"lookup-query.json")));
            Need(q!=null&&q.run==r.run&&q.closure!=null&&q.closure.Length==21&&q.closure.Distinct().Count()==21&&q.closure.Contains(q.assembly));
            r.failureStage=2;r.pluginBytesExact=Sha(q.plugin)==q.sha;Need(r.pluginBytesExact);
            var importer=global::UnityEditor.AssetImporter.GetAtPath(q.plugin) as global::UnityEditor.PluginImporter;
            r.pluginImporterPresent=importer!=null;
            if(importer!=null) {
                r.pluginEditorCompatible=importer.GetCompatibleWithEditor();
                r.pluginAnyPlatform=importer.GetCompatibleWithAnyPlatform();
                r.pluginAndroidCompatible=importer.GetCompatibleWithPlatform(global::UnityEditor.BuildTarget.Android);
                r.pluginNative=importer.isNativePlugin;
            }
            r.failureStage=3;
            var assemblies=AppDomain.CurrentDomain.GetAssemblies();Need(assemblies.Length<=4096);
            r.loadedAssemblyCount=assemblies.Length;
            var loadedNames=assemblies.Select(a=>a.GetName().Name).Distinct().ToArray();
            r.closureLoadedNames=q.closure.Count(n=>loadedNames.Contains(n));
            foreach(var a in assemblies.Where(a=>a.GetName().Name==q.assembly)) {
                r.targetLoadedAssemblies++;bool readable;
                if(ExactAssemblyBytes(a,q,out readable))r.targetLoadedBytesExact++;
                if(readable)r.targetLoadedLocationsReadable++;
                try {
                    var t=a.GetType(q.fullName,false,false);if(t==null)continue;r.reflectionTypeMatches++;
                    if(typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(t))r.reflectionScriptableMatches++;
                    if(t.IsAbstract)r.reflectionAbstractMatches++;
                    if(t.ContainsGenericParameters)r.reflectionGenericMatches++;
                } catch(Exception) { r.reflectionErrors++; }
            }
            r.failureStage=4;
            try { r.mainAssetPresent=global::UnityEditor.AssetDatabase.LoadMainAssetAtPath(q.plugin)!=null; } catch(Exception) {}
            try { r.allAssets=Count(global::UnityEditor.AssetDatabase.LoadAllAssetsAtPath(q.plugin),q);r.allAssetsState=1; } catch(Exception) {r.allAssetsState=2;}
            try { r.representations=Count(global::UnityEditor.AssetDatabase.LoadAllAssetRepresentationsAtPath(q.plugin),q);r.representationState=1; } catch(Exception) {r.representationState=2;}
            r.runtimeIndexState=Index("GetAllRuntimeMonoScripts",q,out r.runtimeIndex);
            r.editorIndexState=Index("GetAllEditorMonoScripts",q,out r.editorIndex);
            GTRegistrationMetadata.Write(dir,q.assembly,q.fullName,q.sha);
            r.completed=true;r.failureStage=0;
            File.WriteAllLines(Path.Combine(dir,"package-smoke-result.txt"),new[]{r.run,r.version});exit=0;
        } catch(Exception) { /* No private identifiers, paths or exception text. */ }
        finally {
            if(dir!=null&&Directory.Exists(dir))File.WriteAllText(Path.Combine(dir,"lookup-result.json"),global::UnityEngine.JsonUtility.ToJson(r));
            global::UnityEditor.EditorApplication.Exit(exit);
        }
    }
}
