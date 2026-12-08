// Isolated original assembly and MonoScript lookup census. No object instantiation,
// deliberate original script invocation, serialized instance import, game build, or raw identities in receipt.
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
    [Serializable] public class RefCandidate {public string identity,sha;}
    [Serializable] public class RefRow {public string name,identity,version;public RefCandidate[] candidates;}
    [Serializable] public class RefSnapshot {public string run;public int loadedCount;public RefRow[] refs;public int[] nonconcreteFlags=new int[8];}
    // Read already loaded assemblies only, after original lookup and metadata.
    static void ReferenceSnapshot(string dir,Query q) {
        var loaded=AppDomain.CurrentDomain.GetAssemblies();Need(loaded.Length<=4096);
        var target=loaded.Where(a=>a.GetName().Name==q.assembly).ToArray();Need(target.Length==1);
        bool readable;Need(ExactAssemblyBytes(target[0],q,out readable)&&readable);
        var refs=target[0].GetReferencedAssemblies();Need(refs.Length==36);
        var result=new RefSnapshot{run=q.run,loadedCount=loaded.Length,refs=new RefRow[refs.Length]};
        var cache=new System.Collections.Generic.Dictionary<Assembly,string>();
        for(int i=0;i<refs.Length;i++){
            var r=refs[i];Need(!String.IsNullOrEmpty(r.Name)&&r.Version!=null&&!String.IsNullOrEmpty(r.FullName));
            var candidates=loaded.Where(a=>a.GetName().Name==r.Name).ToArray();Need(candidates.Length<=64);
            var row=new RefRow{name=r.Name,identity=r.FullName,version=r.Version.ToString(),candidates=new RefCandidate[candidates.Length]};
            for(int j=0;j<candidates.Length;j++){
                var a=candidates[j];string sha;
                if(!cache.TryGetValue(a,out sha)){
                    sha="";
                    try{var f=new FileInfo(a.Location);if(f.Exists&&f.Length>0&&f.Length<=256L*1024*1024)sha=Sha(a.Location);}catch(Exception){}
                    cache.Add(a,sha);
                }
                row.candidates[j]=new RefCandidate{identity=a.GetName().FullName,sha=sha};
            }
            result.refs[i]=row;
        }
        var types=target[0].GetTypes();Need(types.Length==3032);
        foreach(var t in types){
            if(!typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(t))continue;
            int mask=(t.IsAbstract?1:0)|(t.ContainsGenericParameters?2:0)|(!t.IsClass?4:0);
            result.nonconcreteFlags[mask]++;
        }
        Need(result.nonconcreteFlags[0]==85&&result.nonconcreteFlags.Sum()==87);
        var file=Path.Combine(dir,"reference-identity-private.json");Need(!File.Exists(file));
        File.WriteAllText(file,global::UnityEngine.JsonUtility.ToJson(result));
    }
    [Serializable] public class ImportFrame {
        public ScriptCounts all,representations,runtimeIndex,editorIndex;
        public int runtimeIndexState,editorIndexState;
        public int targetNameRows,targetNameValidTuples,originalClassRows,distinctOriginalClasses,distinctVisibleConcreteScriptables,exactTargetTuples;
        public bool pluginBytesExact,metaBytesExact,guidExact,editorCompatible,anyPlatform,androidCompatible,nativePlugin,reflectionExact,mainAssetPresent;
    }
    [Serializable] public class ImportTrace {
        public string run;
        public bool attempted,synchronousReturned,lockEntered,lockReleased;
        public int targetAssemblyNameCategory;
        public ImportFrame[] frames=new ImportFrame[4];
    }
    static ImportFrame ImportFrameRead(Query q,string metaSha,string guid) {
        var r=new ImportFrame();
        r.pluginBytesExact=Sha(q.plugin)==q.sha;
        r.metaBytesExact=Sha(q.plugin+".meta")==metaSha;
        r.guidExact=global::UnityEditor.AssetDatabase.AssetPathToGUID(q.plugin)==guid;
        var importer=global::UnityEditor.AssetImporter.GetAtPath(q.plugin) as global::UnityEditor.PluginImporter;
        Need(importer!=null);
        r.editorCompatible=importer.GetCompatibleWithEditor();r.anyPlatform=importer.GetCompatibleWithAnyPlatform();
        r.androidCompatible=importer.GetCompatibleWithPlatform(global::UnityEditor.BuildTarget.Android);r.nativePlugin=importer.isNativePlugin;
        var matches=AppDomain.CurrentDomain.GetAssemblies().Where(a=>a.GetName().Name==q.assembly).ToArray();
        Need(matches.Length==1);bool readable;
        var assembly=matches[0];var target=assembly.GetType(q.fullName,false,false);
        r.reflectionExact=ExactAssemblyBytes(assembly,q,out readable)&&readable&&target!=null&&
            typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(target)&&!target.IsAbstract&&!target.ContainsGenericParameters;
        Need(r.reflectionExact&&r.pluginBytesExact&&r.metaBytesExact&&r.guidExact);
        r.mainAssetPresent=global::UnityEditor.AssetDatabase.LoadMainAssetAtPath(q.plugin)!=null;
        var assets=global::UnityEditor.AssetDatabase.LoadAllAssetsAtPath(q.plugin);
        r.all=Count(assets,q);
        r.representations=Count(global::UnityEditor.AssetDatabase.LoadAllAssetRepresentationsAtPath(q.plugin),q);
        r.runtimeIndexState=Index("GetAllRuntimeMonoScripts",q,out r.runtimeIndex);
        r.editorIndexState=Index("GetAllEditorMonoScripts",q,out r.editorIndex);
        var classes=new System.Collections.Generic.HashSet<Type>();
        var concrete=new System.Collections.Generic.HashSet<Type>();
        foreach(var obj in assets) {
            var script=obj as global::UnityEditor.MonoScript;if(script==null)continue;
            string id;long local;
            bool valid=global::UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out id,out local)&&id==guid&&local!=0&&global::UnityEditor.AssetDatabase.GetAssetPath(script)==q.plugin;
            if(script.name==target.Name){r.targetNameRows++;if(valid)r.targetNameValidTuples++;}
            Type t;try{t=script.GetClass();}catch(Exception){continue;}
            if(t==null||t.Assembly!=assembly)continue;
            r.originalClassRows++;classes.Add(t);
            if(t.IsVisible&&t.IsClass&&!t.IsAbstract&&!t.ContainsGenericParameters&&typeof(global::UnityEngine.ScriptableObject).IsAssignableFrom(t))concrete.Add(t);
            if(t==target&&valid)r.exactTargetTuples++;
        }
        r.distinctOriginalClasses=classes.Count;r.distinctVisibleConcreteScriptables=concrete.Count;
        return r;
    }
    static void ReimportTarget(string dir,Query q) {
        var metaSha=Sha(q.plugin+".meta");
        var guid=global::UnityEditor.AssetDatabase.AssetPathToGUID(q.plugin);Need(!String.IsNullOrEmpty(guid));
        var trace=new ImportTrace{run=q.run,targetAssemblyNameCategory=q.assembly=="Assembly-CSharp"?1:q.assembly=="Assembly-CSharp-firstpass"?2:0};
        trace.frames[0]=ImportFrameRead(q,metaSha,guid);trace.frames[1]=ImportFrameRead(q,metaSha,guid);
        Need(global::UnityEngine.JsonUtility.ToJson(trace.frames[0])==global::UnityEngine.JsonUtility.ToJson(trace.frames[1]));
        // Isolate the synchronous importer operation, not a new AppDomain.
        global::UnityEditor.EditorApplication.LockReloadAssemblies();trace.lockEntered=true;
        try{
            trace.attempted=true;
            global::UnityEditor.AssetDatabase.ImportAsset(q.plugin,global::UnityEditor.ImportAssetOptions.ForceUpdate|global::UnityEditor.ImportAssetOptions.ForceSynchronousImport);
            trace.synchronousReturned=true;
            trace.frames[2]=ImportFrameRead(q,metaSha,guid);trace.frames[3]=ImportFrameRead(q,metaSha,guid);
        }finally{global::UnityEditor.EditorApplication.UnlockReloadAssemblies();trace.lockReleased=true;}
        var file=Path.Combine(dir,"target-reimport-private.json");Need(!File.Exists(file));
        File.WriteAllText(file,global::UnityEngine.JsonUtility.ToJson(trace));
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
            ReferenceSnapshot(dir,q);
            ReimportTarget(dir,q);
            r.completed=true;r.failureStage=0;
            File.WriteAllLines(Path.Combine(dir,"package-smoke-result.txt"),new[]{r.run,r.version});exit=0;
        } catch(Exception) { /* No private identifiers, paths or exception text. */ }
        finally {
            if(dir!=null&&Directory.Exists(dir))File.WriteAllText(Path.Combine(dir,"lookup-result.json"),global::UnityEngine.JsonUtility.ToJson(r));
            global::UnityEditor.EditorApplication.Exit(exit);
        }
    }
}
