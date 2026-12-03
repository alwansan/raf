// Import-only isolated Vulkan witness; no original GUID replacement or dispatch.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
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
        public int apiState,errors,warnings,other,errorMask;
        public bool workgroupExact;
    }
    [Serializable] sealed class Detail {
        public string runId;
        public Diagnostic positive,negative;
        public Diagnostic[] rows;
    }
    [Serializable] sealed class ResourceDiagnostic {
        public int[] declared=new int[8], linkedByClass=new int[8];
        public int ambiguousNames,registerLines,unclassifiedRegisterLines,linkedErrors,unlinkedErrors,multiClassErrors;
    }
    [Serializable] sealed class ResourceDetail {
        public string runId;
        public bool lexicalSelfTest;
        public ResourceDiagnostic positive,negative;
        public ResourceDiagnostic[] rows;
    }
    static int ResourceClass(string t) {
        if(t=="cbuffer" || t=="ConstantBuffer")return 0;
        if(Regex.IsMatch(t,@"^Texture(1D|1DArray|2D|2DArray|2DMS|2DMSArray|3D|Cube|CubeArray)$"))return 1;
        if(Regex.IsMatch(t,@"^(RW|RasterizerOrdered)Texture(1D|1DArray|2D|2DArray|3D)$"))return 2;
        if(t=="SamplerState" || t=="SamplerComparisonState")return 3;
        if(Regex.IsMatch(t,@"^(StructuredBuffer|RWStructuredBuffer|AppendStructuredBuffer|ConsumeStructuredBuffer|RasterizerOrderedStructuredBuffer)$"))return 4;
        if(Regex.IsMatch(t,@"^(ByteAddressBuffer|RWByteAddressBuffer|RasterizerOrderedByteAddressBuffer)$"))return 5;
        if(Regex.IsMatch(t,@"^(Buffer|RWBuffer|RasterizerOrderedBuffer)$"))return 6;
        if(t=="tbuffer" || t=="RaytracingAccelerationStructure")return 7;
        return -1;
    }
    static int Bits(int m) {int n=0;while(m!=0){n+=m&1;m>>=1;}return n;}
    static Dictionary<string,int> ResourceNames(string src,ResourceDiagnostic d) {
        Need(src.Length<=2*1024*1024);
        var names=new Dictionary<string,int>(StringComparer.Ordinal);
        foreach(string line in src.Split('\n')) {
            bool reg=Regex.IsMatch(line,@"\bregister[ \t]*\(");if(reg)d.registerLines++;
            var m=Regex.Match(line,@"^[ \t]*(?<type>[A-Za-z_][A-Za-z0-9_]*)(?:[ \t]*<[^<>\r\n;]+>)?[ \t]+(?<name>[A-Za-z_][A-Za-z0-9_]*)(?:[ \t]*\[[^\]\r\n]*\])*[ \t]*(?=[:;{]|$)");
            int k=m.Success?ResourceClass(m.Groups["type"].Value):-1;
            if(k<0){if(reg)d.unclassifiedRegisterLines++;continue;}
            string name=m.Groups["name"].Value;Need(name.Length<=256);
            names.TryGetValue(name,out int mask);
            if((mask&(1<<k))==0)d.declared[k]++;
            names[name]=mask|(1<<k);
            Need(names.Count<=256);
        }
        d.ambiguousNames=names.Values.Count(m=>Bits(m)>1);
        return names;
    }
    static void LinkError(string msg,Dictionary<string,int> names,ResourceDiagnostic d) {
        int mask=0;
        // Exact case-sensitive identifier tokens only, never substrings or raw messages.
        foreach(Match token in Regex.Matches(msg,@"[A-Za-z_][A-Za-z0-9_]*"))
            if(names.TryGetValue(token.Value,out int m))mask|=m;
        if(mask==0){d.unlinkedErrors++;return;}
        d.linkedErrors++;if(Bits(mask)>1)d.multiClassErrors++;
        for(int i=0;i<8;i++)if((mask&(1<<i))!=0)d.linkedByClass[i]++;
    }
    static bool LexicalSelfTest() {
        var d=new ResourceDiagnostic();
        var names=ResourceNames("Texture2D<float4> gtTex : register(t0);\nSamplerState gtUnpaired;\nRWStructuredBuffer<float4> gtOut;\ncbuffer gtCB : register(b0)\n{\n};\nUnknownType gtUnknown : register(t1);\n",d);
        LinkError("unrecognized sampler 'gtUnpaired'",names,d);
        LinkError("gtUnpaired2 GtTex",names,d);
        LinkError("gtTex gtOut gtTex",names,d);
        return d.declared.SequenceEqual(new[]{1,1,0,1,1,0,0,0}) &&
            d.linkedByClass.SequenceEqual(new[]{0,1,0,1,1,0,0,0}) &&
            d.linkedErrors==2 && d.unlinkedErrors==1 && d.multiClassErrors==1 &&
            d.registerLines==3 && d.unclassifiedRegisterLines==1 && d.ambiguousNames==0;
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
    static object ReadMember(object o,string n) {
        var t=o.GetType();var b=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
        var p=t.GetProperty(n,b);if(p!=null)return p.GetValue(o,null);
        var f=t.GetField(n,b);return f==null?null:f.GetValue(o);
    }
    static Diagnostic Inspect(ComputeShader shader,bool exact,string src,ResourceDiagnostic rd) {
        var names=ResourceNames(src,rd);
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
                if(kind=="Error"){d.errors++;d.errorMask|=Kind(msg);LinkError(msg,names,rd); }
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
        var detail=new Detail();var resource=new ResourceDetail();
        var root=Path.Combine(Application.dataPath,"Probe");bool created=false,complete=false;
        try {
            r.runId=Arg("-gtMipRunId");detail.runId=r.runId;resource.runId=r.runId;
            resource.lexicalSelfTest=LexicalSelfTest();Need(resource.lexicalSelfTest);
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
            r.pairs=rows.Length/2;Need(r.pairs==3);detail.rows=new Diagnostic[rows.Length];resource.rows=new ResourceDiagnostic[rows.Length];
            r.phase="import";
            AssetDatabase.DisallowAutoRefresh();
            try {
                Directory.CreateDirectory(root);created=true;
                File.WriteAllText(Path.Combine(root,"control.compute"),"#pragma kernel GTControl\n#pragma only_renderers vulkan\n#pragma target 5.0\nRWStructuredBuffer<uint> gtData;\n[numthreads(2,1,1)] void GTControl(uint3 id:SV_DispatchThreadID){gtData[id.x]=id.x;}\n");
                string sample="#pragma kernel GTSample\n#pragma only_renderers vulkan\n#pragma target 5.0\nTexture2D<float4> gtTex;\nSamplerState samplergtTex;\nRWStructuredBuffer<float4> gtOut;\n[numthreads(1,1,1)] void GTSample(uint3 id:SV_DispatchThreadID){gtOut[id.x]=gtTex.SampleLevel(samplergtTex,float2(0.5,0.5),0);}\n";
                File.WriteAllText(Path.Combine(root,"sampler_positive.compute"),sample);
                File.WriteAllText(Path.Combine(root,"sampler_negative.compute"),sample.Replace("samplergtTex","gtUnpaired"));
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
            resource.positive=new ResourceDiagnostic();resource.negative=new ResourceDiagnostic();
            detail.positive=Inspect(pos,pExact,File.ReadAllText(Path.Combine(root,"sampler_positive.compute")),resource.positive);
            detail.negative=Inspect(neg,nExact,File.ReadAllText(Path.Combine(root,"sampler_negative.compute")),resource.negative);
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
                resource.rows[slot]=new ResourceDiagnostic();
                detail.rows[slot]=Inspect(shader,exact,File.ReadAllText(Path.Combine(Priv,a.file)),resource.rows[slot]);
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
            try{File.WriteAllText(Path.Combine(Priv,"resource-detail.json"),JsonUtility.ToJson(resource,true));File.WriteAllText(Path.Combine(Priv,"diagnostic.json"),JsonUtility.ToJson(detail,true));File.WriteAllText(Path.Combine(Priv,"result.json"),JsonUtility.ToJson(r,true));}
            finally{EditorApplication.Exit(r.phase=="complete"?0:1);}
        }
    }
}
