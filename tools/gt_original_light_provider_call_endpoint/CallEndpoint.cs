// Static diagnostic of coded signature slots; never relax strict matching.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
internal static partial class Program
{
    private static bool ExactCodedDefinition(TypeReference a,TypeReference b,TypeDefinition d,SRM.MetadataReader reader)
    {
        var key=TypeKey(a);
        return key is not null&&key==TypeKey(b)&&key==TypeKey(d)&&
            a.IsValueType==b.IsValueType&&a.IsValueType==d.IsValueType&&
            d.MetadataToken.TokenType==TokenType.TypeDef&&OwnerToken(reader,d,d.MetadataToken.ToInt32());
    }
    private static bool CodedEndpoint(TypeReference a,TypeReference b,Dictionary<string,string> providers)
    {
        try
        {
            string? scope=ExactScope(a);
            if(scope is null||TypeKey(a)!=TypeKey(b)||!providers.TryGetValue(scope,out string? path))return false;
            using var asm=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});
            if(asm.Modules.Count!=1||asm.Name.FullName!=scope)return false;
            var types=asm.MainModule.GetTypes().Where(t=>t.FullName==a.FullName).ToArray();
            if(types.Length!=1)return false;
            using var pe=new System.Reflection.PortableExecutable.PEReader(File.OpenRead(path));
            return ExactCodedDefinition(a,b,types[0],SRM.PEReaderExtensions.GetMetadataReader(pe));
        }
        catch{return false;}
    }
    // 0 unsupported, 1 mismatch, 2 intrinsic only, 3 incomplete coded, 4 all coded authenticated.
    private static (int Outcome,int Intrinsic,int Coded,int Exact) EndpointPair(
        SRM.MetadataReader sr,MethodReference call,SRM.MetadataReader tr,MethodDefinition def,
        Func<TypeReference,TypeReference,bool> endpoint)
    {
        if(RawReferenceKind(sr,call,false)!=1||RawReferenceKind(tr,def,false)!=2)return(0,0,0,0);
        var a=ReadCall(sr,call);var b=ReadCall(tr,def);
        if(a is null||b is null)return(0,0,0,0);
        if(TypeKey(call.DeclaringType)!=TypeKey(def.DeclaringType)||call.Name!=def.Name||
            def.IsStatic!=!call.HasThis||!RawShapeEqual(a,b))return(1,0,0,0);
        var left=new[]{call.ReturnType}.Concat(call.Parameters.Select(p=>p.ParameterType)).ToArray();
        var right=new[]{def.ReturnType}.Concat(def.Parameters.Select(p=>p.ParameterType)).ToArray();
        int intrinsic=0,coded=0,exact=0;
        for(int j=0;j<a.Slots.Length;j++)
        {
            if(IntrinsicName(a.Slots[j].Code) is not null){intrinsic++;continue;}
            coded++;
            if(TypeKey(left[j])==TypeKey(right[j])&&endpoint(left[j],right[j]))exact++;
        }
        return(coded==0?2:exact==coded?4:3,intrinsic,coded,exact);
    }
    private sealed class CallEndpointCensus
    {
        internal readonly int[] Occurrences=new int[12];
        internal readonly int[][] Outcomes=Enumerable.Range(0,12).Select(_=>new int[6]).ToArray();
        internal readonly int[][] Slots=Enumerable.Range(0,12).Select(_=>new int[3]).ToArray();
        private readonly HashSet<int>[] refs=Enumerable.Range(0,12).Select(_=>new HashSet<int>()).ToArray();
        private readonly HashSet<(string,int)>[] defs=Enumerable.Range(0,12).Select(_=>new HashSet<(string,int)>()).ToArray();
        private readonly Dictionary<int,(string,int)> mapping=new();
        internal void Add(int row,SRM.MetadataReader reader,MethodReference call,TypeDefinition[] types,string path,Dictionary<string,string> providers)
        {
            Need(row>=0&&row<12&&row%2==1&&types.Length==1&&TypeKey(types[0])==TypeKey(call.DeclaringType));
            Occurrences[row]++;
            var t=types[0];var named=t.Methods.Where(m=>m.Name==call.Name).ToArray();
            Need(named.Length>0&&named.Length<=128);
            if(named.Length!=1){Outcomes[row][5]++;return;}
            var d=named[0];
            using var pe=new System.Reflection.PortableExecutable.PEReader(File.OpenRead(path));
            var q=EndpointPair(reader,call,SRM.PEReaderExtensions.GetMetadataReader(pe),d,(a,b)=>CodedEndpoint(a,b,providers));
            Outcomes[row][q.Outcome]++;Slots[row][0]+=q.Intrinsic;Slots[row][1]+=q.Coded;Slots[row][2]+=q.Exact;
            if(q.Outcome!=4)return;
            string? scope=ExactScope(t);Need(scope is not null);
            var key=(scope!,d.MetadataToken.ToInt32());int token=call.MetadataToken.ToInt32();
            if(mapping.TryGetValue(token,out var previous))Need(previous==key);else mapping.Add(token,key);
            refs[row].Add(token);defs[row].Add(key);
        }
        internal object Snapshot()=>new {
            occurrences=Occurrences,outcomes=Outcomes,slots=Slots,
            distinct_coded_refs=refs.Select(x=>x.Count).ToArray(),
            distinct_coded_definitions=defs.Select(x=>x.Count).ToArray(),
            global_distinct_coded_refs=mapping.Count,
            global_distinct_coded_definitions=defs.SelectMany(x=>x).Distinct().Count()
        };
    }
    private static void CallEndpointSelftest()
    {
        int n=0;
        void Check(bool pass){n++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_CALL_ENDPOINT_SELFTEST_FAILED="+n);throw new InvalidOperationException("call_endpoint_selftest");}}
        using var p=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("EndpointProvider",new Version(1,0)),"EndpointProvider",ModuleKind.Dll);
        var pm=p.MainModule;
        var payload=new TypeDefinition("Fixtures","Payload",TypeAttributes.Public,pm.TypeSystem.Object);pm.Types.Add(payload);
        var other=new TypeDefinition("Fixtures","Other",TypeAttributes.Public,pm.TypeSystem.Object);pm.Types.Add(other);
        var target=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,pm.TypeSystem.Object);pm.Types.Add(target);
        MethodDefinition Define(string name,TypeReference t)
        {
            var d=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,pm.TypeSystem.Single);
            d.Parameters.Add(new ParameterDefinition(t));target.Methods.Add(d);
            d.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_R4,1f));d.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));return d;
        }
        Define("M",payload);Define("I",pm.TypeSystem.Int32);
        using var c=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("EndpointConsumer",new Version(1,0)),"EndpointConsumer",ModuleKind.Dll);
        var cm=c.MainModule;var ct=new TypeDefinition("Fixtures","Caller",TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(ct);
        var scope=new AssemblyNameReference("EndpointProvider",new Version(1,0));cm.AssemblyReferences.Add(scope);
        var tp=new TypeReference("Fixtures","Payload",cm,scope);
        var to=new TypeReference("Fixtures","Target",cm,scope);
        var caller=new MethodDefinition("Run",MethodAttributes.Public|MethodAttributes.Static,cm.TypeSystem.Void);ct.Methods.Add(caller);
        MethodReference Ref(string name,TypeReference arg)
        {
            var m=new MethodReference(name,cm.TypeSystem.Single,to){HasThis=false};
            m.Parameters.Add(new ParameterDefinition(arg));return m;
        }
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldnull));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,Ref("M",tp)));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Pop));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_I4_1));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,Ref("I",cm.TypeSystem.Int32)));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Pop));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        using var ps=new MemoryStream();p.Write(ps);
        using var cs=new MemoryStream();c.Write(cs);
        byte[] pb=ps.ToArray(),cb=cs.ToArray();
        using var pa=AssemblyDefinition.ReadAssembly(new MemoryStream(pb));
        using var ca=AssemblyDefinition.ReadAssembly(new MemoryStream(cb));
        using var pp=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(pb));
        using var cp=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(cb));
        var pr=SRM.PEReaderExtensions.GetMetadataReader(pp);var cr=SRM.PEReaderExtensions.GetMetadataReader(cp);
        var td=pa.MainModule.GetType("Fixtures.Target");
        var d=td.Methods.Single(m=>m.Name=="M");var di=td.Methods.Single(m=>m.Name=="I");
        var pd=pa.MainModule.GetType("Fixtures.Payload");var od=pa.MainModule.GetType("Fixtures.Other");
        var ins=ca.MainModule.GetType("Fixtures.Caller").Methods.Single().Body.Instructions;
        var m=(MethodReference)ins[1].Operand;var mi=(MethodReference)ins[4].Operand;
        var a=m.Parameters[0].ParameterType;var b=d.Parameters[0].ParameterType;
        Check(RawReferenceKind(cr,m,false)==1&&RawReferenceKind(pr,d,false)==2);
        Check(ExactCodedDefinition(a,b,pd,pr));
        Check(!ExactCodedDefinition(a,b,od,pr));
        Check(!ExactCodedDefinition(a,od,pd,pr));
        Check(!ExactCodedDefinition(a,b,pd,cr));
        Check(EndpointPair(cr,m,pr,d,(x,y)=>ExactCodedDefinition(x,y,pd,pr))==(4,1,1,1));
        Check(EndpointPair(cr,m,pr,d,(_,_)=>false)==(3,1,1,0));
        Check(EndpointPair(cr,m,pr,di,(_,_)=>true).Outcome==1);
        Check(EndpointPair(pr,d,pr,d,(_,_)=>true).Outcome==0);
        Check(EndpointPair(cr,mi,pr,di,(_,_)=>false)==(2,2,0,0));
        Check(RawIntrinsicIdentity(cr,m,pr,d)==0);
        Check(RawIntrinsicIdentity(cr,mi,pr,di)==2);
        Check(!CodedEndpoint(a,b,new Dictionary<string,string>()));
        Console.WriteLine("GT_MANAGED_LIGHT_CALL_ENDPOINT_SELFTEST_PASS="+n);
    }
}
