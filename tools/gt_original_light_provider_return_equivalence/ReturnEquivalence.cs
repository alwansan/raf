// Exact private expression reconstruction and isolated numerical cross-check.
// Never load or invoke original managed assemblies. Synthetic inputs only.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using PE=System.Reflection.PortableExecutable;

internal static partial class Program
{
    private sealed record EqNode(int Kind,int Slot,int Token,EqNode? Left=null,EqNode? Right=null);
    private sealed class ReturnEquivalenceResult
    {
        // Root: unknown, scalar, constructor. Call: raw unsupported, MemberRef,
        // exact local MethodDef (body outcomes are independent).
        internal int[] Root=new int[3],Call=new int[3],CallBody=new int[3],CallBodyCounts=new int[9];
        internal int[] CallInputKinds=new int[11],CallReturnTypes=new int[5];
        // Expression eligibility: unknown, typed shape unsupported, independently
        // reconstructed equivalent stack expression, different/unsupported stack.
        internal int[] Trees=new int[4];
        internal int CallInputSlots,ShapeNodes,StackInstructions,OutputMappings,SyntheticCases,SyntheticPass;
        internal object Snapshot()=>new {root_partition=Root,call_leaf_partition=Call,call_body_outcomes=CallBody,
            call_body_counts=CallBodyCounts,call_input_slots=CallInputSlots,call_input_kinds=CallInputKinds,
            call_return_types=CallReturnTypes,expression_outcomes=Trees,shape_nodes=ShapeNodes,
            stack_instructions=StackInstructions,output_mappings=OutputMappings,
            synthetic_cases=SyntheticCases,synthetic_pass=SyntheticPass};
    }
    private static int EqType(TypeReference t)=>t.MetadataType switch
    {
        MetadataType.Single=>1,MetadataType.Double=>2,
        MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Int64 or MetadataType.UInt64=>3,
        MetadataType.Void=>0,_=>4
    };
    private static TypeReference? EqArgType(MethodDefinition m,int slot)
    {
        if(slot<0)return null;
        if(m.HasThis&&slot==0)return m.DeclaringType;
        int n=slot-(m.HasThis?1:0);
        return n>=0&&n<m.Parameters.Count?m.Parameters[n].ParameterType:null;
    }
    private static int EqOp(Instruction i)=>i.OpCode.Code switch {Code.Add=>3,Code.Sub=>4,Code.Mul=>5,_=>0};
    private static EqNode? EqAtom(MethodDefinition m,SRM.MetadataReader reader,byte[] raw,Instruction i)
    {
        int slot=ArgumentProducers.PhysicalArgument(m,i);
        if(slot>=0&&EqArgType(m,slot)?.MetadataType==MetadataType.Single)return new(1,slot,0);
        if(i.OpCode.Code!=Code.Ldfld||i.Operand is not FieldDefinition f||f.IsStatic||
           f.FieldType.MetadataType!=MetadataType.Single||!ReferenceEquals(f.Module,m.Module)||
           !BodyOperandBytes(raw,i,f)||RawReferenceKind(reader,f,true)!=2)return null;
        var receiver=ArgumentProducers.DirectInput(m,i,0);
        slot=ArgumentProducers.PhysicalArgument(m,receiver);
        var ty=EqArgType(m,slot);
        if(ty is ByReferenceType b)ty=b.ElementType;
        if(ty is null||TypeKey(ty)!=TypeKey(f.DeclaringType))return null;
        return new(2,slot,f.MetadataToken.ToInt32());
    }
    private static EqNode? EqTree(MethodDefinition m,SRM.MetadataReader reader,byte[] raw,
        Instruction? i,HashSet<Instruction> used,ref int budget,int depth=0)
    {
        if(i is null||depth>24||budget--<=0)return null;
        used.Add(i);
        int op=EqOp(i);
        if(op>0)
        {
            var l=EqTree(m,reader,raw,ArgumentProducers.DirectInput(m,i,1),used,ref budget,depth+1);
            var r=EqTree(m,reader,raw,ArgumentProducers.DirectInput(m,i,0),used,ref budget,depth+1);
            return l is null||r is null?null:new(op,0,0,l,r);
        }
        var a=EqAtom(m,reader,raw,i);
        if(a?.Kind==2)
        {
            var receiver=ArgumentProducers.DirectInput(m,i,0);
            if(receiver is null)return null;
            used.Add(receiver);
        }
        return a;
    }
    // Independent forward stack parser: no backward input tracing or tree helper.
    private static EqNode[]? EqStack(MethodDefinition m,SRM.MetadataReader reader,byte[] raw,
        Instruction first,Instruction stop,int n,out int instructions)
    {
        instructions=0;var stack=new Stack<EqNode>();
        for(Instruction? i=first;i is not null&&i!=stop;i=i.Next)
        {
            if(++instructions>256)return null;
            int slot=ArgumentProducers.PhysicalArgument(m,i);
            if(slot>=0)
            {
                var ty=EqArgType(m,slot);
                stack.Push(new(ty?.MetadataType==MetadataType.Single?1:6,slot,0));continue;
            }
            if(i.OpCode.Code==Code.Ldfld&&i.Operand is FieldDefinition f&&stack.Count>=1)
            {
                var a=stack.Pop();var ty=EqArgType(m,a.Slot);
                if(ty is ByReferenceType b)ty=b.ElementType;
                if(a.Kind!=6||ty is null||TypeKey(ty)!=TypeKey(f.DeclaringType)||f.IsStatic||
                    f.FieldType.MetadataType!=MetadataType.Single||!ReferenceEquals(f.Module,m.Module)||
                    !BodyOperandBytes(raw,i,f)||RawReferenceKind(reader,f,true)!=2)return null;
                stack.Push(new(2,a.Slot,f.MetadataToken.ToInt32()));continue;
            }
            int op=EqOp(i);
            if(op==0||stack.Count<2)return null;
            var right=stack.Pop();var left=stack.Pop();
            if(left.Kind==6||right.Kind==6)return null;
            stack.Push(new(op,0,0,left,right));
        }
        return stack.Count==n?stack.Reverse().ToArray():null;
    }
    // Independent forward numerical evaluation of the admitted opcode stream.
    // No original assembly is loaded or executed; no reflective method calls.
    private static float[]? EqNumeric(MethodDefinition m,Instruction first,Instruction stop,int n,Dictionary<(int,int),float> v)
    {
        var stack=new Stack<(bool Scalar,int Slot,float Value)>();int count=0;
        for(Instruction? i=first;i is not null&&i!=stop;i=i.Next)
        {
            if(++count>256)return null;
            int slot=ArgumentProducers.PhysicalArgument(m,i);
            if(slot>=0)
            {
                if(EqArgType(m,slot)?.MetadataType==MetadataType.Single)
                {
                    if(!v.TryGetValue((slot,0),out float f))return null;
                    stack.Push((true,0,f));
                }
                else stack.Push((false,slot,0));
                continue;
            }
            if(i.OpCode.Code==Code.Ldfld&&i.Operand is FieldDefinition field&&stack.Count>=1)
            {
                var recv=stack.Pop();
                if(recv.Scalar||!v.TryGetValue((recv.Slot,field.MetadataToken.ToInt32()),out float f))return null;
                stack.Push((true,0,f));continue;
            }
            if(stack.Count<2)return null;
            var r=stack.Pop();var l=stack.Pop();
            if(!r.Scalar||!l.Scalar)return null;
            float result;
            switch(i.OpCode.Code)
            {
                case Code.Add:result=l.Value+r.Value;break;
                case Code.Sub:result=l.Value-r.Value;break;
                case Code.Mul:result=l.Value*r.Value;break;
                default:return null;
            }
            stack.Push((true,0,result));
        }
        return stack.Count==n&&stack.All(x=>x.Scalar)?stack.Reverse().Select(x=>x.Value).ToArray():null;
    }
    private static float EqEval(EqNode n,Dictionary<(int,int),float> v)
        =>n.Kind is 1 or 2?v[(n.Slot,n.Token)]:n.Kind switch
        {
            3=>EqEval(n.Left!,v)+EqEval(n.Right!,v),4=>EqEval(n.Left!,v)-EqEval(n.Right!,v),
            5=>EqEval(n.Left!,v)*EqEval(n.Right!,v),_=>throw new InvalidOperationException("expression_kind")
        };
    private static IEnumerable<(int,int)> EqLeaves(EqNode n)
    {
        if(n.Kind is 1 or 2){yield return(n.Slot,n.Token);yield break;}
        foreach(var k in EqLeaves(n.Left!))yield return k;
        foreach(var k in EqLeaves(n.Right!))yield return k;
    }
    private static ReturnEquivalenceResult ReadReturnEquivalence(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        Need(ReadBoundedBody(pe,reader,d).Outcome==2);
        var a=new ReturnEquivalenceResult();var root=ArgumentProducers.UniqueReturnProducer(d);
        if(root is null){a.Root[0]++;return a;}
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        if(root.OpCode.Code!=Code.Newobj)
        {
            a.Root[1]++;
            var visited=new HashSet<Instruction>();int budget=256;
            void Visit(Instruction? i,int depth)
            {
                if(i is null||depth>24||budget--<=0||!visited.Add(i))return;
                if(i.OpCode.Code is Code.Call or Code.Callvirt)
                {
                    int k=i.Operand is MethodReference mr&&BodyOperandBytes(raw,i,mr)?RawReferenceKind(reader,mr,false):0;
                    a.Call[k]++;
                    if(i.Operand is MethodReference r)a.CallReturnTypes[EqType(r.ReturnType)]++;
                    else a.CallReturnTypes[0]++;
                    int inputCount=ArgumentProducers.CallInputs(i);
                    if(inputCount>=0&&inputCount<=32)
                    {
                        a.CallInputSlots+=inputCount;
                        for(int j=0;j<inputCount;j++)a.CallInputKinds[ArgumentProducers.ProducerInputCategory(d,i,j)]++;
                    }
                    if(k==2&&i.Operand is MethodDefinition def&&ReferenceEquals(def.Module,d.Module))
                    {
                        var b=ReadBoundedBody(pe,reader,def);a.CallBody[b.Outcome]++;
                        for(int j=0;j<9;j++)a.CallBodyCounts[j]+=b.Counts[j];
                    }
                    return;
                }
                if(EqOp(i)>0)
                    for(int j=0;j<2;j++)Visit(ArgumentProducers.DirectInput(d,i,j),depth+1);
            }
            Visit(root,0);a.Trees[0]++;
            return a;
        }
        a.Root[2]++;
        int n=ArgumentProducers.ProducerInputs(root);
        if(n!=4||root.Operand is not MethodDefinition ctor||!ReferenceEquals(ctor.Module,d.Module)||
            !ctor.IsConstructor||ctor.IsStatic||!ctor.HasThis||ctor.Parameters.Count!=n||
            ctor.Parameters.Any(p=>p.ParameterType.MetadataType!=MetadataType.Single)||
            TypeKey(d.ReturnType)!=TypeKey(ctor.DeclaringType)||
            !BodyOperandBytes(raw,root,ctor)||RawReferenceKind(reader,ctor,false)!=2||
            ReadBoundedBody(pe,reader,ctor).Outcome!=2)
        {a.Trees[1]++;return a;}
        byte[] cr=SRM.PEReaderExtensions.GetMethodBody(pe,ctor.RVA).GetILBytes()!;
        var output=new Dictionary<int,int>();
        foreach(var i in ctor.Body.Instructions.Where(i=>i.OpCode.Code==Code.Stfld))
        {
            if(i.Operand is not FieldDefinition f||f.IsStatic||f.FieldType.MetadataType!=MetadataType.Single||
                !ReferenceEquals(f.Module,d.Module)||!ReferenceEquals(f.DeclaringType,ctor.DeclaringType)||
                !BodyOperandBytes(cr,i,f)||RawReferenceKind(reader,f,true)!=2||
                ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,1))!=0)
            {a.Trees[1]++;return a;}
            int slot=ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,0));
            if(slot<1||slot>n||!output.TryAdd(slot,f.MetadataToken.ToInt32()))
            {a.Trees[1]++;return a;}
        }
        if(output.Count!=n||output.Values.Distinct().Count()!=n){a.Trees[1]++;return a;}
        a.OutputMappings=output.Count;
        var used=new HashSet<Instruction>();int remaining=256;var trees=new List<EqNode>();
        for(int j=n-1;j>=0;j--)
        {
            var t=EqTree(d,reader,raw,ArgumentProducers.DirectInput(d,root,j),used,ref remaining);
            if(t is null){a.Trees[1]++;return a;}trees.Add(t);
        }
        a.ShapeNodes=256-remaining;
        var first=used.OrderBy(i=>i.Offset).First();
        var forward=EqStack(d,reader,raw,first,root,n,out int count);a.StackInstructions=count;
        if(forward is null||!trees.SequenceEqual(forward)){a.Trees[3]++;return a;}
        a.Trees[2]++;
        var keys=trees.SelectMany(EqLeaves).Distinct().OrderBy(k=>k.Item1).ThenBy(k=>k.Item2).ToArray();
        // Independent expression evaluation on small exactly representable finite
        // samples. No original values or code are executed or exported.
        for(int c=0;c<64;c++)
        {
            var input=new Dictionary<(int,int),float>();
            for(int j=0;j<keys.Length;j++)input[keys[j]]=((c*17+j*13)%31-15)*0.25f;
            a.SyntheticCases++;
            var numeric=EqNumeric(d,first,root,n,input);
            bool pass=numeric is not null;
            if(numeric is not null)for(int j=0;j<n;j++)
                if(BitConverter.SingleToInt32Bits(EqEval(trees[j],input))!=
                   BitConverter.SingleToInt32Bits(numeric[j]))pass=false;
            if(pass)a.SyntheticPass++;
        }
        return a;
    }
    private sealed class ReturnEquivalenceCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
        {
            var q=ReadReturnEquivalence(pe,reader,d).Snapshot();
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
    private static void ReturnEquivalenceSelftest()
    {
        int n=0;
        void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_RETURN_EQUIVALENCE_SELFTEST_FAILED="+n);throw new InvalidOperationException("return_equivalence_selftest");}}
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ReturnEqFixture",new Version(1,0)),"ReturnEqFixture",ModuleKind.Dll);
        var m=asm.MainModule;var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(t);
        var fs=Enumerable.Range(0,4).Select(j=>new FieldDefinition("F"+j,FieldAttributes.Public,m.TypeSystem.Single)).ToArray();
        foreach(var f in fs)t.Fields.Add(f);
        var ctor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,m.TypeSystem.Void);
        t.Methods.Add(ctor);
        for(int j=0;j<4;j++)ctor.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));
        void Emit(MethodDefinition x,params Instruction[] ins){foreach(var i in ins)x.Body.GetILProcessor().Append(i);}
        for(int j=0;j<4;j++)Emit(ctor,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg,ctor.Parameters[j]),Instruction.Create(OpCodes.Stfld,fs[j]));
        Emit(ctor,Instruction.Create(OpCodes.Ret));
        MethodDefinition New(string name,TypeReference rt){var x=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,rt);t.Methods.Add(x);return x;}
        void Wrap(MethodDefinition x,params Instruction[] prefix)
        {
            x.Body.Variables.Add(new VariableDefinition(x.ReturnType));var ld=Instruction.Create(OpCodes.Ldloc_0);
            Emit(x,prefix.Concat(new[]{Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld),ld,Instruction.Create(OpCodes.Ret)}).ToArray());
        }
        var a=New("Build",t);a.Parameters.Add(new ParameterDefinition(t));a.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));
        var ins=new List<Instruction>();
        foreach(var f in fs)ins.AddRange(new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,f),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Add)});
        ins.Add(Instruction.Create(OpCodes.Newobj,ctor));Wrap(a,ins.ToArray());
        var callee=New("Callee",m.TypeSystem.Single);callee.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));
        Emit(callee,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        var b=New("Scalar",m.TypeSystem.Single);b.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));
        Wrap(b,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,callee),Instruction.Create(OpCodes.Add));
        var c=New("Direct",m.TypeSystem.Int32);Emit(c,Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ret));
        using var stream=new MemoryStream();asm.Write(stream);byte[] data=stream.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(data));
        using var pe=new PE.PEReader(new MemoryStream(data));var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=parsed.MainModule.GetType("Fixtures.Target");
        ReturnEquivalenceResult Read(string name)=>ReadReturnEquivalence(pe,reader,td.Methods.Single(x=>x.Name==name));
        var q=Read("Build");
        Check(q.Root[2]==1&&q.Trees[2]==1);
        Check(q.OutputMappings==4&&q.ShapeNodes==12&&q.StackInstructions==16);
        Check(q.SyntheticCases==64&&q.SyntheticPass==64);
        q=Read("Scalar");Check(q.Root[1]==1&&q.Call[2]==1&&q.CallBody[2]==1);
        Check(q.CallInputSlots==1&&q.CallInputKinds[4]==1&&q.CallReturnTypes[1]==1);
        Check(q.CallBodyCounts[1]==2&&q.CallBodyCounts[4]==1&&q.SyntheticCases==0);
        Check(Read("Direct").Root[0]==1);
        Console.WriteLine("GT_MANAGED_LIGHT_RETURN_EQUIVALENCE_SELFTEST_PASS="+n);
    }
}
