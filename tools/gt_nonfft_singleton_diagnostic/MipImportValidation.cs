// Import-only isolated Vulkan witness; no original GUID replacement or dispatch.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    [Serializable] sealed class Row { public string file,name,sha; public uint x,y,z; }
    [Serializable] sealed class Query { public Row[] rows; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,vulkan,controlPass,targetsRemoved,dispatchExecuted,gamePlayerBuilt,deviceTested;
        public int admitted,imported,importerMatches,hasKernel,findIndexZero,workgroupReturned,workgroupExact,sourceUnchanged;
    }
    [Serializable] sealed class Diagnostic {
        public int apiState, errors, warnings, other, errorMask;
        public bool workgroupReturned, workgroupExact;
    }
    [Serializable] sealed class Detail {
        public string runId;
        public Diagnostic negative;
        public Diagnostic[] rows;
    }
    // Fixed categories only: syntax, type/conversion, symbol, resource,
    // unsupported, compiler/internal, other. Never return a message string.
    static int Kind(string msg) {
        string s=(msg??"").ToLowerInvariant();
        if(Regex.IsMatch(s,@"\b(syntax error|parse error|unexpected token|expected (identifier|expression|token|';'))\b"))return 1;
        if(Regex.IsMatch(s,@"\b(cannot convert|type mismatch|invalid type|no matching overload|ambiguous overload|cannot implicitly convert)\b"))return 2;
        if(Regex.IsMatch(s,@"\b(undeclared identifier|unrecognized identifier|unknown identifier|undefined identifier|redefinition)\b"))return 4;
        if(Regex.IsMatch(s,@"\b(binding|descriptor|sampler|resource|buffer|texture|register)\b"))return 8;
        if(Regex.IsMatch(s,@"\b(unsupported|not supported|not implemented|unimplemented)\b"))return 16;
        if(Regex.IsMatch(s,@"\b(internal (compiler )?error|compiler crash|compilation failed)\b"))return 32;
        return 64;
    }
    static object ReadMember(object o,string n) {
        var t=o.GetType();var b=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
        var p=t.GetProperty(n,b);if(p!=null)return p.GetValue(o,null);
        var f=t.GetField(n,b);return f==null?null:f.GetValue(o);
    }
    static Diagnostic Inspect(ComputeShader shader,bool returned,bool exact) {
        var d=new Diagnostic{workgroupReturned=returned,workgroupExact=exact};
        if(shader==null)return d;
        try {
            var m=typeof(ShaderUtil).GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static)
                .Where(x=>x.Name=="GetComputeShaderMessages" && x.GetParameters().Length==1 &&
                    x.GetParameters()[0].ParameterType==typeof(ComputeShader)).ToArray();
            if(m.Length!=1){d.apiState=1;return d;}
            var rows=m[0].Invoke(null,new object[]{shader}) as Array;
            if(rows==null || rows.Length>1024){d.apiState=2;return d;}
            foreach(var row in rows) {
                if(row==null){d.apiState=2;return d;}
                var sev=ReadMember(row,"severity");
                var msg=ReadMember(row,"message") as string;
                if(sev==null || msg==null || msg.Length>65536){d.apiState=2;return d;}
                string kind=sev.ToString();
                if(kind=="Error"){d.errors++;d.errorMask|=Kind(msg);}
                else if(kind=="Warning")d.warnings++;
                else d.other++;
            }
            d.apiState=3;return d;
        }catch(Exception){d.apiState=2;return d;}
    }
    static void Need(bool b) { if(!b)throw new InvalidOperationException("GT_singleton_gate"); }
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
        var detail=new Detail{rows=new Diagnostic[4]};
        var root=Path.Combine(Application.dataPath,"Probe");bool created=false,complete=false;
        try {
            r.runId=Arg("-gtMipRunId");detail.runId=r.runId;
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$") && Arg("-gtMipPrivate")==Priv &&
                r.unityVersion=="2021.3.45f2" && File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan && SystemInfo.supportsComputeShaders;
            Need(r.vulkan && Empty(root));r.phase="admit";
            var rows=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).rows;
            Need(rows!=null && rows.Length==4);
            for(int i=0;i<rows.Length;i++) {
                var a=rows[i];Need(a.file==i+".compute" && Regex.IsMatch(a.name,@"^[A-Za-z_][A-Za-z0-9_]{0,127}$") &&
                    a.x>0 && a.y>0 && a.z>0 && (ulong)a.x*a.y*a.z<=1024 && Hash(Path.Combine(Priv,a.file))==a.sha);
                r.admitted++;
            }
            r.phase="import";
            AssetDatabase.DisallowAutoRefresh();
            try {
                Directory.CreateDirectory(root);created=true;
                File.WriteAllText(Path.Combine(root,"control.compute"),"#pragma kernel GTControl\n#pragma only_renderers vulkan\n#pragma target 5.0\nRWStructuredBuffer<uint> gtData;\n[numthreads(2,1,1)] void GTControl(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n");
                File.WriteAllText(Path.Combine(root,"negative.compute"),"#pragma kernel GTNegative\n#pragma only_renderers vulkan\n[numthreads(1,1,1)] void GTNegative(uint3 id:SV_DispatchThreadID){ invalid_unknown_symbol = 1; }\n");
                foreach(var a in rows)File.Copy(Path.Combine(Priv,a.file),Path.Combine(root,a.file),false);
            }finally{AssetDatabase.AllowAutoRefresh();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var control=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/control.compute");
            Need(control!=null && control.HasKernel("GTControl") && control.FindKernel("GTControl")==0);
            control.GetKernelThreadGroupSizes(0,out uint cx,out uint cy,out uint cz);
            r.controlPass=cx==2 && cy==1 && cz==1;Need(r.controlPass);
            r.phase="query";
            var neg=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/negative.compute");
            detail.negative=Inspect(neg,false,false);
            int slot=0;
            foreach(var a in rows) {
                bool got=false,exact=false;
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
                                r.workgroupReturned++;got=true;
                                if(x==a.x && y==a.y && z==a.z){r.workgroupExact++;exact=true;}
                            }
                        }catch(Exception){}
                    }
                }
                detail.rows[slot++]=Inspect(shader,got,exact);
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
            try{File.WriteAllText(Path.Combine(Priv,"diagnostic.json"),JsonUtility.ToJson(detail,true));File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"?0:1);}
        }
    }
}
