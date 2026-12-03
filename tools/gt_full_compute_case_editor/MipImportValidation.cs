// Keep original asset pairs outside Assets until private log guard is active.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class MipImportValidation
{
    const string Priv = "/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row { public string key,sourceKey,file,guid,assetSha,metaSha; }
    [Serializable] sealed class Query { public Row[] rows; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,folderMetasGenerated,targetsRemoved,gamePlayerBuilt,deviceTested,dispatchExecuted;
        public int pairsAdmitted,baselineNullLoads,importedComputeAssets,guidMatches,localFileIdMatches,
            exactPathLoads,caseVariantLoads,sameAssetLoads,pairBytesUnchanged,postRemovalNullLoads,postRemovalCaseNullLoads,postRemovalGuidMissing,postRemovalExistingGuidMissing,postRemovalAssetDatabaseNull;
    }
    static void Need(bool yes) { if(!yes) throw new InvalidOperationException("GT_Compute_gate"); }
    static string Hash(string p) {
        var f=new FileInfo(p);
        Need(f.Exists && f.Length>0 && f.Length<=32*1024*1024);
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();
    }
    static string Arg(string key) {
        var a=Environment.GetCommandLineArgs();
        var i=Enumerable.Range(0,a.Length).Where(x=>a[x]==key).ToArray();
        Need(i.Length==1 && i[0]+1<a.Length); return a[i[0]+1];
    }
    static string Relative(Row r) { return "Assets/Resources/"+r.key+".asset"; }
    static string Absolute(Row r) { return Path.Combine(Application.dataPath,"Resources",r.key+".asset"); }
    static string Flip(string key) {
        return new string(key.Select(c=>c>='a'&&c<='z'?(char)(c-32):c>='A'&&c<='Z'?(char)(c+32):c).ToArray());
    }
    [Serializable] sealed class RestartResult {
        public string runId,unityVersion,phase;
        public bool guardVerified,targetsAbsent,gamePlayerBuilt,deviceTested,dispatchExecuted;
        public int guidMissing,existingGuidMissing,assetDatabaseNull,exactNullLoads,caseNullLoads;
    }
    static bool EmptyTargets(string root) =>
        !Directory.Exists(root) && !File.Exists(root+".meta") &&
        !Directory.GetFiles(Application.dataPath,"*.asset",SearchOption.AllDirectories).Any() &&
        !Directory.GetFiles(Application.dataPath,"*.asset.meta",SearchOption.AllDirectories).Any();
    static bool Positive(Result r) =>
        r.guardVerified && r.pairsAdmitted==6 && r.baselineNullLoads==6 && r.importedComputeAssets==6 &&
        r.guidMatches==6 && r.localFileIdMatches==6 && r.exactPathLoads==6 && r.caseVariantLoads==6 &&
        r.sameAssetLoads==6 && r.pairBytesUnchanged==6 && r.folderMetasGenerated && r.targetsRemoved &&
        !r.gamePlayerBuilt && !r.deviceTested && !r.dispatchExecuted;
    static void RestartCheck() {
        var r=new RestartResult { unityVersion=Application.unityVersion,phase="guard" };
        try {
            r.runId=Arg("-gtMipRunId");
            Need(Arg("-gtCleanupCheck")=="true" && Arg("-gtMipPrivate")==Priv &&
                Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$") && r.unityVersion=="2021.3.45f2" &&
                File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            var first=JsonUtility.FromJson<Result>(File.ReadAllText(Path.Combine(Priv,"result.json")));
            Need(first.runId==r.runId && first.unityVersion==r.unityVersion &&
                first.phase=="awaiting_restart" && Positive(first) && first.postRemovalExistingGuidMissing==6);
            r.phase="restart";
            string root=Path.Combine(Application.dataPath,"Resources");
            r.targetsAbsent=EmptyTargets(root);
            Need(r.targetsAbsent);
            var rows=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).rows;
            Need(rows!=null && rows.Length==6);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            foreach(var x in rows) {
                if(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid))) r.guidMissing++;
                if(string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Relative(x),AssetPathToGUIDOptions.OnlyExistingAssets))) r.existingGuidMissing++;
                if(AssetDatabase.LoadAssetAtPath<ComputeShader>(Relative(x))==null) r.assetDatabaseNull++;
                if(Resources.Load<ComputeShader>(x.key)==null) r.exactNullLoads++;
                if(Resources.Load<ComputeShader>(x.sourceKey)==null) r.caseNullLoads++;
            }
            r.targetsAbsent=EmptyTargets(root);
            Need(r.targetsAbsent && r.guidMissing==6 && r.existingGuidMissing==6 && r.assetDatabaseNull==6 &&
                 r.exactNullLoads==6 && r.caseNullLoads==6);
            r.phase="complete";
        } catch(Exception) { /* Fixed safe counters only. */ }
        finally {
            try { File.WriteAllText(Path.Combine(Priv,"cleanup-result.json"),JsonUtility.ToJson(r,true)); }
            finally { EditorApplication.Exit(r.phase=="complete"?0:1); }
        }
    }
    public static void Run() {
        if(Environment.GetCommandLineArgs().Contains("-gtCleanupCheck")) { RestartCheck(); return; }
        var r=new Result { unityVersion=Application.unityVersion,phase="guard" };
        string root=Path.Combine(Application.dataPath,"Resources");
        Row[] rows=null;
        bool created=false,complete=false;
        try {
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$") && Arg("-gtMipPrivate")==Priv &&
                r.unityVersion=="2021.3.45f2" &&
                File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            r.phase="admission";
            Need(!Directory.Exists(root) && !File.Exists(root+".meta") &&
                !Directory.GetFiles(Application.dataPath,"*.asset",SearchOption.AllDirectories).Any());
            rows=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).rows;
            Need(rows!=null && rows.Length==6);
            Need(rows.Select(x=>x.key).Distinct(StringComparer.OrdinalIgnoreCase).Count()==6 &&
                rows.Select(x=>x.guid).Distinct(StringComparer.Ordinal).Count()==6);
            for(int i=0;i<rows.Length;i++) {
                var x=rows[i];
                Need(x.file==i+".asset" && Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$") &&
                    x.key.Length<=512 && x.key.Split('/').All(p=>p.Length>0 && p!="." && p!=".." &&
                    Regex.IsMatch(p,@"^[A-Za-z0-9_. ()+\-]+$") && p.Trim()==p && !p.EndsWith(".")) &&
                    !x.key.Split('/').Contains("Resources") && x.sourceKey!=x.key &&
                    x.sourceKey!=null && x.sourceKey.Length<=512 &&
                    x.sourceKey.All(c=>c<128) && x.key.All(c=>c<128) &&
                    StringComparer.OrdinalIgnoreCase.Equals(x.key,x.sourceKey));
                Need(Hash(Path.Combine(Priv,x.file))==x.assetSha && Hash(Path.Combine(Priv,x.file+".meta"))==x.metaSha &&
                    string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid)));
                r.pairsAdmitted++;
                Need(Resources.Load<ComputeShader>(x.key)==null && Resources.Load<ComputeShader>(x.sourceKey)==null);
                r.baselineNullLoads++;
            }
            r.phase="import";
            AssetDatabase.DisallowAutoRefresh();
            try {
                Directory.CreateDirectory(root);created=true;
                foreach(var x in rows) {
                    string target=Absolute(x);
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    File.Copy(Path.Combine(Priv,x.file),target,false);
                    File.Copy(Path.Combine(Priv,x.file+".meta"),target+".meta",false);
                }
            } finally { AssetDatabase.AllowAutoRefresh(); }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            r.phase="load";
            foreach(var x in rows) {
                string path=Relative(x);
                var imported=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
                Need(imported!=null); r.importedComputeAssets++;
                Need(AssetDatabase.AssetPathToGUID(path)==x.guid && AssetDatabase.GUIDToAssetPath(x.guid)==path);
                r.guidMatches++;
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(imported,out string g,out long id) && g==x.guid && id==7200000);
                r.localFileIdMatches++;
                var exact=Resources.Load<ComputeShader>(x.key);
                Need(exact!=null); r.exactPathLoads++;
                var folded=Resources.Load<ComputeShader>(x.sourceKey);
                Need(folded!=null); r.caseVariantLoads++;
                Need(exact==imported && folded==imported);r.sameAssetLoads++;
                Need(Hash(Absolute(x))==x.assetSha && Hash(Absolute(x)+".meta")==x.metaSha &&
                    Hash(Path.Combine(Priv,x.file))==x.assetSha && Hash(Path.Combine(Priv,x.file+".meta"))==x.metaSha);
                r.pairBytesUnchanged++;
            }
            r.folderMetasGenerated=File.Exists(root+".meta") &&
                Directory.GetDirectories(root,"*",SearchOption.AllDirectories).All(d=>File.Exists(d+".meta"));
            Need(r.folderMetasGenerated);
            complete=true;
        } catch(Exception) { /* Never print original keys or exception. */ }
        finally {
            try {
                if(created) {
                    AssetDatabase.DisallowAutoRefresh();
                    try { Directory.Delete(root,true);File.Delete(root+".meta"); }
                    finally { AssetDatabase.AllowAutoRefresh(); }
                    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.targetsRemoved=EmptyTargets(root);
                if(complete && r.targetsRemoved) {
                    foreach(var x in rows) {
                        if(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid))) r.postRemovalGuidMissing++;
                        if(string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Relative(x),AssetPathToGUIDOptions.OnlyExistingAssets))) r.postRemovalExistingGuidMissing++;
                        if(AssetDatabase.LoadAssetAtPath<ComputeShader>(Relative(x))==null) r.postRemovalAssetDatabaseNull++;
                        if(Resources.Load<ComputeShader>(x.key)==null) r.postRemovalNullLoads++;
                        if(Resources.Load<ComputeShader>(x.sourceKey)==null) r.postRemovalCaseNullLoads++;
                    }
                    r.phase="cleanup";
                    Need(r.postRemovalExistingGuidMissing==6 && Positive(r));
                    r.phase="awaiting_restart";
                } else if(complete) r.phase="cleanup";
            } catch(Exception) { r.phase="cleanup"; }
            try { File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true)); }
            finally { EditorApplication.Exit(r.phase=="awaiting_restart"?0:1); }
        }
    }
}
