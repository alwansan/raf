// Authored-only Unity importer registration controls. No game assets or scripts.
// Count exact class/assembly/byte/asset tuple observations without instantiation.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
public static class GTGradientPackageSmoke {
    const string CanaryAssembly="GTRegistrationCanary", CanaryType="GTRegistrationFixtures.GTRegistrationCanary";
    const string ControlAssembly="GTRegistrationSourceControl", ControlType="GTRegistrationFixtures.GTRegistrationSourceControl";
    const string CanarySource="Assets/Canary/GTRegistrationCanary.cs";
    const string ControlSource="Assets/SourceControl/GTRegistrationSourceControl.cs";
    const string Plugin="Assets/Plugins/GTOriginal/GTRegistrationCanary.dll";
    [Serializable] public class Query { public string run,phase,sha; }
    [Serializable] public class Counts {
        public int objects,monoScripts,nullClasses,getClassErrors,exactTypes,scriptableTypes,exactBytes,validTuples,pathMatches;
    }
    [Serializable] public class Result {
        public string run,phase,version,compiledCanarySha,canaryTupleFingerprint;
        public bool completed,pluginImporterPresent,pluginEditorCompatible,pluginAnyPlatform,pluginAndroidCompatible,pluginNative,pluginBytesExact;
        public int failureStage,loadedCanaryAssemblies,loadedCanaryExactBytes,reflectionCanaryTypes,reflectionScriptableTypes;
        public int canaryAllState,canaryRepresentationsState,runtimeIndexState,editorIndexState,sourceControlState;
        public bool canaryTupleReplay,sourceTupleReplay;
        public Counts canaryAll=new Counts(),canaryRepresentations=new Counts(),runtimeIndex=new Counts(),editorIndex=new Counts(),sourceControl=new Counts();
    }
    struct TupleKey { public string guid;public long local; }
    static void Need(bool v) { if(!v)throw new InvalidOperationException("GT authored registration check"); }
    static string Arg(string name) { var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1]; }
    static string Sha(string p) { using(var f=File.OpenRead(p))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant(); }
    static bool Bytes(Assembly a,string sha) {
        try { return !String.IsNullOrEmpty(a.Location)&&File.Exists(a.Location)&&Sha(a.Location)==sha; }
        catch(Exception) { return false; }
    }
    static bool Key(MonoScript s,string path,out TupleKey key) {
        key=new TupleKey();
        string guid;long local;
        if(AssetDatabase.GetAssetPath(s)!=path||!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(s,out guid,out local)||
           String.IsNullOrEmpty(guid)||local==0||AssetDatabase.AssetPathToGUID(path)!=guid||AssetDatabase.GUIDToAssetPath(guid)!=path)return false;
        key.guid=guid;key.local=local;return true;
    }
    static string Fingerprint(TupleKey k) { using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(System.Text.Encoding.UTF8.GetBytes(k.guid+":"+k.local.ToString(System.Globalization.CultureInfo.InvariantCulture)))).Replace("-","").ToLowerInvariant(); }
    static bool Same(TupleKey a,TupleKey b) { return !String.IsNullOrEmpty(a.guid)&&a.guid==b.guid&&a.local!=0&&a.local==b.local; }
    static Counts Count(UnityEngine.Object[] assets,string full,string asm,string path,string sha,out TupleKey exact) {
        exact=new TupleKey();var c=new Counts();Need(assets!=null&&assets.Length<=200000);c.objects=assets.Length;
        foreach(var obj in assets) {
            var s=obj as MonoScript;if(s==null)continue;c.monoScripts++;
            Type t;
            try { t=s.GetClass(); }catch(Exception){c.getClassErrors++;continue;}
            if(t==null){c.nullClasses++;continue;}
            if(t.FullName!=full||t.Assembly.GetName().Name!=asm)continue;c.exactTypes++;
            if(!typeof(ScriptableObject).IsAssignableFrom(t)||t.IsAbstract||t.ContainsGenericParameters)continue;c.scriptableTypes++;
            if(!Bytes(t.Assembly,sha))continue;c.exactBytes++;
            if(AssetDatabase.GetAssetPath(s)==path)c.pathMatches++;
            TupleKey k;if(!Key(s,path,out k))continue;c.validTuples++;exact=k;
        }
        return c;
    }
    static int Index(string method,string path,string sha,out Counts c) {
        c=new Counts();var m=typeof(MonoImporter).GetMethod(method,BindingFlags.Public|BindingFlags.Static,null,Type.EmptyTypes,null);
        if(m==null||m.ReturnType!=typeof(MonoScript[]))return 0;
        try { TupleKey ignored;c=Count((MonoScript[])m.Invoke(null,null),CanaryType,CanaryAssembly,path,sha,out ignored);return 1; }
        catch(Exception){return 2;}
    }
    static bool Exact(Counts c){return c.exactTypes==1&&c.scriptableTypes==1&&c.exactBytes==1&&c.pathMatches==1&&c.validTuples==1;}

    [Serializable] public class FactorialRow {
        public int index;
        public Counts all,second;
        public bool tupleReplay;
        public string fingerprint;
        public GTRegistrationMetadata.Result metadata;
    }
    [Serializable] public class FactorialResult { public string run,phase; public FactorialRow[] rows; }
    static void Factorial(string dir,string run,string phase,string sha) {
        string[] names={"GTRegistrationCanary","GTRegistrationOpen","GTRegistrationSealedAttribute","GTRegistrationOpenAttribute","GTRegistrationPopulation004","GTRegistrationPopulation005","GTRegistrationPopulation006","GTRegistrationPopulation007","GTRegistrationPopulation008","GTRegistrationPopulation009","GTRegistrationPopulation010","GTRegistrationPopulation011","GTRegistrationPopulation012","GTRegistrationPopulation013","GTRegistrationPopulation014","GTRegistrationPopulation015","GTRegistrationPopulation016","GTRegistrationPopulation017","GTRegistrationPopulation018","GTRegistrationPopulation019","GTRegistrationPopulation020","GTRegistrationPopulation021","GTRegistrationPopulation022","GTRegistrationPopulation023","GTRegistrationPopulation024","GTRegistrationPopulation025","GTRegistrationPopulation026","GTRegistrationPopulation027","GTRegistrationPopulation028","GTRegistrationPopulation029","GTRegistrationPopulation030","GTRegistrationPopulation031","GTRegistrationPopulation032","GTRegistrationPopulation033","GTRegistrationPopulation034","GTRegistrationPopulation035","GTRegistrationPopulation036","GTRegistrationPopulation037","GTRegistrationPopulation038","GTRegistrationPopulation039","GTRegistrationPopulation040","GTRegistrationPopulation041","GTRegistrationPopulation042","GTRegistrationPopulation043","GTRegistrationPopulation044","GTRegistrationPopulation045","GTRegistrationPopulation046","GTRegistrationPopulation047","GTRegistrationPopulation048","GTRegistrationPopulation049","GTRegistrationPopulation050","GTRegistrationPopulation051","GTRegistrationPopulation052","GTRegistrationPopulation053","GTRegistrationPopulation054","GTRegistrationPopulation055","GTRegistrationPopulation056","GTRegistrationPopulation057","GTRegistrationPopulation058","GTRegistrationPopulation059","GTRegistrationPopulation060","GTRegistrationPopulation061","GTRegistrationPopulation062","GTRegistrationPopulation063","GTRegistrationPopulation064","GTRegistrationPopulation065","GTRegistrationPopulation066","GTRegistrationPopulation067","GTRegistrationPopulation068","GTRegistrationPopulation069","GTRegistrationPopulation070","GTRegistrationPopulation071","GTRegistrationPopulation072","GTRegistrationPopulation073","GTRegistrationPopulation074","GTRegistrationPopulation075","GTRegistrationPopulation076","GTRegistrationPopulation077","GTRegistrationPopulation078","GTRegistrationPopulation079","GTRegistrationPopulation080","GTRegistrationPopulation081","GTRegistrationPopulation082","GTRegistrationPopulation083","GTRegistrationPopulation084"};
        var result=new FactorialResult{run=run,phase=phase,rows=new FactorialRow[names.Length]};
        bool source=phase=="source";
        for(int i=0;i<names.Length;i++) {
            string full="GTRegistrationFixtures."+names[i];
            string path=source?"Assets/Canary/"+names[i]+".cs":Plugin;
            TupleKey first,second;
            var row=new FactorialRow{index=i};
            row.all=Count(AssetDatabase.LoadAllAssetsAtPath(path),full,CanaryAssembly,path,sha,out first);
            UnityEngine.Object[] other=source
                ?new UnityEngine.Object[]{AssetDatabase.LoadAssetAtPath<MonoScript>(path)}
                :AssetDatabase.LoadAllAssetRepresentationsAtPath(path);
            row.second=Count(other,full,CanaryAssembly,path,sha,out second);
            row.tupleReplay=Exact(row.all)&&Exact(row.second)&&Same(first,second);
            row.fingerprint=row.tupleReplay?Fingerprint(first):"";
            row.metadata=GTRegistrationMetadata.Capture(CanaryAssembly,full,sha);
            result.rows[i]=row;
        }
        string file=Path.Combine(dir,"registration-population85.json");
        Need(!File.Exists(file));
        File.WriteAllText(file,JsonUtility.ToJson(result));
    }
    public static void Run() {
        var r=new Result{version=Application.unityVersion,failureStage=1};string dir=null;int exit=1;
        try {
            dir=Arg("-gtMipPrivate");r.run=Arg("-gtMipRunId");
            Need(File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.run&&r.version=="2021.3.45f2");
            var q=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(dir,"query.json")));
            Need(q!=null&&q.run==r.run&&(q.phase=="source"||q.phase=="explicit"||q.phase=="automatic"));
            r.phase=q.phase;bool source=q.phase=="source";string path=source?CanarySource:Plugin;
            r.failureStage=2;
            string sha=source?Sha("Library/ScriptAssemblies/"+CanaryAssembly+".dll"):q.sha;
            Need(sha!=null&&sha.Length==64);
            r.compiledCanarySha=sha;
            if(!source) {
                r.pluginBytesExact=Sha(Plugin)==sha;Need(r.pluginBytesExact);
                var importer=AssetImporter.GetAtPath(Plugin) as PluginImporter;
                r.pluginImporterPresent=importer!=null;
                if(importer!=null) {
                    r.pluginEditorCompatible=importer.GetCompatibleWithEditor();
                    r.pluginAnyPlatform=importer.GetCompatibleWithAnyPlatform();
                    r.pluginAndroidCompatible=importer.GetCompatibleWithPlatform(BuildTarget.Android);
                    r.pluginNative=importer.isNativePlugin;
                }
            }
            r.failureStage=3;
            foreach(var a in AppDomain.CurrentDomain.GetAssemblies().Where(a=>a.GetName().Name==CanaryAssembly)) {
                r.loadedCanaryAssemblies++;
                if(Bytes(a,sha))r.loadedCanaryExactBytes++;
                var t=a.GetType(CanaryType,false,false);
                if(t==null)continue;r.reflectionCanaryTypes++;
                if(typeof(ScriptableObject).IsAssignableFrom(t)&&!t.IsAbstract&&!t.ContainsGenericParameters)r.reflectionScriptableTypes++;
            }
            r.failureStage=4;
            TupleKey all=new TupleKey(),rep=new TupleKey(),sourceKey=new TupleKey(),sourceAgain=new TupleKey();
            try { r.canaryAll=Count(AssetDatabase.LoadAllAssetsAtPath(path),CanaryType,CanaryAssembly,path,sha,out all);r.canaryAllState=1; }catch(Exception){r.canaryAllState=2;}
            try { r.canaryRepresentations=Count(AssetDatabase.LoadAllAssetRepresentationsAtPath(path),CanaryType,CanaryAssembly,path,sha,out rep);r.canaryRepresentationsState=1; }catch(Exception){r.canaryRepresentationsState=2;}
            if(source) {
                TupleKey main;var c=Count(new UnityEngine.Object[]{AssetDatabase.LoadAssetAtPath<MonoScript>(path)},CanaryType,CanaryAssembly,path,sha,out main);
                r.canaryTupleReplay=Exact(r.canaryAll)&&Exact(c)&&Same(all,main);
            }else r.canaryTupleReplay=Exact(r.canaryAll)&&Exact(r.canaryRepresentations)&&Same(all,rep);
            if(r.canaryTupleReplay)r.canaryTupleFingerprint=Fingerprint(all);
            r.runtimeIndexState=Index("GetAllRuntimeMonoScripts",path,sha,out r.runtimeIndex);
            r.editorIndexState=Index("GetAllEditorMonoScripts",path,sha,out r.editorIndex);
            try {
                string controlSha=Sha("Library/ScriptAssemblies/"+ControlAssembly+".dll");
                r.sourceControl=Count(AssetDatabase.LoadAllAssetsAtPath(ControlSource),ControlType,ControlAssembly,ControlSource,controlSha,out sourceKey);
                var again=Count(new UnityEngine.Object[]{AssetDatabase.LoadAssetAtPath<MonoScript>(ControlSource)},ControlType,ControlAssembly,ControlSource,controlSha,out sourceAgain);
                r.sourceTupleReplay=Exact(r.sourceControl)&&Exact(again)&&Same(sourceKey,sourceAgain);r.sourceControlState=1;
            }catch(Exception){r.sourceControlState=2;}
            GTRegistrationMetadata.Write(dir,CanaryAssembly,CanaryType,sha);
            Factorial(dir,r.run,r.phase,sha);
            r.completed=true;r.failureStage=0;exit=0;
        }catch(Exception){ /* Count-only diagnostic; don't log paths or exception contents. */ }
        finally {
            if(dir!=null&&Directory.Exists(dir))File.WriteAllText(Path.Combine(dir,"registration-result.json"),JsonUtility.ToJson(r));
            EditorApplication.Exit(exit);
        }
    }
}
