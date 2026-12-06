// Static identity census only; no relaxed strict method resolution.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using TOK=System.Reflection.Metadata.Ecma335.MetadataTokens;
internal static partial class Program
{
    // 0 unsupported, 1 mismatch, 2 exact intrinsic-only candidate.
    private static int RawIntrinsicIdentity(SRM.MetadataReader source,MethodReference call,
        SRM.MetadataReader target,MethodDefinition def)
    {
        try
        {
            if(RawReferenceKind(source,call,false)!=1||RawReferenceKind(target,def,false)!=2)return 0;
            var left=ReadCall(source,call);var right=ReadCall(target,def);
            if(left is null||right is null)return 0;
            if(left.Slots.Any(s=>IntrinsicName(s.Code) is null)||right.Slots.Any(s=>IntrinsicName(s.Code) is null))return 0;
            var owner=TypeKey(call.DeclaringType);
            if(owner is null||owner!=TypeKey(def.DeclaringType)||call.Name!=def.Name||
                def.IsStatic!=!call.HasThis||!RawShapeEqual(left,right))return 1;
            var lr=source.GetMemberReference(TOK.MemberReferenceHandle((int)call.MetadataToken.RID));
            var rr=target.GetMethodDefinition(TOK.MethodDefinitionHandle((int)def.MetadataToken.RID));
            return source.GetBlobBytes(lr.Signature).SequenceEqual(target.GetBlobBytes(rr.Signature))?2:1;
        }
        catch{return 0;}
    }
    private sealed class CallIdentityCensus
    {
        internal readonly int[] Occurrences=new int[12];
        // unsupported, mismatch, multiple named definitions, sole exact candidate
        internal readonly int[][] Outcomes=Enumerable.Range(0,12).Select(_=>new int[4]).ToArray();
        private readonly HashSet<int>[] refs=Enumerable.Range(0,12).Select(_=>new HashSet<int>()).ToArray();
        private readonly HashSet<(string,int)>[] defs=Enumerable.Range(0,12).Select(_=>new HashSet<(string,int)>()).ToArray();
        private readonly HashSet<(string,int)>[] owners=Enumerable.Range(0,12).Select(_=>new HashSet<(string,int)>()).ToArray();
        private readonly Dictionary<int,(string,int)> mapping=new();
        internal void Add(int row,SRM.MetadataReader source,MethodReference call,TypeDefinition[] types,string path)
        {
            Need(row>=0&&row<12&&row%2==1&&types.Length==1&&TypeKey(types[0])==TypeKey(call.DeclaringType));
            var t=types[0];var named=t.Methods.Where(d=>d.Name==call.Name).ToArray();
            Need(named.Length>0&&named.Length<=128);
            using var pe=new System.Reflection.PortableExecutable.PEReader(File.OpenRead(path));
            AddCore(row,source,call,SRM.PEReaderExtensions.GetMetadataReader(pe),t,named);
        }
        internal void AddCore(int row,SRM.MetadataReader source,MethodReference call,
            SRM.MetadataReader target,TypeDefinition type,MethodDefinition[] named)
        {
            Need(row>=0&&row<12&&row%2==1&&named.Length>0&&named.Length<=128);
            Occurrences[row]++;
            int token=call.MetadataToken.ToInt32();
            if(RawReferenceKind(source,call,false)!=1){Outcomes[row][0]++;return;}
            refs[row].Add(token);
            if(named.Length!=1){Outcomes[row][2]++;return;}
            var def=named[0];int status=RawIntrinsicIdentity(source,call,target,def);
            if(status!=2){Outcomes[row][status]++;return;}
            string? scope=ExactScope(type);
            Need(scope is not null&&TypeKey(type)==TypeKey(def.DeclaringType)&&
                type.MetadataToken.TokenType==TokenType.TypeDef&&def.MetadataToken.TokenType==TokenType.Method);
            var key=(scope!,def.MetadataToken.ToInt32());
            if(mapping.TryGetValue(token,out var previous))Need(previous==key);
            else mapping.Add(token,key);
            defs[row].Add(key);owners[row].Add((scope!,type.MetadataToken.ToInt32()));
            Outcomes[row][3]++;
        }
        internal object Snapshot()=>new {
            occurrences=Occurrences,outcomes=Outcomes,
            distinct_refs=refs.Select(x=>x.Count).ToArray(),
            distinct_candidate_definitions=defs.Select(x=>x.Count).ToArray(),
            distinct_candidate_owners=owners.Select(x=>x.Count).ToArray(),
            global_distinct_refs=refs.SelectMany(x=>x).Distinct().Count(),
            global_distinct_candidate_refs=mapping.Count,
            global_distinct_candidate_definitions=defs.SelectMany(x=>x).Distinct().Count(),
            global_distinct_candidate_owners=owners.SelectMany(x=>x).Distinct().Count()
        };
    }
    private static void CallIdentitySelftest()
    {
        int n=0;
        void Check(bool pass){n++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_CALL_IDENTITY_SELFTEST_FAILED="+n);throw new InvalidOperationException("call_identity_selftest");}}
        using var provider=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("IdentityProvider",new Version(1,0)),"IdentityProvider",ModuleKind.Dll);
        var pm=provider.MainModule;
        var owner=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,pm.TypeSystem.Object);pm.Types.Add(owner);
        var other=new TypeDefinition("Fixtures","Other",TypeAttributes.Public,pm.TypeSystem.Object);pm.Types.Add(other);
        MethodDefinition Define(TypeDefinition t,string name,TypeReference arg)
        {
            var d=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,pm.TypeSystem.Void);
            d.Parameters.Add(new ParameterDefinition(arg));t.Methods.Add(d);
            d.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));return d;
        }
        Define(owner,"M",pm.TypeSystem.Single);Define(owner,"N",pm.TypeSystem.Int32);
        Define(other,"M",pm.TypeSystem.Single);
        using var consumer=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("IdentityConsumer",new Version(1,0)),"IdentityConsumer",ModuleKind.Dll);
        var cm=consumer.MainModule;var ct=new TypeDefinition("Fixtures","Caller",TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(ct);
        var scope=new AssemblyNameReference("IdentityProvider",new Version(1,0));cm.AssemblyReferences.Add(scope);
        var targetType=new TypeReference("Fixtures","Target",cm,scope);
        var caller=new MethodDefinition("Run",MethodAttributes.Public|MethodAttributes.Static,cm.TypeSystem.Void);ct.Methods.Add(caller);
        MethodReference Ref(string name,TypeReference arg)
        {
            var m=new MethodReference(name,cm.TypeSystem.Void,targetType){HasThis=false};
            m.Parameters.Add(new ParameterDefinition(arg));return m;
        }
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_R4,1f));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,Ref("M",cm.TypeSystem.Single)));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_I4_1));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,Ref("N",cm.TypeSystem.Int32)));
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        using var pbytes=new MemoryStream();provider.Write(pbytes);
        using var cbytes=new MemoryStream();consumer.Write(cbytes);
        byte[] pi=pbytes.ToArray(),ci=cbytes.ToArray();
        using var p=AssemblyDefinition.ReadAssembly(new MemoryStream(pi));
        using var c=AssemblyDefinition.ReadAssembly(new MemoryStream(ci));
        using var pp=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(pi));
        using var cp=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(ci));
        var pr=SRM.PEReaderExtensions.GetMetadataReader(pp);var cr=SRM.PEReaderExtensions.GetMetadataReader(cp);
        var t=p.MainModule.GetType("Fixtures.Target");
        var a=t.Methods.Single(x=>x.Name=="M");var b=t.Methods.Single(x=>x.Name=="N");
        var o=p.MainModule.GetType("Fixtures.Other").Methods.Single(x=>x.Name=="M");
        var ins=c.MainModule.GetType("Fixtures.Caller").Methods.Single().Body.Instructions;
        var x=(MethodReference)ins[1].Operand;var y=(MethodReference)ins[3].Operand;
        Check(RawReferenceKind(cr,x,false)==1&&RawReferenceKind(pr,a,false)==2);
        Check(RawIntrinsicIdentity(cr,x,pr,a)==2);
        Check(RawIntrinsicIdentity(cr,y,pr,b)==2);
        Check(RawIntrinsicIdentity(cr,x,pr,b)==1);
        Check(RawIntrinsicIdentity(cr,x,pr,o)==1);
        Check(RawIntrinsicIdentity(pr,a,pr,a)==0);
        Check(RawIntrinsicIdentity(pr,x,pr,a)!=2);
        Check(x.MetadataToken.ToInt32()!=y.MetadataToken.ToInt32());
        var census=new CallIdentityCensus();
        census.AddCore(1,cr,x,pr,t,new[]{a});
        census.AddCore(1,cr,x,pr,t,new[]{a});
        census.AddCore(7,cr,x,pr,t,new[]{a});
        census.AddCore(7,cr,y,pr,t,new[]{b});
        Check(census.Occurrences[1]==2&&census.Occurrences[7]==2);
        Check(census.Outcomes[1][3]==2&&census.Outcomes[7][3]==2);
        var snapshot=System.Text.Json.JsonSerializer.SerializeToElement(census.Snapshot());
        Check(snapshot.GetProperty("global_distinct_refs").GetInt32()==2&&snapshot.GetProperty("global_distinct_candidate_refs").GetInt32()==2);
        Check(snapshot.GetProperty("global_distinct_candidate_definitions").GetInt32()==2&&snapshot.GetProperty("global_distinct_candidate_owners").GetInt32()==1);
        census.AddCore(3,cr,x,pr,t,new[]{a,b});
        Check(census.Outcomes[3][2]==1&&census.Outcomes[3][3]==0);
        census.AddCore(5,cr,x,pr,t,new[]{b});
        Check(census.Outcomes[5][1]==1&&census.Outcomes[5][3]==0);
        Console.WriteLine("GT_MANAGED_LIGHT_CALL_IDENTITY_SELFTEST_PASS="+n);
    }
}
