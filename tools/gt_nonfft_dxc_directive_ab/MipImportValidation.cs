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
    [Serializable] sealed class Row { public string file,name,sha; public uint x,y,z;  }
    [Serializable] sealed class Query { public Row[] rows; }
    [Serializable] sealed class Result {
        public string runId,unityVersion,phase;
        public bool guardVerified,vulkan,controlPass,targetsRemoved,dispatchExecuted,gamePlayerBuilt,deviceTested;
        public int admitted,imported,sourceUnchanged,pairs,bothExact,onlyA,onlyB,neitherExact;
    }
    [Serializable] sealed class Diagnostic {
        public int apiState,errors,warnings,other,errorMask,fineMask;
        public bool workgroupExact;
    }
    [Serializable] sealed class Detail {
        public string runId;
        public Diagnostic positive,negative,registerGlobal,registerLocal;
        public Diagnostic[] rows;
    }
    // Closed public vocabulary; never return original strings or identifiers.
    static int Kind(string msg) {
        string s=(msg??"").ToLowerInvariant();
        if(Regex.IsMatch(s,@"\b(unrecognized sampler|unrecognised sampler|unknown sampler|invalid sampler name|sampler name)\b") ||
           Regex.IsMatch(s,@"\bsampler\b.{0,160}\b(not found|not recognized|not recognised|no matching texture|does not match|not associated|unrecognized|unrecognised)\b"))return 1;
        if(Regex.IsMatch(s,@"\b(binding|descriptor|register|resource|buffer|texture|sampler)\b"))return 2;
        if(Regex.IsMatch(s,@"\b(syntax error|parse error|unexpected token)\b"))return 4;
        if(Regex.IsMatch(s,@"\b(cannot convert|type mismatch|invalid type|no matching overload|ambiguous overload)\b"))return 8;
        if(Regex.IsMatch(s,@"\b(undeclared identifier|unknown identifier|undefined identifier|redefinition)\b"))return 16;
        if(Regex.IsMatch(s,@"\b(unsupported|not supported|not implemented|unimplemented)\b"))return 32;
        if(Regex.IsMatch(s,@"\b(internal (compiler )?error|compiler crash)\b"))return 64;
        return 128;
    }
    static int Fine(string msg) {
        string s=(msg??"").ToLowerInvariant();int m=0;
        if(Regex.IsMatch(s,@"\b(typed buffer|rwbuffer|texel buffer|buffer format)\b"))m|=1;
        if(Regex.IsMatch(s,@"\b(structured buffer|structuredbuffer|byteaddressbuffer|byte address buffer)\b"))m|=2;
        if(Regex.IsMatch(s,@"\b(image format|storage image|formatless|without format|unsupported format)\b"))m|=4;
        if(Regex.IsMatch(s,@"\b(binding|descriptor|register|slot)\b"))m|=8;
        if(Regex.IsMatch(s,@"\b(unrecognized|unrecognised|unknown|missing|not found|cannot find|failed to find)\b.{0,100}\b(resource|buffer|texture|sampler)\b") ||
           Regex.IsMatch(s,@"\b(resource|buffer|texture|sampler)\b.{0,100}\b(unrecognized|unrecognised|unknown|missing|not found|cannot find|failed to find)\b"))m|=16;
        if(Regex.IsMatch(s,@"\b(failed to compile|compilation failed|compiler error|internal error|not implemented|unsupported)\b"))m|=32;
        if(Regex.IsMatch(s,@"\b(dxc|dxcompiler|dxil)\b"))m|=64;
        if(Regex.IsMatch(s,@"\b(hlslcc|fxc|dxbc)\b"))m|=128;
        return m;
    }
    static object ReadMember(object o,string n) {
        var t=o.GetType();var b=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
        var p=t.GetProperty(n,b);if(p!=null)return p.GetValue(o,null);
        var f=t.GetField(n,b);return f==null?null:f.GetValue(o);
    }
    static Diagnostic Inspect(ComputeShader shader,bool exact) {
        var d=new Diagnostic{workgroupExact=exact};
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
                var sev=ReadMember(row,"severity");var msg=ReadMember(row,"message") as string;
                if(sev==null || msg==null || msg.Length>65536){d.apiState=2;return d;}
                string kind=sev.ToString();
                if(kind=="Error"){d.errors++;d.errorMask|=Kind(msg);d.fineMask|=Fine(msg);}
                else if(kind=="Warning")d.warnings++;
                else d.other++;
            }
            d.apiState=3;return d;
        }catch(Exception){d.apiState=2;return d;}
    }
    static bool QueryExact(ComputeShader shader,string name,uint x,uint y,uint z) {
        try {
            if(shader==null || !shader.HasKernel(name) || shader.FindKernel(name)!=0)return false;
            shader.GetKernelThreadGroupSizes(0,out uint a,out uint b,out uint c);
            return a==x && b==y && c==z;
        }catch(Exception){return false;}
    }
    static void Need(bool b) { if(!b)throw new InvalidOperationException("GT_sampler_diag_gate"); }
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
        var detail=new Detail();
        var root=Path.Combine(Application.dataPath,"Probe");bool created=false,complete=false;
        try {
            r.runId=Arg("-gtMipRunId");detail.runId=r.runId;
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$") && Arg("-gtMipPrivate")==Priv &&
                r.unityVersion=="2021.3.45f2" && File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;
            r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan && SystemInfo.supportsComputeShaders;
            Need(r.vulkan && Empty(root));r.phase="admit";
            var rows=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(Priv,"query.json"))).rows;
            Need(rows!=null && rows.Length>=2 && rows.Length<=14 && rows.Length%2==0);
            for(int i=0;i<rows.Length;i++) {
                var a=rows[i];Need(a.file==i+".compute" && Regex.IsMatch(a.name,@"^[A-Za-z_][A-Za-z0-9_]{0,127}$") &&
                    a.x>0 && a.y>0 && a.z>0 && (ulong)a.x*a.y*a.z<=1024 && Hash(Path.Combine(Priv,a.file))==a.sha);
                r.admitted++;
                if(i%2==1){var p=rows[i-1];Need(a.name==p.name && a.x==p.x && a.y==p.y && a.z==p.z && a.sha!=p.sha);}
            }
            r.pairs=rows.Length/2;Need(r.pairs>=2 && r.pairs<=6);detail.rows=new Diagnostic[rows.Length];
            r.phase="import";
            AssetDatabase.DisallowAutoRefresh();
            try {
                Directory.CreateDirectory(root);created=true;
                File.WriteAllText(Path.Combine(root,"control.compute"),"#pragma kernel GTControl\n#pragma only_renderers vulkan\n#pragma target 5.0\nRWStructuredBuffer<uint> gtData;\n[numthreads(2,1,1)] void GTControl(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n");
                string sample="#pragma kernel GTSample\n#pragma only_renderers vulkan\n#pragma target 5.0\nTexture2D<float4> gtTex;\nSamplerState samplergtTex;\nRWStructuredBuffer<float4> gtOut;\n[numthreads(1,1,1)] void GTSample(uint3 id:SV_DispatchThreadID){gtOut[id.x]=gtTex.SampleLevel(samplergtTex,float2(0.5,0.5),0);}\n";
                File.WriteAllText(Path.Combine(root,"sampler_positive.compute"),sample);
                File.WriteAllText(Path.Combine(root,"sampler_negative.compute"),sample.Replace("samplergtTex","gtUnpaired"));
                string reg="#pragma kernel GTRegister\n#pragma only_renderers vulkan\n#pragma target 5.0\ncbuffer GTParams : register(b0) {float4 gtUv;};\nTexture2D<float4> gtTex : register(t1);\nRWTexture2D<float4> gtOut : register(u2);\nSamplerState samplergtTex : register(s3);\n[numthreads(1,1,1)] void GTRegister(uint3 id:SV_DispatchThreadID){gtOut[id.xy]=gtTex.SampleLevel(samplergtTex,gtUv.xy,0);}\n";
                File.WriteAllText(Path.Combine(root,"register_global.compute"),reg);
                File.WriteAllText(Path.Combine(root,"register_local.compute"),reg.Replace("#pragma target 5.0\n","#pragma target 5.0\n#pragma use_dxc\n"));
                foreach(var a in rows)File.Copy(Path.Combine(Priv,a.file),Path.Combine(root,a.file),false);
            }finally{AssetDatabase.AllowAutoRefresh();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var control=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/control.compute");
            Need(control!=null && control.HasKernel("GTControl") && control.FindKernel("GTControl")==0);
            control.GetKernelThreadGroupSizes(0,out uint cx,out uint cy,out uint cz);
            r.controlPass=cx==2 && cy==1 && cz==1;Need(r.controlPass);
            r.phase="query";
            var pos=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/sampler_positive.compute");
            var neg=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/sampler_negative.compute");
            bool pExact=QueryExact(pos,"GTSample",1,1,1);
            bool nExact=QueryExact(neg,"GTSample",1,1,1);
            detail.positive=Inspect(pos,pExact);detail.negative=Inspect(neg,nExact);
            var global=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/register_global.compute");
            var local=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Probe/register_local.compute");
            detail.registerGlobal=Inspect(global,QueryExact(global,"GTRegister",1,1,1));
            detail.registerLocal=Inspect(local,QueryExact(local,"GTRegister",1,1,1));
            bool priorExact=false;
            for(int slot=0;slot<rows.Length;slot++) {
                var a=rows[slot];
                var path="Assets/Probe/"+a.file;
                var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
                bool exact=false;
                if(shader!=null) {
                    r.imported++;
                    try {
                        if(shader.HasKernel(a.name) && shader.FindKernel(a.name)==0) {
                            shader.GetKernelThreadGroupSizes(0,out uint x,out uint y,out uint z);
                            exact=x==a.x && y==a.y && z==a.z;
                        }
                    }catch(Exception){}
                }
                detail.rows[slot]=Inspect(shader,exact);
                if(slot%2==0)priorExact=exact;
                else {
                    if(priorExact && exact)r.bothExact++;
                    else if(priorExact)r.onlyA++;
                    else if(exact)r.onlyB++;
                    else r.neitherExact++;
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
            try{File.WriteAllText(Path.Combine(Priv,"diagnostic.json"),JsonUtility.ToJson(detail,true));File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"?0:1);}
        }
    }
}
