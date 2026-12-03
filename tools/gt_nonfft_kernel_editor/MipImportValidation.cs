// Guarded original ComputeShader kernel API observation. No dispatch or player.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Kernel { public string name; public uint x,y,z; }
    [Serializable] sealed class Row { public string file,guid,assetSha,metaSha; public Kernel[] kernels; }
    [Serializable] sealed class Query { public Row[] rows; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,targetsRemoved,dispatchExecuted,gamePlayerBuilt,deviceTested;
        public int admitted,imported,guidMatches,localIdMatches,pairBytesUnchanged,objectsQueried,indexQueries,
            indexReturned,indexExactWorkgroup,nameQueries,hasTrue,findReturned,findInExpectedGroup,
            findGroupWorkgroupMatch,singletonFindQueries,singletonFindExact,repeatedFindQueries,repeatedFindInExpectedGroup;
    }
    static void Need(bool ok) { if(!ok) throw new InvalidOperationException("GT_kernel_gate"); }
    static string Arg(string key) {
        var a=Environment.GetCommandLineArgs();
        var i=Enumerable.Range(0,a.Length).Where(n=>a[n]==key).ToArray();
        Need(i.Length==1 && i[0]+1<a.Length);return a[i[0]+1];
    }
    static string Hash(string p) {
        var f=new FileInfo(p);Need(f.Exists && f.Length>0 && f.Length<=32*1024*1024);
        using(var h=SHA256.Create()) return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();
    }
    static bool Empty(string root) => !Directory.Exists(root) && !File.Exists(root+".meta") &&
        !Directory.GetFiles(Application.dataPath,"*.asset",SearchOption.AllDirectories).Any() &&
        !Directory.GetFiles(Application.dataPath,"*.asset.meta",SearchOption.AllDirectories).Any();
    static bool Group(ComputeShader s,int index,Kernel k,out bool returned) {
        returned=false;
        try {
            s.GetKernelThreadGroupSizes(index,out uint x,out uint y,out uint z);
            returned=x>0 && y>0 && z>0;
            return returned && x==k.x && y==k.y && z==k.z;
        } catch(Exception) { return false; }
    }
    public static void Run() {
        var r=new Result { unityVersion=Application.unityVersion,phase="guard" };
        var root=Path.Combine(Application.dataPath,"Probe");
        bool created=false,complete=false;
        try {
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$") && Arg("-gtMipPrivate")==Priv &&
                r.unityVersion=="2021.3.45f2" && File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true; r.phase="admit";
            Need(Empty(root));
            var rows=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).rows;
            Need(rows!=null && rows.Length==8 && rows.Select(x=>x.guid).Distinct().Count()==8);
            Need(rows.Sum(x=>x.kernels.Length)==22 && rows.Sum(x=>x.kernels.Select(k=>k.name).Distinct(StringComparer.Ordinal).Count())==14);
            for(int i=0;i<8;i++){
                var a=rows[i];Need(a.file==i+".asset" && Regex.IsMatch(a.guid,@"^[0-9a-f]{32}$") &&
                    a.kernels.Length>=1 && a.kernels.Length<=12 && a.kernels.All(k=>k.name!=null &&
                    k.name.Length>0 && k.name.Length<=256 && k.x>0 && k.y>0 && k.z>0 &&
                    (ulong)k.x*k.y*k.z<=1024));
                Need(Hash(Path.Combine(Priv,a.file))==a.assetSha && Hash(Path.Combine(Priv,a.file+".meta"))==a.metaSha &&
                    string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(a.guid)));r.admitted++;
            }
            r.phase="import";
            AssetDatabase.DisallowAutoRefresh();
            try {
                Directory.CreateDirectory(root);created=true;
                foreach(var a in rows) {
                    File.Copy(Path.Combine(Priv,a.file),Path.Combine(root,a.file),false);
                    File.Copy(Path.Combine(Priv,a.file+".meta"),Path.Combine(root,a.file+".meta"),false);
                }
            } finally { AssetDatabase.AllowAutoRefresh(); }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            r.phase="query";
            foreach(var a in rows) {
                var path="Assets/Probe/"+a.file;
                var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
                Need(shader!=null);r.imported++;
                Need(AssetDatabase.AssetPathToGUID(path)==a.guid && AssetDatabase.GUIDToAssetPath(a.guid)==path);r.guidMatches++;
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(shader,out string g,out long id) && g==a.guid && id==7200000);
                r.localIdMatches++;
                for(int i=0;i<a.kernels.Length;i++) {
                    r.indexQueries++;
                    if(Group(shader,i,a.kernels[i],out bool returned))r.indexExactWorkgroup++;
                    if(returned)r.indexReturned++;
                }
                foreach(var group in Enumerable.Range(0,a.kernels.Length).GroupBy(i=>a.kernels[i].name,StringComparer.Ordinal)){
                    r.nameQueries++;var expected=group.ToArray();
                    if(expected.Length==1)r.singletonFindQueries++;else r.repeatedFindQueries++;
                    try { if(shader.HasKernel(group.Key))r.hasTrue++; }catch(Exception){}
                    int index=-1;try { index=shader.FindKernel(group.Key); }catch(Exception){}
                    if(index<0)continue;
                    r.findReturned++;
                    if(!expected.Contains(index))continue;
                    r.findInExpectedGroup++;
                    if(expected.Length==1)r.singletonFindExact++;else r.repeatedFindInExpectedGroup++;
                    if(Group(shader,index,a.kernels[index],out bool returned))r.findGroupWorkgroupMatch++;
                }
                r.objectsQueried++;
                Need(Hash(Path.Combine(root,a.file))==a.assetSha && Hash(Path.Combine(root,a.file+".meta"))==a.metaSha);
                r.pairBytesUnchanged++;
            }
            complete=true;
        }catch(Exception){ /* no original identifiers or private exception */ }
        finally {
            try {
                if(created) {
                    AssetDatabase.DisallowAutoRefresh();
                    try { Directory.Delete(root,true);File.Delete(root+".meta"); }
                    finally { AssetDatabase.AllowAutoRefresh(); }
                    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.targetsRemoved=Empty(root);
                if(complete && r.targetsRemoved)r.phase="complete";
            }catch(Exception){}
            try { File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true)); }
            finally { EditorApplication.Exit(r.phase=="complete"?0:1); }
        }
    }
}
