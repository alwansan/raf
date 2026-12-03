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
    [Serializable] sealed class Row { public string key,file,guid,assetSha,metaSha; }
    [Serializable] sealed class Query { public Row[] rows; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,folderMetasGenerated,targetsRemoved,gamePlayerBuilt,deviceTested,dispatchExecuted;
        public int pairsAdmitted,baselineNullLoads,importedComputeAssets,guidMatches,localFileIdMatches,
            exactPathLoads,caseVariantLoads,sameAssetLoads,pairBytesUnchanged,postRemovalNullLoads;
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
    public static void Run() {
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
                    !x.key.Split('/').Contains("Resources") && Flip(x.key)!=x.key);
                Need(Hash(Path.Combine(Priv,x.file))==x.assetSha && Hash(Path.Combine(Priv,x.file+".meta"))==x.metaSha &&
                    string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid)));
                r.pairsAdmitted++;
                Need(Resources.Load<ComputeShader>(x.key)==null);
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
                var folded=Resources.Load<ComputeShader>(Flip(x.key));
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
                r.targetsRemoved=!Directory.Exists(root) && !File.Exists(root+".meta") &&
                    !Directory.GetFiles(Application.dataPath,"*.asset",SearchOption.AllDirectories).Any();
                if(complete && r.targetsRemoved) {
                    foreach(var x in rows) {
                        Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid)) &&
                            Resources.Load<ComputeShader>(x.key)==null);
                        r.postRemovalNullLoads++;
                    }
                    r.phase="complete";
                } else if(complete) r.phase="cleanup";
            } catch(Exception) { r.phase="cleanup"; }
            try { File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true)); }
            finally { EditorApplication.Exit(r.phase=="complete"?0:1); }
        }
    }
}
