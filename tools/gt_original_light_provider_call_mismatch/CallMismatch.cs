// Bounded diagnostics for the prior outcome-5 call occurrences only.
// Never changes strict reference acceptance or resolves/executes a method.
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
    private sealed record CallSlot(int Code,string Name,string Scope);
    private sealed record CallShape(bool HasThis,bool ExplicitThis,int Convention,CallSlot[] Slots);

    // Simple, non-generic signatures only. Authenticate each raw type token
    // against the Cecil operand; keep unsupported shapes separate.
    private static CallShape? ParseCall(byte[] blob,MethodReference m,SRM.MetadataReader reader)
    {
        if(MethodKey(m) is null||blob.Length<3||blob.Length>4096)return null;
        int header=blob[0],convention=header&15;
        if((header&0x90)!=0||convention is not (0 or 5)||
            ((header&32)!=0)!=m.HasThis||((header&64)!=0)!=m.ExplicitThis||
            m.ExplicitThis&&!m.HasThis||convention!=(int)m.CallingConvention)return null;
        int cursor=1;
        if(!Compressed(blob,ref cursor,out int n)||n>32||n!=m.Parameters.Count)return null;
        var types=new[]{m.ReturnType}.Concat(m.Parameters.Select(p=>p.ParameterType)).ToArray();
        var slots=new CallSlot[n+1];
        for(int j=0;j<slots.Length;j++)
        {
            if(cursor>=blob.Length)return null;
            int code=blob[cursor++];var t=types[j];var scope=ExactScope(t);
            if(scope is null||TypeKey(t) is null)return null;
            if(IntrinsicName(code) is string intrinsic)
            {
                if(intrinsic!=t.FullName||code==1&&j!=0)return null;
            }
            else if(code is 17 or 18)
            {
                if(!Compressed(blob,ref cursor,out int coded))return null;
                int token=CodedToken(coded);
                if(token==0||!OwnerToken(reader,t,token)||(code==17)!=t.IsValueType)return null;
            }
            else return null;
            slots[j]=new(code,t.FullName,scope);
        }
        return cursor==blob.Length?new(m.HasThis,m.ExplicitThis,convention,slots):null;
    }
    private static CallShape? ReadCall(SRM.MetadataReader reader,MethodReference m)
    {
        try
        {
            if(RawReferenceKind(reader,m,false)==0)return null;
            byte[] blob;
            if(m.MetadataToken.TokenType==TokenType.MemberRef)
            {
                var row=reader.GetMemberReference(TOK.MemberReferenceHandle((int)m.MetadataToken.RID));
                blob=reader.GetBlobBytes(row.Signature);
            }
            else if(m is MethodDefinition d&&m.MetadataToken.TokenType==TokenType.Method)
            {
                var row=reader.GetMethodDefinition(TOK.MethodDefinitionHandle((int)m.MetadataToken.RID));
                bool stat=((int)row.Attributes&16)!=0;
                if(stat!=d.IsStatic||stat==d.HasThis)return null;
                blob=reader.GetBlobBytes(row.Signature);
            }
            else return null;
            return ParseCall(blob,m,reader);
        }
        catch{return null;}
    }

    // Compare per-pair, not per occurrence. Parameter slots are compared only
    // when counts agree; scope mismatches on raw intrinsic slots stay visible.
    // Bits: this, explicit, convention, arity, return name/scope,
    // parameter name/scope, return encoding, parameter encoding.
    private const int CallDimensions=10;
    private static int CallMask(CallShape a,CallShape b)
    {
        int mask=0;
        if(a.HasThis!=b.HasThis)mask|=1;
        if(a.ExplicitThis!=b.ExplicitThis)mask|=2;
        if(a.Convention!=b.Convention)mask|=4;
        if(a.Slots.Length!=b.Slots.Length)mask|=8;
        if(a.Slots[0].Name!=b.Slots[0].Name)mask|=16;
        if(a.Slots[0].Scope!=b.Slots[0].Scope)mask|=32;
        if(a.Slots[0].Code!=b.Slots[0].Code)mask|=256;
        if(a.Slots.Length==b.Slots.Length)
            for(int j=1;j<a.Slots.Length;j++)
            {
                if(a.Slots[j].Name!=b.Slots[j].Name)mask|=64;
                if(a.Slots[j].Scope!=b.Slots[j].Scope)mask|=128;
                if(a.Slots[j].Code!=b.Slots[j].Code)mask|=512;
            }
        return mask;
    }
    // Equal encoded simple shape only: not proof of a coded type endpoint,
    // method resolution, or runtime equivalence.
    private static bool RawShapeEqual(CallShape a,CallShape b)
    {
        if(a.HasThis!=b.HasThis||a.ExplicitThis!=b.ExplicitThis||a.Convention!=b.Convention||a.Slots.Length!=b.Slots.Length)return false;
        for(int j=0;j<a.Slots.Length;j++)
        {
            var x=a.Slots[j];var y=b.Slots[j];
            if(x.Code!=y.Code||x.Name!=y.Name)return false;
            if(IntrinsicName(x.Code) is null&&x.Scope!=y.Scope)return false;
        }
        return true;
    }
    private static bool IntrinsicScopeOnly(CallShape a,CallShape b,int mask)=>
        mask!=0&&(mask&~(32|128))==0&&RawShapeEqual(a,b);

    private sealed class CallMismatchCensus
    {
        internal readonly int[] Occurrences=new int[12];
        internal readonly int[] CandidatePairs=new int[12];
        internal readonly int[] SupportedPairs=new int[12];
        internal readonly int[] UnsupportedPairs=new int[12];
        internal readonly int[] RawShapeEqualPairs=new int[12];
        internal readonly int[] IntrinsicScopeOnlyPairs=new int[12];
        internal readonly int[][] Dimensions=Enumerable.Range(0,12).Select(_=>new int[CallDimensions]).ToArray();
        internal readonly int[][] Cardinality=Enumerable.Range(0,12).Select(_=>new int[CallDimensions+1]).ToArray();
        // 0 no supported pair, 1 mixed support, 2 all supported; no ranking.
        internal readonly int[][] Coverage=Enumerable.Range(0,12).Select(_=>new int[3]).ToArray();
        // 0 one same-name candidate, 1 multiple same-name candidates.
        internal readonly int[][] NameMultiplicity=Enumerable.Range(0,12).Select(_=>new int[2]).ToArray();

        internal void Add(int row,SRM.MetadataReader source,MethodReference m,TypeDefinition[] owners,string path)
        {
            Need(row>=0&&row<12&&row%2==1&&owners.Length==1&&TypeKey(owners[0])==TypeKey(m.DeclaringType));
            var named=owners[0].Methods.Where(d=>d.Name==m.Name).ToArray();
            Need(named.Length>0&&named.Length<=128);
            Occurrences[row]++;CandidatePairs[row]+=named.Length;
            NameMultiplicity[row][named.Length==1?0:1]++;
            using var pe=new System.Reflection.PortableExecutable.PEReader(File.OpenRead(path));
            var target=SRM.PEReaderExtensions.GetMetadataReader(pe);
            var left=ReadCall(source,m);
            int supported=0;
            foreach(var d in named)
            {
                // The historical matcher already rejected every such pair.
                Need(d.IsStatic!=!m.HasThis||MethodKey(d)!=MethodKey(m));
                var right=ReadCall(target,d);
                if(left is null||right is null){UnsupportedPairs[row]++;continue;}
                supported++;SupportedPairs[row]++;
                int mask=CallMask(left,right);
                Need(mask>0);
                int bits=0;
                for(int bit=0;bit<CallDimensions;bit++)
                    if((mask&(1<<bit))!=0){Dimensions[row][bit]++;bits++;}
                Cardinality[row][bits]++;
                if(RawShapeEqual(left,right))RawShapeEqualPairs[row]++;
                if(IntrinsicScopeOnly(left,right,mask))IntrinsicScopeOnlyPairs[row]++;
            }
            Coverage[row][supported==0?0:supported==named.Length?2:1]++;
        }
    }
    private static void CallMismatchSelftest()
    {
        int n=0;
        void Check(bool pass){n++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_CALL_MISMATCH_SELFTEST_FAILED="+n);throw new InvalidOperationException("call_mismatch_selftest");}}
        var f=new CallSlot(12,"System.Single","CoreA");
        var g=new CallSlot(12,"System.Single","CoreB");
        var i=new CallSlot(8,"System.Int32","CoreA");
        var v=new CallSlot(17,"Synthetic.Value","ScopeA");
        var w=new CallSlot(17,"Synthetic.Value","ScopeB");
        var a=new CallShape(false,false,0,new[]{f,f});
        Check(CallMask(a,a)==0&&RawShapeEqual(a,a));
        Check(CallMask(a,a with{HasThis=true})==1&&!RawShapeEqual(a,a with{HasThis=true}));
        Check(CallMask(a,a with{ExplicitThis=true})==2);
        Check(CallMask(a,a with{Convention=5})==4);
        Check(CallMask(a,a with{Slots=new[]{f}})==8);
        Check(CallMask(a,a with{Slots=new[]{i,f}})==(16|256));
        Check(CallMask(a,a with{Slots=new[]{g,f}})==32&&IntrinsicScopeOnly(a,a with{Slots=new[]{g,f}},32));
        Check(CallMask(a,a with{Slots=new[]{f,i}})==(64|512));
        Check(CallMask(a,a with{Slots=new[]{f,g}})==128&&IntrinsicScopeOnly(a,a with{Slots=new[]{f,g}},128));
        var b=a with{Slots=new[]{f,v}};var c=a with{Slots=new[]{f,w}};
        Check(CallMask(b,c)==128&&!RawShapeEqual(b,c)&&!IntrinsicScopeOnly(b,c,128));
        Check(CallMask(a,a with{Slots=new[]{g,g}})==160&&RawShapeEqual(a,a with{Slots=new[]{g,g}}));
        Check(CallMask(a,a with{Slots=new[]{f,i,g}})==8);
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("CallMismatchFixtures",new Version(1,0)),"CallMismatchFixtures",ModuleKind.Dll);
        var mod=asm.MainModule;
        var owner=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(owner);
        var def=new MethodDefinition("M",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Single);owner.Methods.Add(def);
        def.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_R4,1f));def.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var extScope=new AssemblyNameReference("CallMismatchExternal",new Version(1,0));mod.AssemblyReferences.Add(extScope);
        var ext=new TypeReference("Fixtures","Target",mod,extScope);
        var mr=new MethodReference("M",mod.TypeSystem.Single,ext){HasThis=false};
        var caller=new MethodDefinition("Caller",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);owner.Methods.Add(caller);
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Call,mr));caller.Body.Instructions.Add(Instruction.Create(OpCodes.Pop));caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        using var ms=new MemoryStream();asm.Write(ms);byte[] image=ms.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(image));
        using var pe=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(image));
        var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var t=parsed.MainModule.GetType("Fixtures.Target");
        var pd=t.Methods.Single(x=>x.Name=="M");
        var pr=(MethodReference)t.Methods.Single(x=>x.Name=="Caller").Body.Instructions[0].Operand;
        var l=ReadCall(reader,pr);var r=ReadCall(reader,pd);
        Check(l is not null&&r is not null&&RawShapeEqual(l,r));
        Check(ParseCall(new byte[]{0,0,12},pr,reader) is not null);
        Check(ParseCall(new byte[]{32,0,12},pr,reader) is null&&ParseCall(new byte[]{0,0,8},pr,reader) is null);
        Check(ParseCall(new byte[]{0,0,12,0},pr,reader) is null&&ParseCall(new byte[]{0,1,12},pr,reader) is null&&ParseCall(new byte[]{16,0,12},pr,reader) is null);
        Console.WriteLine("GT_MANAGED_LIGHT_CALL_MISMATCH_SELFTEST_PASS="+n);
    }
}
