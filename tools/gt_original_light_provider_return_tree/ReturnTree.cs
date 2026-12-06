// Bounded exact return-expression shape and input-field provenance.
// No original identifiers, constants, raw IL or execution. Unknowns remain explicit.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using PE=System.Reflection.PortableExecutable;

internal static partial class ArgumentProducers
{
    internal static int PhysicalAddressArgument(MethodDefinition m,Instruction? i)
    {
        if(i is null||i.OpCode.Code is not (Code.Ldarga or Code.Ldarga_S))return -1;
        if(i.Operand is not ParameterDefinition p||p.Index<0||p.Index>=m.Parameters.Count||
            !ReferenceEquals(p,m.Parameters[p.Index]))return -1;
        return p.Index+(m.HasThis?1:0);
    }
}
internal static partial class Program
{
    private const int TreeNodeLimit=256,TreeDepthLimit=24;
    private sealed class ReturnTreeResult
    {
        // Root kind: unresolved, arithmetic, constructor. A tree is an ordered
        // structural expression, not a proof of numerical equivalence or runtime.
        internal int[] Roots=new int[3],Operators=new int[10],Leaves=new int[9],Receiver=new int[6];
        // Leaf categories: unknown, direct argument, literal, exact local field,
        // other field, call, local, address/indirect, other.
        // Instance receiver categories: unknown, direct argument, argument address,
        // local address, field address, other. Static fields do not have receivers.
        internal int[] FieldForm=new int[3]; // instance read, static read, address
        internal int[] InputTrees=new int[3]; // unresolved, complete, retained unknown
        internal int[] InputWidths=new int[3]; // logical input count, traced nodes, deepest path
        internal int FieldRefs,DistinctFields,DistinctArgumentSlots,DistinctArgumentFieldPairs;
        internal int OutputFieldMappings,DistinctOutputFields,ConstructorInputMappings;
        internal object Snapshot()=>new {root_partition=Roots,arithmetic_nodes=Operators,
            leaf_partition=Leaves,field_receiver_partition=Receiver,field_forms=FieldForm,
            input_tree_outcomes=InputTrees,input_widths=InputWidths,exact_field_references=FieldRefs,
            distinct_field_definitions=DistinctFields,distinct_argument_slots=DistinctArgumentSlots,
            distinct_argument_field_pairs=DistinctArgumentFieldPairs,output_field_mappings=OutputFieldMappings,
            distinct_output_fields=DistinctOutputFields,constructor_input_mappings=ConstructorInputMappings};
    }
    private sealed class TreeWalk
    {
        internal readonly ReturnTreeResult Result=new();
        private readonly MethodDefinition method;
        private readonly SRM.MetadataReader reader;
        private readonly byte[] raw;
        private readonly HashSet<int> fields=new(),args=new();
        private readonly HashSet<(int,int)> argumentFields=new();
        private int nodes;
        internal TreeWalk(MethodDefinition m,SRM.MetadataReader r,byte[] bytes)
        {method=m;reader=r;raw=bytes;}
        private bool Leaf(int k){Result.Leaves[k]++;return k is 1 or 2 or 3;}
        private bool ExactField(Instruction i,out FieldDefinition? f)
        {
            f=i.Operand as FieldDefinition;
            return f is not null&&ReferenceEquals(f.Module,method.Module)&&
                   BodyOperandBytes(raw,i,f)&&RawReferenceKind(reader,f,true)==2;
        }
        private bool Field(Instruction i)
        {
            if(!ExactField(i,out var f))return Leaf(4);
            bool stat=i.OpCode.Code==Code.Ldsfld;
            if(f!.IsStatic!=stat)return Leaf(4);
            Result.FieldRefs++;fields.Add(f.MetadataToken.ToInt32());
            Result.FieldForm[stat?1:0]++;
            if(stat)return Leaf(3);
            var recv=ArgumentProducers.DirectInput(method,i,0);
            int slot=ArgumentProducers.PhysicalArgument(method,recv);
            int address=ArgumentProducers.PhysicalAddressArgument(method,recv);
            int k=slot>=0?1:address>=0?2:recv is null?0:
                recv.OpCode.Code is Code.Ldloca or Code.Ldloca_S?3:
                recv.OpCode.Code is Code.Ldflda or Code.Ldsflda?4:5;
            Result.Receiver[k]++;
            int arg=slot>=0?slot:address;
            if(arg>=0){args.Add(arg);argumentFields.Add((arg,f.MetadataToken.ToInt32()));}
            // A local or nested field address is not an admitted argument-field
            // path. Preserve the exact field reference while keeping tree unknown.
            Result.Leaves[3]++;
            return arg>=0;
        }
        internal bool Walk(Instruction? i,int depth)
        {
            if(i is null||depth>TreeDepthLimit||nodes>=TreeNodeLimit)return Leaf(0);
            nodes++;Result.InputWidths[2]=Math.Max(Result.InputWidths[2],depth);
            int op=Arithmetic(i);
            if(op>0)
            {
                int n=ArgumentProducers.ProducerInputs(i);
                if(n is not (1 or 2))return Leaf(0);
                Result.Operators[op]++;
                bool ok=true;
                for(int j=n-1;j>=0;j--)
                {
                    var p=ArgumentProducers.DirectInput(method,i,j);
                    if(p is null||p.Offset>=i.Offset){Leaf(0);ok=false;}
                    else if(!Walk(p,depth+1))ok=false;
                }
                return ok;
            }
            int arg=ArgumentProducers.PhysicalArgument(method,i);
            if(arg>=0){args.Add(arg);return Leaf(1);}
            int kind=ArgumentProducers.ProducerCategory(i);
            if(kind is 1 or 2 or 3)return Leaf(2);
            if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld)return Field(i);
            if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda)
            {
                if(ExactField(i,out var f)){Result.FieldRefs++;fields.Add(f!.MetadataToken.ToInt32());Result.FieldForm[2]++;}
                return Leaf(7);
            }
            if(kind is 6 or 7)return Leaf(5);
            if(kind==8)return Leaf(6);
            if(kind==0||ProducerFamily(i)==2)return Leaf(7);
            return Leaf(8);
        }
        internal void Complete()
        {
            Result.InputWidths[1]=nodes;Result.DistinctFields=fields.Count;
            Result.DistinctArgumentSlots=args.Count;Result.DistinctArgumentFieldPairs=argumentFields.Count;
            Need(Result.FieldForm.Sum()==Result.FieldRefs&&Result.Receiver.Sum()==Result.FieldForm[0]&&
                Result.DistinctFields<=Result.FieldRefs&&Result.DistinctArgumentFieldPairs<=Result.FieldForm[0]);
        }
    }
    private static ReturnTreeResult ReadReturnTree(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        Need(ReadBoundedBody(pe,reader,d).Outcome==2);
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        var walk=new TreeWalk(d,reader,raw);var a=walk.Result;
        var root=ArgumentProducers.UniqueReturnProducer(d);
        if(root is null){a.Roots[0]++;return a;}
        if(Arithmetic(root)>0)
        {
            a.Roots[1]++;a.InputWidths[0]=1;
            a.InputTrees[walk.Walk(root,0)?1:2]++;
        }
        else if(root.OpCode.Code==Code.Newobj)
        {
            a.Roots[2]++;
            int n=ArgumentProducers.ProducerInputs(root);
            if(n<0||n>32){a.InputTrees[0]++;return a;}
            a.InputWidths[0]=n;
            for(int j=n-1;j>=0;j--)
            {
                var p=ArgumentProducers.DirectInput(d,root,j);
                a.InputTrees[p is null?0:walk.Walk(p,0)?1:2]++;
            }
            // Independently tie each logical constructor input position to its
            // original field definition, without exposing the private mapping.
            if(root.Operand is MethodDefinition ctor&&ReferenceEquals(ctor.Module,d.Module)&&
                ctor.IsConstructor&&!ctor.IsStatic&&ctor.HasThis&&ctor.ReturnType.MetadataType==MetadataType.Void&&
                ctor.Parameters.Count==n&&BodyOperandBytes(raw,root,ctor)&&RawReferenceKind(reader,ctor,false)==2&&
                ReadBoundedBody(pe,reader,ctor).Outcome==2)
            {
                byte[] cr=SRM.PEReaderExtensions.GetMethodBody(pe,ctor.RVA).GetILBytes()!;
                var output=new HashSet<int>();var slots=new HashSet<int>();
                foreach(var i in ctor.Body.Instructions.Where(i=>i.OpCode.Code==Code.Stfld))
                {
                    if(i.Operand is not FieldDefinition f||f.IsStatic||!ReferenceEquals(f.Module,d.Module)||
                       !ReferenceEquals(f.DeclaringType,ctor.DeclaringType)||!BodyOperandBytes(cr,i,f)||RawReferenceKind(reader,f,true)!=2)continue;
                    if(ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,1))!=0)continue;
                    int slot=ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,0));
                    if(slot<=0||slot>n)continue;
                    a.OutputFieldMappings++;output.Add(f.MetadataToken.ToInt32());slots.Add(slot);
                }
                a.DistinctOutputFields=output.Count;a.ConstructorInputMappings=slots.Count;
            }
        }
        else a.Roots[0]++;
        walk.Complete();
        Need(a.InputTrees.Sum()==a.InputWidths[0]&&a.ConstructorInputMappings<=a.InputWidths[0]&&
             a.DistinctOutputFields<=a.OutputFieldMappings);
        return a;
    }
    private sealed class ReturnTreeCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
        {
            var q=ReadReturnTree(pe,reader,d).Snapshot();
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
    private static void ReturnTreeSelftest()
    {
        int n=0;
        void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_RETURN_TREE_SELFTEST_FAILED="+n);throw new InvalidOperationException("return_tree_selftest");}}
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ReturnTreeFixture",new Version(1,0)),"ReturnTreeFixture",ModuleKind.Dll);
        var m=asm.MainModule;var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(t);
        var f=new FieldDefinition("X",FieldAttributes.Public,m.TypeSystem.Int32);t.Fields.Add(f);
        var g=new FieldDefinition("Y",FieldAttributes.Public,m.TypeSystem.Int32);t.Fields.Add(g);
        var sf=new FieldDefinition("S",FieldAttributes.Public|FieldAttributes.Static,m.TypeSystem.Int32);t.Fields.Add(sf);
        void Emit(MethodDefinition x,params Instruction[] ins){foreach(var i in ins)x.Body.GetILProcessor().Append(i);}
        var ctor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,m.TypeSystem.Void);
        t.Methods.Add(ctor);ctor.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));ctor.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
        Emit(ctor,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Stfld,f),
            Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Stfld,g),Instruction.Create(OpCodes.Ret));
        MethodDefinition New(string name,TypeReference rt){var x=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,rt);t.Methods.Add(x);return x;}
        void Wrap(MethodDefinition x,params Instruction[] prefix)
        {
            x.Body.Variables.Add(new VariableDefinition(x.ReturnType));var ld=Instruction.Create(OpCodes.Ldloc_0);
            Emit(x,prefix.Concat(new[]{Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld),ld,Instruction.Create(OpCodes.Ret)}).ToArray());
        }
        var a=New("Arithmetic",m.TypeSystem.Int32);a.Parameters.Add(new ParameterDefinition(t));
        Wrap(a,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,f),
            Instruction.Create(OpCodes.Ldsfld,sf),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Add));
        var b=New("Build",t);b.Parameters.Add(new ParameterDefinition(t));
        Wrap(b,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,f),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Add),
            Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,g),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Add),Instruction.Create(OpCodes.Newobj,ctor));
        var c=New("Unknown",m.TypeSystem.Int32);c.Body.Variables.Add(new VariableDefinition(t));
        Wrap(c,Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ldfld,f),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Add));
        var extScope=new AssemblyNameReference("ExternalSynthetic",new Version(1,0));m.AssemblyReferences.Add(extScope);
        var et=new TypeReference("Fixtures","External",m,extScope);var ef=new FieldReference("E",m.TypeSystem.Int32,et);
        var d=New("External",m.TypeSystem.Int32);d.Parameters.Add(new ParameterDefinition(et));
        Wrap(d,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,ef),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Add));
        var e=New("Direct",m.TypeSystem.Int32);Emit(e,Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ret));
        using var stream=new MemoryStream();asm.Write(stream);byte[] data=stream.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(data));
        using var pe=new PE.PEReader(new MemoryStream(data));var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=parsed.MainModule.GetType("Fixtures.Target");
        ReturnTreeResult Read(string name)=>ReadReturnTree(pe,reader,td.Methods.Single(x=>x.Name==name));
        var q=Read("Arithmetic");
        Check(q.Roots[1]==1&&q.InputTrees[1]==1&&q.Operators[1]==1&&q.Operators[3]==1);
        Check(q.FieldRefs==2&&q.DistinctFields==2&&q.FieldForm.SequenceEqual(new[]{1,1,0}));
        Check(q.Receiver[1]==1&&q.DistinctArgumentFieldPairs==1&&q.DistinctArgumentSlots==1);
        Check(q.Leaves[3]==2&&q.Leaves[2]==1);
        q=Read("Build");
        Check(q.Roots[2]==1&&q.InputTrees[1]==2&&q.Operators[1]==2);
        Check(q.OutputFieldMappings==2&&q.DistinctOutputFields==2&&q.ConstructorInputMappings==2);
        Check(q.DistinctArgumentFieldPairs==2&&q.DistinctArgumentSlots==1);
        q=Read("Unknown");Check(q.InputTrees[2]==1&&q.FieldRefs==1&&q.Receiver[5]==1);
        q=Read("External");Check(q.InputTrees[2]==1&&q.Leaves[4]==1&&q.FieldRefs==0);
        Check(Read("Direct").Roots[0]==1);
        Console.WriteLine("GT_MANAGED_LIGHT_RETURN_TREE_SELFTEST_PASS="+n);
    }
}
