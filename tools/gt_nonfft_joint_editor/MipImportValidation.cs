// Import-only isolated Vulkan witness; no original GUID replacement or dispatch.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row { public string file,name,sha; public uint x,y,z; public bool repeated,formatFlag; public int route; }
    [Serializable] sealed class Query { public Row[] rows; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,vulkan,controlPass,targetsRemoved,dispatchExecuted,gamePlayerBuilt,deviceTested;
        public int admitted,imported,importerMatches,hasKernel,findIndexZero,workgroupReturned,workgroupExact,sourceUnchanged,uniqueAdmitted,repeatedAdmitted,uniqueExact,repeatedExact,flagAdmitted,flagExact,route0Admitted,route1Admitted,route2Admitted,route0Exact,route1Exact,route2Exact;
    }
    static void Need(bool b) { if(!b)throw new InvalidOperationException("GT_multi_gate"); }
    static string Arg(string key) {
        var a=Environment.GetCommandLineArgs();var i=Enumerable.Range(0,a.Length).Where(n=>a[n]==key).ToArray();
        Need(i.Length==1 && i[0]+1<a.Length);return a[i[0]+1];
    }
    static string Hash(string p) {
        var f=new FileInfo(p);Need(f.Exists && f.Length>0 && f.Length<=2*1024*1024);
        using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(p))).Replace("-","").ToLowerInvariant();
    }
    static bool Empty(string root) => !Directory.Exists(root) && !File.Exists(root+".meta") &&
        !Directory.GetFiles(Application.dataPath,"*.compute",SearchOption.AllDirectories).Any();
    public static void Run() {
        var r=new Result{unityVersion=Application.unityVersion,phase="guard"};
        var root=Path.Combine(Application.dataPath,"Probe");bool created=false,complete=false;
        try {
            r.runId=Arg("-gtMipRunId");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$") && Arg("-gtMipPrivate")==Priv &&
                r.unityVersion=="2021.3.45f2" && File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan && SystemInfo.supportsComputeShaders;
            Need(r.vulkan && Empty(root));r.phase="admit";
            var rows=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).rows;
            Need(rows!=null && rows.Length==22);
            for(int i=0;i<rows.Length;i++) {
                var a=rows[i];Need(a.file==i+".compute" && Regex.IsMatch(a.name,@"^[A-Za-z_][A-Za-z0-9_]{0,127}$") &&
                    a.x>0 && a.y>0 && a.z>0 && (ulong)a.x*a.y*a.z<=1024 && Hash(Path.Combine(Priv,a.file))==a.sha);
                Need(a.route>=0 && a.route<=2 && (!a.formatFlag || a.route==0));
                r.admitted++;
                if(a.formatFlag)r.flagAdmitted++;
                if(a.route==0)r.route0Admitted++;else if(a.route==1)r.route1Admitted++;else r.route2Admitted++;
                if(a.repeated)r.repeatedAdmitted++;else r.uniqueAdmitted++;
            }
            Need(r.uniqueAdmitted==10 && r.repeatedAdmitted==12 && r.flagAdmitted==14 && r.route0Admitted==16 && r.route1Admitted==5 && r.route2Admitted==1);
            r.phase="import";
            AssetDatabase.DisallowAutoRefresh();
            try {
                Directory.CreateDirectory(root);created=true;
                File.WriteAllText(Path.Combine(root,"control.compute"),"#pragma kernel GTControl\n#pragma only_renderers vulkan\n#pragma target 5.0\nRWStructuredBuffer<uint> gtData;\n[numthreads(2,1,1)] void GTControl(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n");
                foreach(var a in rows)File.Copy(Path.Combine(Priv,a.file),Path.Combine(root,a.file),false);
            }finally{AssetDatabase.AllowAutoRefresh();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var control=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/control.compute");
            Need(control!=null && control.HasKernel("GTControl") && control.FindKernel("GTControl")==0);
            control.GetKernelThreadGroupSizes(0,out uint cx,out uint cy,out uint cz);
            r.controlPass=cx==2 && cy==1 && cz==1;Need(r.controlPass);
            r.phase="query";
            foreach(var a in rows) {
                var path="Assets/Probe/"+a.file;
                var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
                if(shader!=null) {
                    r.imported++;
                    var imp=AssetImporter.GetAtPath(path);
                    if(imp!=null && imp.GetType().Name=="ComputeShaderImporter")r.importerMatches++;
                    try {if(shader.HasKernel(a.name))r.hasKernel++;}catch(Exception){}
                    int i=-1;try{i=shader.FindKernel(a.name);}catch(Exception){}
                    if(i==0) {
                        r.findIndexZero++;
                        try {
                            shader.GetKernelThreadGroupSizes(i,out uint x,out uint y,out uint z);
                            if(x>0 && y>0 && z>0) {
                                r.workgroupReturned++;
                                if(x==a.x && y==a.y && z==a.z){r.workgroupExact++;if(a.repeated)r.repeatedExact++;else r.uniqueExact++;if(a.formatFlag)r.flagExact++;if(a.route==0)r.route0Exact++;else if(a.route==1)r.route1Exact++;else r.route2Exact++;}
                            }
                        }catch(Exception){}
                    }
                }
                Need(Hash(Path.Combine(root,a.file))==a.sha && Hash(Path.Combine(Priv,a.file))==a.sha);
                r.sourceUnchanged++;
            }
            complete=true;
        }catch(Exception){}
        finally {
            try {
                if(created) {
                    AssetDatabase.DisallowAutoRefresh();
                    try{Directory.Delete(root,true);File.Delete(root+".meta");}finally{AssetDatabase.AllowAutoRefresh();}
                    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.targetsRemoved=Empty(root);
                if(complete && r.targetsRemoved)r.phase="complete";
            }catch(Exception){}
            try{File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"?0:1);}
        }
    }
}
