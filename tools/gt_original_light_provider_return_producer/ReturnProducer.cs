// Replay the two previously authenticated unique return-local stores.
// Counts/categories only; no raw IL, offsets, identities, runtime or value inference.
using System;
using System.Linq;
using System.Collections.Generic;
using System.IO;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using PE=System.Reflection.PortableExecutable;

internal static partial class ArgumentProducers
{
    // Require the historical CFG result and independently select the only direct
    // store. No address-exposed locals, multiple stores, or entry paths admitted.
    internal static Instruction? UniqueReturnProducer(MethodDefinition m)
    {
        var q=DiagnoseReturns(m);
        if(q.Site[4]!=1||q.Site.Sum()!=1||q.DirectStores!=1||q.ReachingStores!=1||
           q.Cfg[4]!=1||q.EntryPaths!=0||q.Stores.Sum()!=1)return null;
        var ins=m.Body.Instructions.ToArray();
        var ret=ins.Single(i=>i.OpCode.Code==Code.Ret);
        var edges=CfgEdges(m,ins);
        if(edges is null)return null;
        int at=Array.IndexOf(ins,ret);
        var reach=new HashSet<int>();var work=new Stack<int>();work.Push(0);
        while(work.Count>0){int i=work.Pop();if(!reach.Add(i))continue;foreach(int j in edges[i])work.Push(j);}
        var pred=reach.Where(i=>edges[i].Contains(at)).Select(i=>ins[i]).ToArray();
        if(pred.Length==0)return null;
        int local=LocalIndex(pred[0],false);
        if(local<0||pred.Any(i=>LocalIndex(i,false)!=local)||AddressExposed(m,local))return null;
        var stores=ins.Where(i=>LocalIndex(i,true)==local).ToArray();
        if(stores.Length!=1||!reach.Contains(Array.IndexOf(ins,stores[0])))return null;
        int budget=ScanLimit;
        var producer=Find(stores[0],Leaders(m),ref budget);
        return producer is not null&&Kind(producer)>0&&Kind(producer)!=8&&q.Stores[Kind(producer)]==1?producer:null;
    }
    internal static int ProducerCategory(Instruction i)=>Kind(i);
    internal static int ProducerInputs(Instruction i)=>Effects(i,out int p,out int q)&&q==1&&p>=0&&p<=DepthLimit?p:-1;
    // Direct intrablock origin only. Do not treat a local/address as a value proof.
    internal static int ProducerInputCategory(MethodDefinition m,Instruction sink,int depth)
    {
        var leaders=Leaders(m);var cursor=sink;int budget=ScanLimit;
        while(budget-->0&&!leaders.Contains(cursor)&&cursor.Previous is Instruction p)
        {
            if(!Effects(p,out int pops,out int pushes))return 0;
            if(pushes==1&&depth==0)
            {
                int k=Kind(p);
                return k==0&&p.OpCode.Code is Code.Ldloca or Code.Ldloca_S or Code.Ldarga or Code.Ldarga_S or Code.Ldflda or Code.Ldsflda?10:k;
            }
            depth=depth-pushes+pops;
            if(depth<0||depth>DepthLimit)return 0;
            cursor=p;
        }
        return 0;
    }
}

internal static partial class Program
{
    // 0 other/unclassified; 1 call; 2 object/indirect load; 3 conversion;
    // 4 array load/length; 5 arithmetic/bitwise; 6 comparison;
    // 7 box/unbox/cast/test; 8 token/function pointer; 9 field load;
    // 10 construction; 11 simple literal/argument.
    private static int ProducerFamily(Instruction i)
    {
        string op=i.OpCode.Name;
        if(i.OpCode.Code is Code.Call or Code.Callvirt)return 1;
        if(op=="ldobj"||op.StartsWith("ldind.",StringComparison.Ordinal))return 2;
        if(op.StartsWith("conv.",StringComparison.Ordinal))return 3;
        if(op=="ldlen"||op.StartsWith("ldelem",StringComparison.Ordinal))return 4;
        if(op is "add" or "add.ovf" or "add.ovf.un" or "sub" or "sub.ovf" or "sub.ovf.un" or
            "mul" or "mul.ovf" or "mul.ovf.un" or "div" or "div.un" or "rem" or "rem.un" or "and" or
            "or" or "xor" or "shl" or "shr" or "shr.un" or "neg" or "not")return 5;
        if(op is "ceq" or "cgt" or "cgt.un" or "clt" or "clt.un")return 6;
        if(op is "box" or "unbox" or "unbox.any" or "castclass" or "isinst")return 7;
        if(op is "ldtoken" or "ldftn" or "ldvirtftn")return 8;
        if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld)return 9;
        if(i.OpCode.Code==Code.Newobj)return 10;
        if(ArgumentProducers.ProducerCategory(i) is 1 or 2 or 3 or 4)return 11;
        return 0;
    }
    private sealed class ReturnProducerResult
    {
        internal int[] Admission=new int[3],Kind=new int[10],Family=new int[12],Inputs=new int[11];
        // Operand: not a metadata member/type, unsupported, MemberRef, local definition,
        // verified TypeRef, verified TypeDef. No resolution by similar names.
        internal int[] Operand=new int[6],CallBody=new int[4],CallBodyCounts=new int[9];
        internal int InputSlots;
        internal object Snapshot()=>new {admission=Admission,producer_kind=Kind,opcode_family=Family,
            operand_partition=Operand,input_slots=InputSlots,input_categories=Inputs,
            call_body_outcomes=CallBody,call_body_counts=CallBodyCounts};
    }
    private static ReturnProducerResult ReadReturnProducer(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        var a=new ReturnProducerResult();
        Need(ReadBoundedBody(pe,reader,d).Outcome==2);
        var i=ArgumentProducers.UniqueReturnProducer(d);
        if(i is null){a.Admission[0]++;return a;}
        int n=ArgumentProducers.ProducerInputs(i);
        if(n<0){a.Admission[1]++;return a;}
        a.Admission[2]++;a.InputSlots=n;a.Kind[ArgumentProducers.ProducerCategory(i)]++;
        a.Family[ProducerFamily(i)]++;
        for(int j=0;j<n;j++)a.Inputs[ArgumentProducers.ProducerInputCategory(d,i,j)]++;
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        int operand=0;
        if(i.Operand is TypeReference t)
        {
            operand=1;
            if(BodyOperandBytes(raw,i,t)&&OwnerToken(reader,t,t.MetadataToken.ToInt32()))
                operand=t.MetadataToken.TokenType==TokenType.TypeRef?4:t.MetadataToken.TokenType==TokenType.TypeDef?5:1;
        }
        else if(i.Operand is MemberReference r)
        {
            operand=1;
            if(BodyOperandBytes(raw,i,r))
            {
                int k=RawReferenceKind(reader,r,r is FieldReference);
                if(k>0)operand=k+1;
            }
        }
        a.Operand[operand]++;
        if(i.OpCode.Code is Code.Call or Code.Callvirt)
        {
            if(operand!=3||i.Operand is not MethodDefinition target||!ReferenceEquals(target.Module,d.Module))
                a.CallBody[0]++;
            else
            {
                var q=ReadBoundedBody(pe,reader,target);
                a.CallBody[q.Outcome+1]++;
                a.CallBodyCounts=q.Counts;
            }
        }
        return a;
    }
    private sealed class ReturnProducerCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
        {
            var q=ReadReturnProducer(pe,reader,d).Snapshot();
            if(values.TryGetValue(key,out var old))
                Need(old.Group==group&&System.Text.Json.JsonSerializer.Serialize(old.Result)==System.Text.Json.JsonSerializer.Serialize(q));
            else values.Add(key,(group,q));
            Need(values.Count<=4);
        }
        internal object Snapshot()
        {
            Need(values.Count==2&&values.Values.Count(x=>x.Group==0)==1&&values.Values.Count(x=>x.Group==1)==1);
            return new {groups=values.Values.OrderBy(x=>x.Group).Select(x=>x.Result).ToArray()};
        }
    }
    private static void ReturnProducerSelftest()
    {
        int n=0;
        void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_RETURN_PRODUCER_SELFTEST_FAILED="+n);throw new InvalidOperationException("return_producer_selftest");}}
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ReturnProducerFixture",new Version(1,0)),"ReturnProducerFixture",ModuleKind.Dll);
        var m=asm.MainModule;var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(t);
        MethodDefinition New(string name){var x=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Int32);t.Methods.Add(x);return x;}
        void Emit(MethodDefinition x,params Instruction[] ins){foreach(var i in ins)x.Body.GetILProcessor().Append(i);}
        var callee=New("Callee");callee.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
        Emit(callee,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        void Wrap(MethodDefinition x,params Instruction[] producer)
        {
            x.Body.Variables.Add(new VariableDefinition(m.TypeSystem.Int32));var ld=Instruction.Create(OpCodes.Ldloc_0);
            Emit(x,producer.Concat(new[]{Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld),ld,Instruction.Create(OpCodes.Ret)}).ToArray());
        }
        var call=New("Call");Wrap(call,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Call,callee));
        var add=New("Add");Wrap(add,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Add));
        var conv=New("Convert");Wrap(conv,Instruction.Create(OpCodes.Ldc_I8,1L),Instruction.Create(OpCodes.Conv_I4));
        var direct=New("Direct");Emit(direct,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ret));
        var extScope=new AssemblyNameReference("ExternalSynthetic",new Version(1,0));m.AssemblyReferences.Add(extScope);
        var ext=new TypeReference("Fixtures","External",m,extScope);
        var fn=new MethodReference("F",m.TypeSystem.Int32,ext){HasThis=false};
        var external=New("External");Wrap(external,Instruction.Create(OpCodes.Call,fn));
        var indirect=New("Indirect");indirect.Parameters.Add(new ParameterDefinition(new ByReferenceType(m.TypeSystem.Int32)));
        Wrap(indirect,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldobj,m.TypeSystem.Int32));
        using var stream=new MemoryStream();asm.Write(stream);byte[] data=stream.ToArray();
        using var b=AssemblyDefinition.ReadAssembly(new MemoryStream(data));
        using var pe=new PE.PEReader(new MemoryStream(data));var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=b.MainModule.GetType("Fixtures.Target");
        ReturnProducerResult Read(string name)=>ReadReturnProducer(pe,reader,td.Methods.Single(x=>x.Name==name));
        var q=Read("Call");Check(q.Admission[2]==1&&q.Kind[6]==1&&q.Family[1]==1);
        Check(q.Operand[3]==1&&q.CallBody[3]==1&&q.CallBodyCounts[4]==1);
        Check(q.InputSlots==1&&q.Inputs[2]==1);
        q=Read("Add");Check(q.Kind[9]==1&&q.Family[5]==1&&q.InputSlots==2&&q.Inputs[2]==2);
        Check(q.Operand[0]==1&&q.CallBody.Sum()==0);
        q=Read("Convert");Check(q.Family[3]==1&&q.InputSlots==1&&q.Inputs[2]==1);
        Check(Read("Direct").Admission[0]==1);
        q=Read("External");Check(q.Operand[2]==1&&q.CallBody[0]==1&&q.InputSlots==0);
        q=Read("Indirect");Check(q.Family[2]==1&&q.InputSlots==1&&q.Inputs[4]==1);
        Check(q.Operand[4]==1||q.Operand[1]==1);
        Console.WriteLine("GT_MANAGED_LIGHT_RETURN_PRODUCER_SELFTEST_PASS="+n);
    }
}
