// Static, count-only original game assembly direct-call candidate census.
// Independent diagnostic of exact-signature mismatches; no acceptance relaxation, execution or dataflow claim.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const int N=10;
    private static readonly HashSet<string> EngineAssemblies=new(StringComparer.Ordinal)
        {"UnityEngine","UnityEngine.CoreModule","UnityEngine.UnityEngineModule","UnityEngine.RenderingModule","UnityEngine.GIModule"};
    private static readonly HashSet<string> Types=new(StringComparer.Ordinal)
        {"UnityEngine.RenderSettings","UnityEngine.DynamicGI","UnityEngine.Light","UnityEngine.GameObject","UnityEngine.LightProbes",
         "UnityEngine.Rendering.SphericalHarmonicsL2","UnityEngine.Shader","UnityEngine.MaterialPropertyBlock"};
    private static void Need(bool value){if(!value)throw new InvalidOperationException("census_contract");}
    private static bool Bound(TypeReference t,Dictionary<string,HashSet<string>> owners)
    {
        return t is not TypeSpecification&&t.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name)&&
            owners.TryGetValue(t.FullName,out var identities)&&identities.Count==1&&identities.Contains(a.FullName);
    }
    private static int Category(MethodReference m)
    {
        var t=m.DeclaringType.FullName;var n=m.Name;
        if(t=="UnityEngine.RenderSettings")
        {
            if(n=="set_ambientProbe")return 0;
            if(n is "set_ambientMode" or "set_ambientIntensity" or "set_ambientLight" or "set_ambientSkyColor" or "set_ambientEquatorColor" or "set_ambientGroundColor")return 1;
            if(n is "set_sun" or "set_skybox" or "set_reflectionIntensity" or "set_customReflection")return 2;
        }
        if(t=="UnityEngine.DynamicGI"&&n is "UpdateEnvironment" or "SetEmissive" or "UpdateMaterials")return 3;
        if(t=="UnityEngine.Light"&&n.StartsWith("set_",StringComparison.Ordinal))return 4;
        if(t=="UnityEngine.GameObject"&&n=="AddComponent"&&m is GenericInstanceMethod g&&g.GenericArguments.Count==1&&g.GenericArguments[0].FullName=="UnityEngine.Light")return 5;
        if(t=="UnityEngine.LightProbes"&&(n=="set_bakedProbes"||n is "Tetrahedralize" or "TetrahedralizeAsync"))return 6;
        if(t=="UnityEngine.Rendering.SphericalHarmonicsL2"&&n is "set_Item" or "AddAmbientLight" or "AddDirectionalLight" or "Clear")return 7;
        if(t=="UnityEngine.Shader"&&n.StartsWith("SetGlobal",StringComparison.Ordinal))return 8;
        if(t=="UnityEngine.MaterialPropertyBlock"&&n.StartsWith("Set",StringComparison.Ordinal))return 9;
        return -1;
    }
    private static (int category,bool exact) Classify(Instruction i,Dictionary<string,HashSet<string>> owners)
    {
        if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference m)return (-1,false);
        int c=Category(m);if(c<0)return (-1,false);
        bool exact=Bound(m.DeclaringType,owners);
        if(c==5)exact=exact&&m is GenericInstanceMethod g&&Bound(g.GenericArguments[0],owners);
        return(c,exact);
    }

    // Match simple exact type identities, never names alone, forwarded types or guessed equivalence.
    private static string? TypeKey(TypeReference t)
    {
        if(t is TypeSpecification or GenericParameter || t.HasGenericParameters)return null;
        string? scope=t.Scope switch
        {
            AssemblyNameReference a=>a.FullName,
            ModuleDefinition m when m.Assembly is not null=>m.Assembly.Name.FullName,
            _=>null
        };
        return scope is null?null:JsonSerializer.Serialize(new[]{scope,t.FullName});
    }
    private static string? MethodKey(MethodReference m)
    {
        if(m is MethodSpecification || m.GenericParameters.Count!=0)return null;
        var owner=TypeKey(m.DeclaringType);var ret=TypeKey(m.ReturnType);
        if(owner is null||ret is null)return null;
        var keys=new List<string>{owner,m.Name,ret,m.HasThis?"instance":"static",m.ExplicitThis?"explicit":"implicit",((int)m.CallingConvention).ToString(System.Globalization.CultureInfo.InvariantCulture)};
        foreach(var p in m.Parameters){var k=TypeKey(p.ParameterType);if(k is null)return null;keys.Add(k);}
        return JsonSerializer.Serialize(keys);
    }
    private static bool PropertySetter(MethodDefinition m)
    {
        if(!m.IsStatic||m.HasThis||m.Parameters.Count!=1||m.ReturnType.MetadataType!=MetadataType.Void||!m.IsSetter)return false;
        var pk=TypeKey(m.Parameters[0].ParameterType);
        if(pk is null)return false;
        var props=m.DeclaringType.Properties.Where(p=>p.SetMethod==m).ToArray();
        return props.Length==1&&props[0].Parameters.Count==0&&m.Name=="set_"+props[0].Name&&TypeKey(props[0].PropertyType)==pk;
    }
    private static int ResolveFocus(MethodReference m,List<(string? key,bool property)> definitions)
    {
        var key=MethodKey(m);
        if(key is null)return 0; // unsupported signature
        var matches=definitions.Where(x=>x.key==key).ToArray();
        if(matches.Length==0)return 1;
        if(matches.Length!=1)return 2;
        return matches[0].property?4:3; // not a unique verified property / unique exact property
    }

    // Simple type identities only, as in the untouched strict MethodKey. Separate scope from type name.
    private sealed record SignatureShape(string[] Names,string[] Scopes,bool HasThis,bool ExplicitThis,int Convention);
    private sealed record NamedDefinition(string Name,string? Key,SignatureShape? Shape,bool Property);
    private static SignatureShape? Shape(MethodReference m)
    {
        if(MethodKey(m) is null)return null;
        var types=new List<TypeReference>{m.DeclaringType,m.ReturnType};
        types.AddRange(m.Parameters.Select(p=>p.ParameterType));
        var scopes=new List<string>();
        foreach(var t in types)
        {
            string? scope=t.Scope switch
            {
                AssemblyNameReference a=>a.FullName,
                ModuleDefinition module when module.Assembly is not null=>module.Assembly.Name.FullName,
                _=>null
            };
            if(scope is null)return null;
            scopes.Add(scope);
        }
        return new SignatureShape(types.Select(t=>t.FullName).ToArray(),scopes.ToArray(),m.HasThis,m.ExplicitThis,(int)m.CallingConvention);
    }
    // Bit order: owner name/scope, return name/scope, instance, explicit-this,
    // calling convention, parameter count, parameter names/scopes (last two only if equal arity).
    private static int Difference(SignatureShape a,SignatureShape b)
    {
        int mask=0;
        if(a.Names[0]!=b.Names[0])mask|=1;
        if(a.Scopes[0]!=b.Scopes[0])mask|=2;
        if(a.Names[1]!=b.Names[1])mask|=4;
        if(a.Scopes[1]!=b.Scopes[1])mask|=8;
        if(a.HasThis!=b.HasThis)mask|=16;
        if(a.ExplicitThis!=b.ExplicitThis)mask|=32;
        if(a.Convention!=b.Convention)mask|=64;
        if(a.Names.Length!=b.Names.Length)mask|=128;
        else
        {
            if(!a.Names.Skip(2).SequenceEqual(b.Names.Skip(2)))mask|=256;
            if(!a.Scopes.Skip(2).SequenceEqual(b.Scopes.Skip(2)))mask|=512;
        }
        return mask;
    }
    // Do not choose among overloaded same-name methods. Exact match remains the prior comparator.
    private static (int outcome,int mask,bool property) Diagnose(MethodReference m,List<NamedDefinition> defs)
    {
        var candidates=defs.Where(d=>d.Name==m.Name).ToArray();
        if(candidates.Length==0)return (0,0,false);
        if(candidates.Length!=1)return (1,0,false);
        var d=candidates[0];var left=Shape(m);var right=d.Shape;
        if(left is null||right is null)return (2,0,d.Property);
        int mask=Difference(left,right);
        Need((mask==0)==(MethodKey(m)==d.Key));
        return(mask==0?3:4,mask,d.Property);
    }
    private static void DifferenceSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticDifference",new Version(1,0)),"SyntheticDifference",ModuleKind.Dll);
        var mod=a.MainModule;
        var scope=new AssemblyNameReference("SyntheticEngine",new Version(1,0));
        var other=new AssemblyNameReference("SyntheticEngine",new Version(2,0));
        var owner=new TypeReference("Synthetic","Settings",mod,scope);
        MethodReference Make(TypeReference param,TypeReference ret)
        {
            var m=new MethodReference("set_Synthetic",ret,owner){HasThis=false};
            m.Parameters.Add(new ParameterDefinition(param));return m;
        }
        var good=Make(mod.TypeSystem.Single,mod.TypeSystem.Void);
        var defs=new List<NamedDefinition>{new(good.Name,MethodKey(good),Shape(good),true)};
        int count=0;
        void Check(bool pass){count++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_DIFFERENCE_SELFTEST_FAILED="+count);throw new InvalidOperationException("difference_selftest");}}
        Check(Diagnose(good,defs)==(3,0,true));
        Check(Diagnose(good,new())==(0,0,false));
        Check(Diagnose(good,new(){defs[0],defs[0]})==(1,0,false));
        Check(Diagnose(Make(new ByReferenceType(mod.TypeSystem.Single),mod.TypeSystem.Void),defs)==(2,0,true));
        var changedOwner=Make(mod.TypeSystem.Single,mod.TypeSystem.Void);
        changedOwner.DeclaringType=new TypeReference("Synthetic","Settings",mod,other);
        Check(Diagnose(changedOwner,defs)==(4,2,true));
        changedOwner.DeclaringType=new TypeReference("Synthetic","OtherSettings",mod,scope);
        Check(Diagnose(changedOwner,defs)==(4,1,true));
        Check(Diagnose(Make(mod.TypeSystem.Single,mod.TypeSystem.Int32),defs)==(4,4,true));
        Check(Diagnose(Make(mod.TypeSystem.Single,new TypeReference("System","Void",mod,other)),defs)==(4,8,true));
        var instance=Make(mod.TypeSystem.Single,mod.TypeSystem.Void);instance.HasThis=true;
        Check(Diagnose(instance,defs)==(4,16,true));
        instance.ExplicitThis=true;Check(Diagnose(instance,defs)==(4,48,true));
        var convention=Make(mod.TypeSystem.Single,mod.TypeSystem.Void);convention.CallingConvention=MethodCallingConvention.VarArg;
        Check(Diagnose(convention,defs)==(4,64,true));
        var arity=Make(mod.TypeSystem.Single,mod.TypeSystem.Void);arity.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));
        Check(Diagnose(arity,defs)==(4,128,true));
        Check(Diagnose(Make(mod.TypeSystem.Int32,mod.TypeSystem.Void),defs)==(4,256,true));
        Check(Diagnose(Make(new TypeReference("System","Single",mod,other),mod.TypeSystem.Void),defs)==(4,512,true));
        Check(Diagnose(good,new(){defs[0] with {Property=false}})==(3,0,false));
        Check(Diagnose(good,new(){defs[0] with {Shape=null,Key=null}})==(2,0,true));
        Console.WriteLine("GT_MANAGED_LIGHT_DIFFERENCE_SELFTEST_PASS="+count);
    }


    // Resolve only exact identities and explicit top-level type-forwarder edges in the authenticated provider set.
    // These endpoints are diagnostic; the original exact MethodKey and all acceptance gates remain unchanged.
    private sealed record ScopeProvider(HashSet<string> Definitions,Dictionary<string,string?[]> Forwarders);
    private static ScopeProvider IndexScopeProvider(ModuleDefinition module)
    {
        var definitions=new HashSet<string>(StringComparer.Ordinal);
        foreach(var t in module.GetTypes())Need(definitions.Add(t.FullName));
        var edges=module.ExportedTypes.Where(t=>t.IsForwarder)
            .GroupBy(t=>t.FullName,StringComparer.Ordinal)
            .ToDictionary(g=>g.Key,g=>g.Select(t=>t.Scope is AssemblyNameReference a?a.FullName:null).ToArray(),StringComparer.Ordinal);
        return new(definitions,edges);
    }
    // 0 direct, 1 explicit forwarded, 2 missing exact provider, 3 missing type,
    // 4 ambiguous/unsupported, 5 cycle or bounded hop exhaustion.
    private static (int State,string? Endpoint) ScopeEndpoint(string scope,string type,Dictionary<string,ScopeProvider> graph)
    {
        var visited=new HashSet<string>(StringComparer.Ordinal);
        for(int hop=0;hop<32;hop++)
        {
            if(!visited.Add(scope))return(5,null);
            if(!graph.TryGetValue(scope,out var provider))return(2,null);
            bool defined=provider.Definitions.Contains(type);
            bool forwarded=provider.Forwarders.TryGetValue(type,out var edges);
            if(defined&&forwarded)return(4,null);
            if(defined)return(hop==0?0:1,scope);
            if(!forwarded)return(3,null);
            if(edges is null||edges.Length!=1||edges[0] is not string target)return(4,null);
            scope=target;
        }
        return(5,null);
    }
    // Four identity components, plus fixed 16 if full strings differ for a reason outside them.
    private static int ScopeMask(string a,string b)
    {
        if(a==b)return 0;
        var l=new System.Reflection.AssemblyName(a);var r=new System.Reflection.AssemblyName(b);
        int mask=0;
        if(!string.Equals(l.Name,r.Name,StringComparison.Ordinal))mask|=1;
        if(l.Version!=r.Version)mask|=2;
        if(!string.Equals(l.CultureName??"",r.CultureName??"",StringComparison.Ordinal))mask|=4;
        if(!(l.GetPublicKeyToken()??Array.Empty<byte>()).SequenceEqual(r.GetPublicKeyToken()??Array.Empty<byte>()))mask|=8;
        return mask==0?16:mask;
    }
    // 0 both exact endpoints same, 1 both resolved but different, 2 reference only,
    // 3 definition only, 4 neither. Never infer identity from names or absence.
    private static int PairState((int State,string? Endpoint) l,(int State,string? Endpoint) r)
    {
        bool a=l.State<2,b=r.State<2;
        return a&&b?(l.Endpoint==r.Endpoint?0:1):a?2:b?3:4;
    }
    private static void ScopeSelftest()
    {
        const string t="Synthetic.Value";
        const string a="A, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null";
        const string b="B, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null";
        const string c="C, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null";
        ScopeProvider P(bool def,params string?[] targets)=>new(def?new(){t}:new(),targets.Length==0?new():new(){{t,targets}});
        var graph=new Dictionary<string,ScopeProvider>(StringComparer.Ordinal){{a,P(true)},{b,P(false,a)},{c,P(true)}};
        int count=0;
        void Check(bool pass){count++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_SCOPE_SELFTEST_FAILED="+count);throw new InvalidOperationException("scope_selftest");}}
        Check(ScopeEndpoint(a,t,graph)==(0,a));
        Check(ScopeEndpoint(b,t,graph)==(1,a));
        Check(PairState(ScopeEndpoint(b,t,graph),ScopeEndpoint(a,t,graph))==0);
        Check(PairState(ScopeEndpoint(c,t,graph),ScopeEndpoint(a,t,graph))==1);
        Check(ScopeEndpoint("missing",t,graph).State==2);
        Check(ScopeEndpoint(a,"Synthetic.Other",graph).State==3);
        graph[b]=P(false,a,c);Check(ScopeEndpoint(b,t,graph).State==4);
        graph[b]=P(false,(string?)null);Check(ScopeEndpoint(b,t,graph).State==4);
        graph[b]=P(true,a);Check(ScopeEndpoint(b,t,graph).State==4);
        graph[b]=P(false,b);Check(ScopeEndpoint(b,t,graph).State==5);
        graph[b]=P(false,"missing");Check(ScopeEndpoint(b,t,graph).State==2);
        Check(ScopeMask(a,b)==1&&ScopeMask(a,a)==0);
        Check(ScopeMask(a,a.Replace("1.0.0.0","2.0.0.0"))==2);
        Check(ScopeMask(a,a.Replace("neutral","en-US"))==4);
        Check(ScopeMask(a,a.Replace("Token=null","Token=0123456789abcdef"))==8);
        Check(PairState((0,a),(2,null))==2&&PairState((2,null),(1,a))==3&&PairState((3,null),(4,null))==4);
        Console.WriteLine("GT_MANAGED_LIGHT_SCOPE_SELFTEST_PASS="+count);
    }


    // Parse only the exact simple static signature subset; no token-name substitution.
    // Raw MemberRef/MethodDef blobs stay private, including every coded type handle.
    private sealed record RawShape(int[] Codes);
    private static string? IntrinsicName(int code)=>code switch
    {
        1=>"System.Void",2=>"System.Boolean",3=>"System.Char",4=>"System.SByte",
        5=>"System.Byte",6=>"System.Int16",7=>"System.UInt16",8=>"System.Int32",
        9=>"System.UInt32",10=>"System.Int64",11=>"System.UInt64",12=>"System.Single",
        13=>"System.Double",14=>"System.String",22=>"System.TypedReference",
        24=>"System.IntPtr",25=>"System.UIntPtr",28=>"System.Object",_=>null
    };
    private static bool Compressed(byte[] bytes,ref int cursor,out int value)
    {
        value=0;if(cursor>=bytes.Length)return false;
        int a=bytes[cursor++];
        if((a&128)==0){value=a;return true;}
        if((a&192)==128)
        {
            if(cursor>=bytes.Length)return false;
            value=((a&63)<<8)|bytes[cursor++];return value>=128;
        }
        if((a&224)==192)
        {
            if(bytes.Length-cursor<3)return false;
            value=((a&31)<<24)|(bytes[cursor++]<<16)|(bytes[cursor++]<<8)|bytes[cursor++];
            return value>=16384;
        }
        return false;
    }
    private static RawShape? ParseRaw(byte[] blob)
    {
        if(blob.Length<3||blob[0]!=0)return null; // default static, non-generic only
        int cursor=1;
        if(!Compressed(blob,ref cursor,out int count)||count>32)return null;
        var codes=new int[count+1];
        for(int slot=0;slot<codes.Length;slot++)
        {
            if(cursor>=blob.Length)return null;
            int code=blob[cursor++];
            if(IntrinsicName(code) is not null)
            {
                if(code==1&&slot!=0)return null;
            }
            else if(code is 17 or 18)
            {
                if(!Compressed(blob,ref cursor,out int coded)||(coded&3)==3||(coded>>2)==0)return null;
            }
            else return null; // no generic, modifiers, byref, array or other complex inference
            codes[slot]=code;
        }
        return cursor==blob.Length?new RawShape(codes):null;
    }
    private static RawShape? ReadRaw(System.Reflection.Metadata.MetadataReader reader,MethodReference m)
    {
        byte[] blob;
        if(m.MetadataToken.TokenType==TokenType.MemberRef)
        {
            var row=reader.GetMemberReference(System.Reflection.Metadata.Ecma335.MetadataTokens.MemberReferenceHandle((int)m.MetadataToken.RID));
            Need(reader.GetString(row.Name)==m.Name);
            blob=reader.GetBlobBytes(row.Signature);
        }
        else if(m.MetadataToken.TokenType==TokenType.Method)
        {
            var row=reader.GetMethodDefinition(System.Reflection.Metadata.Ecma335.MetadataTokens.MethodDefinitionHandle((int)m.MetadataToken.RID));
            Need(reader.GetString(row.Name)==m.Name);
            blob=reader.GetBlobBytes(row.Signature);
        }
        else return null;
        var parsed=ParseRaw(blob);
        if(parsed is null||m.HasThis||m.ExplicitThis||m.GenericParameters.Count!=0||parsed.Codes.Length!=m.Parameters.Count+1)return null;
        return parsed;
    }
    // 0 same intrinsic encoding independently consistent with both Cecil names;
    // 1 two intrinsic codes differ; 2 both same coded-handle form (not identity);
    // 3 mixed/different forms; 4 unsupported or intrinsic/name inconsistency.
    private static int RawClass(RawShape? left,RawShape? right,int slot,string name)
    {
        if(left is null||right is null||slot<0||slot>=left.Codes.Length||slot>=right.Codes.Length)return 4;
        int a=left.Codes[slot],b=right.Codes[slot];
        string? an=IntrinsicName(a),bn=IntrinsicName(b);
        if(an is not null&&bn is not null)
            return a!=b?1:an==name&&bn==name?0:4;
        if((a is 17 or 18)&&(b is 17 or 18)&&a==b)return 2;
        return 3;
    }
    private static int RawPair(RawShape? a,RawShape? b)=>a is not null?(b is not null?0:1):(b is not null?2:3);
    private static void RawSelftest()
    {
        int count=0;
        void Check(bool pass){count++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_RAW_SELFTEST_FAILED="+count);throw new InvalidOperationException("raw_selftest");}}
        Check(ParseRaw(new byte[]{0,0,1})?.Codes.SequenceEqual(new[]{1})==true);
        Check(ParseRaw(new byte[]{0,1,1,12})?.Codes.SequenceEqual(new[]{1,12})==true);
        Check(ParseRaw(new byte[]{0,1,1,18,5})?.Codes.SequenceEqual(new[]{1,18})==true);
        Check(ParseRaw(new byte[]{0,1,1,17,4})?.Codes.SequenceEqual(new[]{1,17})==true);
        Check(ParseRaw(new byte[]{0,1,1,17,128,128}) is not null);
        Check(ParseRaw(new byte[]{0,1,1,17,192,0,64,0}) is not null);
        Check(ParseRaw(new byte[]{16,0,1}) is null);
        Check(ParseRaw(new byte[]{0,1,1,18}) is null);
        Check(ParseRaw(new byte[]{0,1,1,18,7}) is null);
        Check(ParseRaw(new byte[]{0,1,1,18,128,4}) is null);
        Check(ParseRaw(new byte[]{0,1,1,1}) is null);
        Check(ParseRaw(new byte[]{0,0,1,0}) is null);
        Check(ParseRaw(new byte[]{0,1,1,29,12}) is null);
        var f=ParseRaw(new byte[]{0,1,1,12});var d=ParseRaw(new byte[]{0,1,1,13});
        Check(RawClass(f,f,1,"System.Single")==0&&RawClass(f,d,1,"System.Single")==1&&RawClass(f,f,1,"System.Double")==4);
        var v=ParseRaw(new byte[]{0,1,1,17,4});
        Check(RawClass(v,v,1,"Synthetic.Value")==2&&RawClass(f,v,1,"System.Single")==3&&RawPair(f,null)==1&&RawPair(null,f)==2&&RawPair(null,null)==3);
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticRaw",new Version(1,0)),"SyntheticRaw",ModuleKind.Dll);
        var mod=a.MainModule;
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);
        mod.Types.Add(t);
        var def=new MethodDefinition("Set",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
        def.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));t.Methods.Add(def);def.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var caller=new MethodDefinition("Caller",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);t.Methods.Add(caller);
        var owner=new TypeReference("Synthetic","External",mod,new AssemblyNameReference("SyntheticExternal",new Version(1,0)));
        var mr=new MethodReference("Set",mod.TypeSystem.Void,owner){HasThis=false};
        mr.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_R4,0f));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,mr));caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        using var ms=new MemoryStream();a.Write(ms);var bytes=ms.ToArray();
        using var cecil=AssemblyDefinition.ReadAssembly(new MemoryStream(bytes));
        using var pe=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(bytes));
        var reader=System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
        var persisted=cecil.MainModule.Types.Single(x=>x.Name=="Owner");
        var pd=persisted.Methods.Single(x=>x.Name=="Set");
        var pr=(MethodReference)persisted.Methods.Single(x=>x.Name=="Caller").Body.Instructions.Single(i=>i.OpCode.Code==Code.Call).Operand;
        var left=ReadRaw(reader,pr);var right=ReadRaw(reader,pd);
        Check(pr.MetadataToken.TokenType==TokenType.MemberRef&&pd.MetadataToken.TokenType==TokenType.Method&&RawPair(left,right)==0&&RawClass(left,right,0,"System.Void")==0&&RawClass(left,right,1,"System.Single")==0);
        Console.WriteLine("GT_MANAGED_LIGHT_RAW_SELFTEST_PASS="+count);
    }


    // A separate full-signature diagnostic. Primitive encodings are compared as
    // raw ECMA-335 intrinsic elements; coded types still require exact scope and
    // an authenticated direct/forwarded endpoint. Never change MethodKey.
    private sealed record CompleteSlot(int Code,string Name,string? Scope);
    private sealed record CompleteShape(string Owner,CompleteSlot[] Slots);

    // Compare the exact AssemblyRef row identity rather than assuming Cecil
    // assigned a nonzero metadata RID to its AssemblyNameReference wrapper.
    // The raw TypeRef still selects the assembly row; a conflicting nonzero
    // Cecil token is rejected, and identity fields must match independently.
    private static bool ExactAssemblyRefRow(System.Reflection.Metadata.MetadataReader reader,
        System.Reflection.Metadata.AssemblyReferenceHandle handle,AssemblyNameReference a)
    {
        if(handle.IsNil)return false;
        int token=System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(handle);
        if(a.MetadataToken.RID!=0&&a.MetadataToken.ToInt32()!=token)return false;
        var row=reader.GetAssemblyReference(handle);
        string culture=row.Culture.IsNil?"":reader.GetString(row.Culture);
        // Cecil may represent an absent culture with the canonical neutral display label.
        static string CanonicalCulture(string? value)=>string.IsNullOrEmpty(value)||value=="neutral"?"":value;
        byte[] raw=row.PublicKeyOrToken.IsNil?Array.Empty<byte>():reader.GetBlobBytes(row.PublicKeyOrToken);
        bool full=((int)row.Flags&1)!=0;
        byte[] cecil=full?(a.PublicKey??Array.Empty<byte>()):(a.PublicKeyToken??Array.Empty<byte>());
        return reader.GetString(row.Name)==a.Name&&row.Version==a.Version&&CanonicalCulture(culture)==CanonicalCulture(a.Culture)&&
            full==a.HasPublicKey&&raw.SequenceEqual(cecil)&&((int)row.Flags&0x301)==((int)a.Attributes&0x301);
    }

    private static bool VerifiedTypeToken(System.Reflection.Metadata.MetadataReader reader,TypeReference t,int token)
    {
        if(t is TypeSpecification or GenericParameter||t.DeclaringType is not null||
           t.MetadataToken.ToInt32()!=token||TypeKey(t) is null)return false;
        int table=token&unchecked((int)0xff000000),rid=token&0xffffff;
        if(rid==0)return false;
        if(table==0x01000000)
        {
            var row=reader.GetTypeReference(System.Reflection.Metadata.Ecma335.MetadataTokens.TypeReferenceHandle(rid));
            return row.ResolutionScope.Kind==System.Reflection.Metadata.HandleKind.AssemblyReference&&
                t.Scope is AssemblyNameReference a&&
                ExactAssemblyRefRow(reader,(System.Reflection.Metadata.AssemblyReferenceHandle)row.ResolutionScope,a)&&
                reader.GetString(row.Name)==t.Name&&reader.GetString(row.Namespace)==t.Namespace;
        }
        if(table==0x02000000)
        {
            var row=reader.GetTypeDefinition(System.Reflection.Metadata.Ecma335.MetadataTokens.TypeDefinitionHandle(rid));
            return row.GetDeclaringType().IsNil&&t.Scope is ModuleDefinition&&
                reader.GetString(row.Name)==t.Name&&reader.GetString(row.Namespace)==t.Namespace;
        }
        return false;
    }
    private static int CodedToken(int coded)
    {
        int rid=coded>>2;
        if(rid<=0||rid>0xffffff)return 0;
        return (coded&3) switch{0=>0x02000000|rid,1=>0x01000000|rid,_=>0};
    }
    private static string? ExactScope(TypeReference t)=>t.Scope switch
    {
        AssemblyNameReference a=>a.FullName,
        ModuleDefinition m when m.Assembly is not null=>m.Assembly.Name.FullName,
        _=>null
    };
    private static CompleteShape? ReadComplete(System.Reflection.Metadata.MetadataReader reader,MethodReference m)
    {
        var prior=ReadRaw(reader,m);
        if(prior is null||m.Parameters.Count!=1)return null;
        byte[] blob;int owner;
        if(m.MetadataToken.TokenType==TokenType.MemberRef)
        {
            var row=reader.GetMemberReference(System.Reflection.Metadata.Ecma335.MetadataTokens.MemberReferenceHandle((int)m.MetadataToken.RID));
            owner=System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(row.Parent);
            blob=reader.GetBlobBytes(row.Signature);
        }
        else if(m.MetadataToken.TokenType==TokenType.Method)
        {
            var row=reader.GetMethodDefinition(System.Reflection.Metadata.Ecma335.MetadataTokens.MethodDefinitionHandle((int)m.MetadataToken.RID));
            owner=System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(row.GetDeclaringType());
            blob=reader.GetBlobBytes(row.Signature);
        }
        else return null;
        var ownerKey=TypeKey(m.DeclaringType);
        if(ownerKey is null||!VerifiedTypeToken(reader,m.DeclaringType,owner))return null;
        int cursor=1;if(!Compressed(blob,ref cursor,out int count)||count!=1)return null;
        var types=new[]{m.ReturnType,m.Parameters[0].ParameterType};
        var slots=new CompleteSlot[2];
        for(int j=0;j<2;j++)
        {
            if(cursor>=blob.Length)return null;
            int code=blob[cursor++];var t=types[j];
            if(code!=prior.Codes[j]||t is TypeSpecification or GenericParameter)return null;
            if(IntrinsicName(code) is string intrinsic)
            {
                if(intrinsic!=t.FullName)return null;
                slots[j]=new(code,intrinsic,null);
            }
            else if(code is 17 or 18)
            {
                if(!Compressed(blob,ref cursor,out int coded))return null;
                int tok=CodedToken(coded);
                var scope=ExactScope(t);
                if(tok==0||scope is null||!VerifiedTypeToken(reader,t,tok)||
                   (code==17)!=t.IsValueType)return null;
                slots[j]=new(code,t.FullName,scope);
            }
            else return null;
        }
        return cursor==blob.Length?new CompleteShape(ownerKey,slots):null;
    }
    // 0 exact intrinsic form, 1 exact coded name/scope + same authenticated endpoint,
    // 2 identical coded name/scope but endpoint unresolved, 3 mismatch, 4 unsupported.
    private static int CompleteSlotState(CompleteShape? a,CompleteShape? b,int j,Dictionary<string,ScopeProvider> graph)
    {
        if(a is null||b is null||j<0||j>=a.Slots.Length||j>=b.Slots.Length)return 4;
        var l=a.Slots[j];var r=b.Slots[j];
        if(l.Code!=r.Code||l.Name!=r.Name)return 3;
        if(IntrinsicName(l.Code) is string intrinsic)return l.Scope is null&&r.Scope is null&&l.Name==intrinsic?0:4;
        if(l.Code is not (17 or 18)||l.Scope is null||r.Scope is null)return 4;
        if(l.Scope!=r.Scope)return 3;
        var le=ScopeEndpoint(l.Scope,l.Name,graph);var re=ScopeEndpoint(r.Scope,r.Name,graph);
        return PairState(le,re)==0?1:2;
    }
    // A complete static candidate is NOT a runtime binding or an accepted strict signature.
    private static int CompleteState(CompleteShape? a,CompleteShape? b,int ret,int arg)
    {
        if(a is null||b is null||ret==4||arg==4)return 1;
        if(a.Owner!=b.Owner)return 2;
        return (ret is 0 or 1)&&(arg is 0 or 1)?0:3;
    }
    private static void CompleteSelftest()
    {
        int count=0;
        void Check(bool pass){count++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_COMPLETE_SELFTEST_FAILED="+count);throw new InvalidOperationException("complete_selftest");}}
        const string scope="SyntheticEngine, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null";
        const string name="Synthetic.Value";
        var graph=new Dictionary<string,ScopeProvider>(StringComparer.Ordinal){{scope,new(new HashSet<string>{name},new Dictionary<string,string?[]>())}};
        var v=new CompleteSlot(1,"System.Void",null);
        var c=new CompleteSlot(17,name,scope);
        var a=new CompleteShape("owner",new[]{v,c});
        Check(CompleteSlotState(a,a,0,graph)==0);
        Check(CompleteSlotState(a,a,1,graph)==1);
        Check(CompleteSlotState(a,a,1,new())==2);
        Check(CompleteSlotState(a,a with{Slots=new[]{v,c with{Scope="other"}}},1,graph)==3);
        Check(CompleteSlotState(a,a with{Slots=new[]{v,c with{Code=18}}},1,graph)==3);
        Check(CompleteSlotState(a,null,1,graph)==4);
        Check(CompleteState(a,a,0,1)==0);
        Check(CompleteState(a,null,0,4)==1);
        Check(CompleteState(a,a with{Owner="other"},0,1)==2);
        Check(CompleteState(a,a,0,2)==3);
        Check(CodedToken(4)==0x02000001&&CodedToken(5)==0x01000001);
        Check(CodedToken(0)==0&&CodedToken(6)==0&&CodedToken(7)==0);
        // Persist a genuine MethodDef and MemberRef (with coded parameter type),
        // then independently recover each owner/parameter table identity.
        using var assembly=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticComplete",new Version(1,0)),"SyntheticComplete",ModuleKind.Dll);
        var mod=assembly.MainModule;
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(t);
        var val=new TypeDefinition("Synthetic","Value",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(val);
        var def=new MethodDefinition("Set",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
        def.Parameters.Add(new ParameterDefinition(val));t.Methods.Add(def);def.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var caller=new MethodDefinition("Caller",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);t.Methods.Add(caller);
        var ext=new AssemblyNameReference("SyntheticExternal",new Version(1,0,0,0));
        // A handcrafted reference must be registered before writing the authored PE.
        mod.AssemblyReferences.Add(ext);
        var extOwner=new TypeReference("Synthetic","External",mod,ext);
        var extParam=new TypeReference("Synthetic","Value",mod,ext);
        var mr=new MethodReference("Set",mod.TypeSystem.Void,extOwner){HasThis=false};mr.Parameters.Add(new ParameterDefinition(extParam));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldnull));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,mr));caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        using var ms=new MemoryStream();assembly.Write(ms);var bytes=ms.ToArray();
        using var persisted=AssemblyDefinition.ReadAssembly(new MemoryStream(bytes));
        using var pe=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(bytes));
        var reader=System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(pe);
        var pt=persisted.MainModule.Types.Single(x=>x.Name=="Owner");
        var pd=pt.Methods.Single(x=>x.Name=="Set");
        var pr=(MethodReference)pt.Methods.Single(x=>x.Name=="Caller").Body.Instructions.Single(i=>i.OpCode.Code==Code.Call).Operand;
        var r=ReadComplete(reader,pr);var d=ReadComplete(reader,pd);
        // Only authored fixture diagnostics; no original token or identity output.
        var refRow=reader.GetMemberReference(System.Reflection.Metadata.Ecma335.MetadataTokens.MemberReferenceHandle((int)pr.MetadataToken.RID));
        var refOwnerToken=System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(refRow.Parent);
        var param=pr.Parameters[0].ParameterType;
        var paramRow=reader.GetTypeReference(System.Reflection.Metadata.Ecma335.MetadataTokens.TypeReferenceHandle((int)param.MetadataToken.RID));
        bool rawOk=ReadRaw(reader,pr) is not null;
        bool ownerOk=VerifiedTypeToken(reader,pr.DeclaringType,refOwnerToken);
        bool paramOk=VerifiedTypeToken(reader,param,param.MetadataToken.ToInt32());
        bool assemblyOk=paramRow.ResolutionScope.Kind==System.Reflection.Metadata.HandleKind.AssemblyReference&&param.Scope is AssemblyNameReference sa&&
            ExactAssemblyRefRow(reader,(System.Reflection.Metadata.AssemblyReferenceHandle)paramRow.ResolutionScope,sa);
        Console.WriteLine("GT_MANAGED_LIGHT_COMPLETE_SYNTHETIC_SCOPE_KIND "+JsonSerializer.Serialize(new {
            ownerScopeKind=pr.DeclaringType.Scope?.GetType().Name,parameterScopeKind=param.Scope?.GetType().Name,
            rawParameterScopeKind=paramRow.ResolutionScope.Kind.ToString(),rawScopeIsNil=paramRow.ResolutionScope.IsNil,
            rawOwnerScopeKind=refRow.Parent.Kind.ToString(),assemblyReferenceCount=reader.AssemblyReferences.Count,
            rawOk,ownerOk,paramOk,assemblyOk,complete=r is not null
        }));
        if(param.Scope is not AssemblyNameReference syntheticScope||paramRow.ResolutionScope.Kind!=System.Reflection.Metadata.HandleKind.AssemblyReference)
            throw new InvalidOperationException("authored_scope_kind");
        var syntheticRaw=reader.GetAssemblyReference((System.Reflection.Metadata.AssemblyReferenceHandle)paramRow.ResolutionScope);
        var rawCulture=syntheticRaw.Culture.IsNil?"":reader.GetString(syntheticRaw.Culture);
        var rawKey=syntheticRaw.PublicKeyOrToken.IsNil?Array.Empty<byte>():reader.GetBlobBytes(syntheticRaw.PublicKeyOrToken);
        var cecilKey=syntheticScope.HasPublicKey?(syntheticScope.PublicKey??Array.Empty<byte>()):(syntheticScope.PublicKeyToken??Array.Empty<byte>());
        // Authored fixture only: these values cannot originate from the acquired game.
        Console.WriteLine("GT_MANAGED_LIGHT_COMPLETE_SYNTHETIC_CHECKS "+JsonSerializer.Serialize(new {
            rawOk,ownerOk,paramOk,assemblyOk,complete=r is not null,scopeMatches=r is not null&&r.Slots[1].Scope==ext.FullName,
            rawScopeToken=System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(paramRow.ResolutionScope),cecilScopeToken=syntheticScope.MetadataToken.ToInt32(),
            rawName=reader.GetString(syntheticRaw.Name),cecilName=syntheticScope.Name,
            rawVersion=syntheticRaw.Version.ToString(),cecilVersion=syntheticScope.Version.ToString(),
            rawCulture,cecilCulture=syntheticScope.Culture,rawFlags=(int)syntheticRaw.Flags,cecilFlags=(int)syntheticScope.Attributes,
            rawKeyLength=rawKey.Length,cecilKeyLength=cecilKey.Length,keyEqual=rawKey.SequenceEqual(cecilKey)
        }));
        Check(r is not null&&r.Slots[1].Code==18&&r.Slots[1].Scope==ext.FullName&&r.Slots[0].Code==1);
        Check(d is not null&&d.Slots[1].Code==18&&d.Slots[1].Scope==persisted.Name.FullName);
        Check(CompleteSlotState(r,d,1,new())==3);
        Check(!VerifiedTypeToken(reader,pr.Parameters[0].ParameterType,pt.MetadataToken.ToInt32()));
        // Exact raw assembly identity: reject wrong scope, version, name, and
        // an explicit conflicting RID; allow a zero wrapper RID only if all raw identity fields match.
        if(param.Scope is not AssemblyNameReference correct)
            throw new InvalidOperationException("authored_scope_kind");
        var handle=(System.Reflection.Metadata.AssemblyReferenceHandle)paramRow.ResolutionScope;
        Check(ExactAssemblyRefRow(reader,handle,correct));
        var same=new AssemblyNameReference(correct.Name,correct.Version){Culture=correct.Culture,Attributes=correct.Attributes};
        same.PublicKeyToken=correct.PublicKeyToken;
        Check(ExactAssemblyRefRow(reader,handle,same));
        same.Version=new Version(99,0);Check(!ExactAssemblyRefRow(reader,handle,same));
        same.Version=correct.Version;same.Name="SyntheticWrong";Check(!ExactAssemblyRefRow(reader,handle,same));
        same.Name=correct.Name;same.MetadataToken=new MetadataToken(TokenType.AssemblyRef,999);Check(!ExactAssemblyRefRow(reader,handle,same));
        Console.WriteLine("GT_MANAGED_LIGHT_COMPLETE_SELFTEST_PASS="+count);
    }

    private static readonly string[] FocusNames={
        "set_ambientMode","set_ambientIntensity","set_ambientLight","set_ambientSkyColor","set_ambientEquatorColor","set_ambientGroundColor",
        "set_sun","set_skybox","set_reflectionIntensity","set_customReflection"};
    // Immediate previous opcode only. No claim that it pushes the actual argument.
    private static int PreviousKind(Instruction? p)
    {
        if(p is null)return 0;
        return p.OpCode.Code switch
        {
            Code.Ldnull=>1,
            Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_M1 or Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8=>2,
            Code.Ldstr=>3,
            Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloca or Code.Ldloca_S=>4,
            Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarga or Code.Ldarga_S=>5,
            Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda=>6,
            Code.Call or Code.Callvirt or Code.Newobj=>7,
            _=>8
        };
    }
    private static void FocusSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticFocus",new Version(1,0)),"SyntheticFocus",ModuleKind.Dll);
        var mod=a.MainModule;
        var t=new TypeDefinition("UnityEngine","RenderSettings",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        var d=new MethodDefinition("set_ambientIntensity",MethodAttributes.Public|MethodAttributes.Static|MethodAttributes.SpecialName,mod.TypeSystem.Void);
        d.HasThis=false;d.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));t.Methods.Add(d);
        d.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var prop=new PropertyDefinition("ambientIntensity",PropertyAttributes.None,mod.TypeSystem.Single){SetMethod=d};t.Properties.Add(prop);d.SemanticsAttributes=MethodSemanticsAttributes.Setter;
        using var image=new MemoryStream();a.Write(image);image.Position=0;
        using var persisted=AssemblyDefinition.ReadAssembly(image,new ReaderParameters{InMemory=true});
        var persistedType=persisted.MainModule.GetType("UnityEngine.RenderSettings");
        var persistedMethod=persistedType.Methods.Single(m=>m.Name==d.Name);
        var tr=new TypeReference(t.Namespace,t.Name,mod,AssemblyNameReference.Parse(persisted.Name.FullName));
        MethodReference Ref(TypeReference arg,TypeReference ret,bool instance=false)
        {var m=new MethodReference(d.Name,ret,tr){HasThis=instance};m.Parameters.Add(new ParameterDefinition(arg));return m;}
        var good=Ref(mod.TypeSystem.Single,mod.TypeSystem.Void);
        var defs=new List<(string? key,bool property)>{(MethodKey(persistedMethod),PropertySetter(persistedMethod))};
        int control=0;
        void Check(bool pass){control++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_FOCUS_SELFTEST_FAILED="+control);throw new InvalidOperationException("focus_selftest");}}
        Check(defs[0].key is not null);
        Check(defs[0].property);
        Check(ResolveFocus(good,defs)==4);
        Check(ResolveFocus(Ref(mod.TypeSystem.Int32,mod.TypeSystem.Void),defs)==1);
        Check(ResolveFocus(Ref(mod.TypeSystem.Single,mod.TypeSystem.Int32),defs)==1);
        Check(ResolveFocus(Ref(mod.TypeSystem.Single,mod.TypeSystem.Void,true),defs)==1);
        Check(ResolveFocus(Ref(new ByReferenceType(mod.TypeSystem.Single),mod.TypeSystem.Void),defs)==0);
        var wrong=Ref(mod.TypeSystem.Single,mod.TypeSystem.Void);
        wrong.DeclaringType=new TypeReference(t.Namespace,t.Name,mod,new AssemblyNameReference(a.Name.Name,new Version(2,0)));
        Check(ResolveFocus(wrong,defs)==1);
        Check(ResolveFocus(good,new(){defs[0],defs[0]})==2);
        Check(ResolveFocus(good,new(){(defs[0].key,false)})==3);
        Check(PreviousKind(null)==0&&PreviousKind(Instruction.Create(OpCodes.Ldnull))==1);
        Check(PreviousKind(Instruction.Create(OpCodes.Ldc_R4,1f))==2&&PreviousKind(Instruction.Create(OpCodes.Ldstr,"synthetic"))==3);
        Check(PreviousKind(Instruction.Create(OpCodes.Ldloc_0))==4&&PreviousKind(Instruction.Create(OpCodes.Ldarg_0))==5);
        var field=new FieldReference("synthetic",mod.TypeSystem.Single,tr);
        Check(PreviousKind(Instruction.Create(OpCodes.Ldsfld,field))==6&&PreviousKind(Instruction.Create(OpCodes.Call,good))==7&&PreviousKind(Instruction.Create(OpCodes.Nop))==8);
        Console.WriteLine("GT_MANAGED_LIGHT_FOCUS_SELFTEST_PASS="+control);
    }

    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var engine=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>{engine.FullName});
        TypeReference T(string full,AssemblyNameReference scope)
        {int i=full.LastIndexOf('.');return new TypeReference(full[..i],full[(i+1)..],m,scope);}
        MethodReference M(string t,string n,AssemblyNameReference? scope=null)=>new MethodReference(n,m.TypeSystem.Void,T(t,scope??engine));
        var rows=new (string type,string name,int index)[]{
            ("UnityEngine.RenderSettings","set_ambientProbe",0),("UnityEngine.RenderSettings","set_ambientSkyColor",1),
            ("UnityEngine.RenderSettings","set_sun",2),("UnityEngine.DynamicGI","UpdateEnvironment",3),
            ("UnityEngine.Light","set_color",4),("UnityEngine.LightProbes","Tetrahedralize",6),
            ("UnityEngine.Rendering.SphericalHarmonicsL2","AddDirectionalLight",7),
            ("UnityEngine.Shader","SetGlobalVector",8),("UnityEngine.MaterialPropertyBlock","SetVector",9)};
        foreach(var r in rows)Need(Classify(Instruction.Create(OpCodes.Call,M(r.type,r.name)),owners)==(r.index,true));
        var add=M("UnityEngine.GameObject","AddComponent");add.GenericParameters.Add(new GenericParameter("T",add));
        var gi=new GenericInstanceMethod(add);gi.GenericArguments.Add(T("UnityEngine.Light",engine));
        Need(Classify(Instruction.Create(OpCodes.Callvirt,gi),owners)==(5,true));
        var wrong=new AssemblyNameReference("UnityEngine.CoreModule",new Version(2,0));
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.RenderSettings","set_ambientProbe",wrong)),owners)==(0,false));
        gi.GenericArguments[0]=T("UnityEngine.Light",wrong);
        Need(Classify(Instruction.Create(OpCodes.Callvirt,gi),owners)==(5,false));
        Need(Classify(Instruction.Create(OpCodes.Ldftn,M("UnityEngine.RenderSettings","set_ambientProbe")),owners)==(-1,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.RenderSettings","get_ambientProbe")),owners)==(-1,false));
        owners["UnityEngine.Shader"].Add(wrong.FullName);
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.Shader","SetGlobalVector")),owners)==(8,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("Other.Light","set_color")),owners)==(-1,false));
        Console.WriteLine("GT_MANAGED_LIGHT_PROVIDER_SELFTEST_PASS=16");
    }
    private static object Census(string root)
    {
        var paths=Directory.GetFiles(root,"*.dll",SearchOption.TopDirectoryOnly);
        Need(paths.Length==151);
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>());
        int providers=0;
        var definitions=new List<(string? key,bool property)>();
        var namedDefinitions=new List<NamedDefinition>();
        var graph=new Dictionary<string,ScopeProvider>(StringComparer.Ordinal);
        var rawDefinitions=new Dictionary<string,RawShape?>(StringComparer.Ordinal);
        var completeDefinitions=new Dictionary<string,CompleteShape?>(StringComparer.Ordinal);
        foreach(var path in paths.OrderBy(x=>x,StringComparer.Ordinal))
        {
            using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});
            Need(a.Modules.Count==1);providers++;
            Need(graph.TryAdd(a.Name.FullName,IndexScopeProvider(a.MainModule)));
            if(!EngineAssemblies.Contains(a.Name.Name))continue;
            using var providerPe=new System.Reflection.PortableExecutable.PEReader(File.OpenRead(path));
            var providerReader=System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(providerPe);
            foreach(var t in a.MainModule.GetTypes())
                if(owners.TryGetValue(t.FullName,out var identities))
                {
                    Need(identities.Add(a.Name.FullName));
                    if(t.FullName=="UnityEngine.RenderSettings")
                        foreach(var m in t.Methods.Where(m=>FocusNames.Contains(m.Name,StringComparer.Ordinal)))
                        {
                            definitions.Add((MethodKey(m),PropertySetter(m)));
                            namedDefinitions.Add(new(m.Name,MethodKey(m),Shape(m),PropertySetter(m)));
                            Need(rawDefinitions.TryAdd(m.Name,ReadRaw(providerReader,m)));
                            Need(completeDefinitions.TryAdd(m.Name,ReadComplete(providerReader,m)));
                        }
                }
        }
        using var game=AssemblyDefinition.ReadAssembly(Path.Combine(root,"Assembly-CSharp.dll"),new ReaderParameters{ReadSymbols=false,InMemory=true});
        Need(game.Name.Name=="Assembly-CSharp"&&game.Modules.Count==1);
        using var gamePe=new System.Reflection.PortableExecutable.PEReader(File.OpenRead(Path.Combine(root,"Assembly-CSharp.dll")));
        var gameReader=System.Reflection.Metadata.PEReaderExtensions.GetMetadataReader(gamePe);
        int methods=0,bodies=0;long instructions=0;
        var exact=new int[N];var unresolved=new int[N];var containing=new int[N];
        var focusNames=new int[10];var focusResolution=new[]{new int[5],new int[5]};var previous=new[]{new int[9],new int[9]};
        var diagnosis=new[]{new int[5],new int[5]};var dimensions=new[]{new int[10],new int[10]};var cardinality=new[]{new int[10],new int[10]};var properties=new[]{new int[2],new int[2]};
        var scopeMasks=Enumerable.Range(0,4).Select(_=>new int[17]).ToArray();
        var referenceStates=Enumerable.Range(0,4).Select(_=>new int[6]).ToArray();
        var definitionStates=Enumerable.Range(0,4).Select(_=>new int[6]).ToArray();
        var endpointPairs=Enumerable.Range(0,4).Select(_=>new int[5]).ToArray();
        var rawPairSupport=Enumerable.Range(0,2).Select(_=>new int[4]).ToArray();
        var rawSlotPartition=Enumerable.Range(0,4).Select(_=>new int[5]).ToArray();
        var completePartition=Enumerable.Range(0,2).Select(_=>new int[4]).ToArray();
        var completeSlots=Enumerable.Range(0,4).Select(_=>new int[5]).ToArray();
        var producerBoundary=Enumerable.Range(0,2).Select(_=>new int[4]).ToArray();
        var producerDirect=Enumerable.Range(0,2).Select(_=>new int[ArgumentProducers.Kinds]).ToArray();
        var producerTerminal=Enumerable.Range(0,2).Select(_=>new int[ArgumentProducers.Kinds]).ToArray();
        var producerLocal=Enumerable.Range(0,2).Select(_=>new int[5]).ToArray();
        var cfgOutcomes=Enumerable.Range(0,2).Select(_=>new int[8]).ToArray();
        var cfgOrigins=Enumerable.Range(0,2).Select(_=>new int[ArgumentProducers.Kinds]).ToArray();
        var cfgStores=new int[2];var cfgEntries=new int[2];
        var stackOutcome=Enumerable.Range(0,2).Select(_=>new int[5]).ToArray();
        var stackCategory=Enumerable.Range(0,2).Select(_=>new int[ArgumentProducers.Kinds]).ToArray();
        var stackStates=new int[2];
        foreach(var t in game.MainModule.GetTypes())
            foreach(var method in t.Methods)
            {
                Need(++methods<=200000);
                if(!method.HasBody)continue;
                bodies++;var seen=new HashSet<int>();
                foreach(var i in method.Body.Instructions)
                {
                    Need(++instructions<=10000000);
                    var (category,bound)=Classify(i,owners);
                    if(category<0)continue;
                    if(bound)
                    {
                        exact[category]++;seen.Add(category);
                        if(category is 1 or 2)
                        {
                            Need(i.Operand is MethodReference);
                            var mr=(MethodReference)i.Operand;
                            int index=Array.IndexOf(FocusNames,mr.Name);Need(index>=0);
                            focusNames[index]++;focusResolution[category-1][ResolveFocus(mr,definitions)]++;
                            previous[category-1][PreviousKind(i.Previous)]++;
                            int row=category-1;
                            var (outcome,mask,property)=Diagnose(mr,namedDefinitions);
                            diagnosis[row][outcome]++;
                            if(outcome>=2)properties[row][property?1:0]++;
                            if(outcome==4)
                            {
                                Need(mask>0&&mask<1024);
                                for(int bit=0;bit<10;bit++)if((mask&(1<<bit))!=0)dimensions[row][bit]++;
                                cardinality[row][System.Numerics.BitOperations.PopCount((uint)mask)-1]++;
                                Need((mask&~(8|512))==0&&property);
                                var left=Shape(mr)??throw new InvalidOperationException("scope_shape");
                                var right=namedDefinitions.Single(d=>d.Name==mr.Name).Shape??throw new InvalidOperationException("scope_shape");
                                Need(left.Names.SequenceEqual(right.Names)&&left.Scopes.Length==right.Scopes.Length);
                                var rawRef=ReadRaw(gameReader,mr);var rawDef=rawDefinitions[mr.Name];
                                rawPairSupport[row][RawPair(rawRef,rawDef)]++;
                                var fullRef=ReadComplete(gameReader,mr);var fullDef=completeDefinitions[mr.Name];
                                int ret=CompleteSlotState(fullRef,fullDef,0,graph),arg=CompleteSlotState(fullRef,fullDef,1,graph);
                                completeSlots[row*2][ret]++;completeSlots[row*2+1][arg]++;
                                int complete=CompleteState(fullRef,fullDef,ret,arg);
                                completePartition[row][complete]++;
                                if(complete==0)
                                {
                                    var p=ArgumentProducers.Analyze(method,i);
                                    producerBoundary[row][p.Boundary]++;producerDirect[row][p.Direct]++;
                                    producerTerminal[row][p.Terminal]++;producerLocal[row][p.Local]++;
                                    var refined=ArgumentProducers.AnalyzeStack(method,i,p);var c=refined.Prior;cfgOutcomes[row][c.Outcome]++;
                                    foreach(var s in refined.Unknown)
                                    {
                                        stackOutcome[row][s.Outcome]++;stackStates[row]+=s.States;
                                        for(int j=0;j<ArgumentProducers.Kinds;j++)stackCategory[row][j]+=s.Categories[j];
                                    }
                                    cfgStores[row]+=c.Stores;if(c.Entry)cfgEntries[row]++;
                                    for(int j=0;j<ArgumentProducers.Kinds;j++)cfgOrigins[row][j]+=c.Origins[j];
                                }
                                for(int slot=1;slot<left.Scopes.Length;slot++)
                                {
                                    if(left.Scopes[slot]==right.Scopes[slot])continue;
                                    int scopeRow=row*2+(slot==1?0:1);
                                    int delta=ScopeMask(left.Scopes[slot],right.Scopes[slot]);Need(delta>0&&delta<17);
                                    var l=ScopeEndpoint(left.Scopes[slot],left.Names[slot],graph);
                                    var r=ScopeEndpoint(right.Scopes[slot],right.Names[slot],graph);
                                    scopeMasks[scopeRow][delta]++;referenceStates[scopeRow][l.State]++;
                                    definitionStates[scopeRow][r.State]++;endpointPairs[scopeRow][PairState(l,r)]++;
                                    rawSlotPartition[scopeRow][RawClass(rawRef,rawDef,slot-1,left.Names[slot])]++;
                                }
                            }
                        }
                    }else unresolved[category]++;
                }
                foreach(var c in seen)containing[c]++;
            }
        return new {status="OBSERVED_STATIC_MANAGED_LIGHT_STACK_PRODUCER_PARTITION",providers_read=providers,game_assemblies_scanned=1,
            target_type_definition_counts=Types.OrderBy(x=>x,StringComparer.Ordinal).Select(t=>owners[t].Count).ToArray(),
            methods,bodies,instructions,exact_declaring_type_call_sites=exact,unresolved_declaring_type_call_sites=unresolved,
            methods_with_exact_declaring_type_call_sites=containing,focus_name_counts=focusNames,focus_signature_partition=focusResolution,focus_previous_opcode_partition=previous,method_signature_resolution_verified=false,
            same_name_definition_counts=FocusNames.Select(n=>namedDefinitions.Count(d=>d.Name==n)).ToArray(),
            unique_name_diagnosis_partition=diagnosis,mismatch_dimensions=dimensions,mismatch_cardinality=cardinality,unique_name_property_partition=properties,
            scope_identity_mask_histogram=scopeMasks,scope_reference_resolution=referenceStates,scope_definition_resolution=definitionStates,scope_endpoint_partition=endpointPairs,
            raw_signature_pair_support=rawPairSupport,raw_scope_slot_partition=rawSlotPartition,
            complete_signature_candidate_partition=completePartition,complete_signature_slot_partition=completeSlots,
            producer_boundary_partition=producerBoundary,producer_direct_partition=producerDirect,producer_terminal_partition=producerTerminal,producer_local_trace_partition=producerLocal,
            cfg_outcome_partition=cfgOutcomes,cfg_store_origin_partition=cfgOrigins,cfg_reaching_store_counts=cfgStores,cfg_entry_path_counts=cfgEntries,
            stack_unknown_store_outcome_partition=stackOutcome,stack_origin_category_counts=stackCategory,stack_visited_state_counts=stackStates,
            runtime_reachability_verified=false,scene_association_verified=false,actual_sh_values_verified=false,
            production=false,device=false,XAPK=false};
    }
    public static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();FocusSelftest();DifferenceSelftest();ScopeSelftest();RawSelftest();CompleteSelftest();ArgumentProducers.Selftest();ArgumentProducers.CfgSelftest();ArgumentProducers.StackSelftest();return 0;}
            Need(args.Length==2);var report=Census(args[0]);File.WriteAllText(args[1],JsonSerializer.Serialize(report));return 0;
        }
        catch{Console.Error.WriteLine("GT_MANAGED_LIGHT_PROVIDER_INCONCLUSIVE");return 2;}
    }
}
