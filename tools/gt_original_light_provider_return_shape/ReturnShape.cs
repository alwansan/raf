// Bound the two authenticated return expressions, including newobj body.
// Aggregate shapes only; no original symbols, operands, constants, offsets or execution.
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
    internal static Instruction? DirectInput(MethodDefinition m,Instruction sink,int depth)
    {
        var leaders=Leaders(m);var cursor=sink;int budget=ScanLimit;
        while(budget-->0&&!leaders.Contains(cursor)&&cursor.Previous is Instruction p)
        {
            if(p.OpCode.Code==Code.Dup||!Effects(p,out int pops,out int pushes))return null;
            if(pushes==1&&depth==0)return p;
            depth=depth-pushes+pops;
            if(depth<0||depth>DepthLimit)return null;
            cursor=p;
        }
        return null;
    }
    // Physical IL argument slot, including receiver. Not a runtime value.
    internal static int PhysicalArgument(MethodDefinition m,Instruction? i)
    {
        if(i is null)return -1;
        int k=i.OpCode.Code switch {
            Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
            Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p&&p.Index>=0&&
                p.Index<m.Parameters.Count&&ReferenceEquals(p,m.Parameters[p.Index])=>p.Index+(m.HasThis?1:0),
            _=>-1
        };
        return k>=0&&k<m.Parameters.Count+(m.HasThis?1:0)?k:-1;
    }
}
internal static partial class Program
{
    // Arithmetic subfamily: not arithmetic, add, subtract, multiply, divide,
    // remainder, and/or/xor, shift, neg/not, other. No literal values.
    private static int Arithmetic(Instruction i)=>i.OpCode.Name switch {
        "add" or "add.ovf" or "add.ovf.un"=>1,
        "sub" or "sub.ovf" or "sub.ovf.un"=>2,
        "mul" or "mul.ovf" or "mul.ovf.un"=>3,
        "div" or "div.un"=>4,"rem" or "rem.un"=>5,
        "and" or "or" or "xor"=>6,"shl" or "shr" or "shr.un"=>7,
        "neg" or "not"=>8,_=>ProducerFamily(i)==5?9:0
    };
    private sealed class ReturnShapeResult
    {
        internal int[] Root=new int[4],RootArithmetic=new int[10],InputFamilies=new int[12],InputArithmetic=new int[10],InputKinds=new int[11];
        // Constructor outcomes: non-constructor, unadmitted reference/shape,
        // unsupported body, no managed body, bounded exact managed body.
        internal int[] Constructor=new int[5],BodyCounts=new int[9];
        // stfld outcome: unadmitted field, receiver not direct this, nonparameter
        // value, exact this/parameter pair. No claim that all fields initialized.
        internal int[] Stores=new int[4];
        internal int Parameters,InputSlots,DistinctParameterSlots,DistinctFieldDefinitions,RepeatedFieldStores;
        internal object Snapshot()=>new {root_partition=Root,root_arithmetic=RootArithmetic,
            input_families=InputFamilies,input_arithmetic=InputArithmetic,input_kinds=InputKinds,input_slots=InputSlots,
            constructor_outcomes=Constructor,constructor_parameters=Parameters,constructor_body_counts=BodyCounts,
            constructor_instance_store_partition=Stores,distinct_parameter_slots=DistinctParameterSlots,
            distinct_field_definitions=DistinctFieldDefinitions,repeated_admitted_field_stores=RepeatedFieldStores};
    }
    private static ReturnShapeResult ReadReturnShape(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        var a=new ReturnShapeResult();
        Need(ReadBoundedBody(pe,reader,d).Outcome==2);
        var root=ArgumentProducers.UniqueReturnProducer(d);
        if(root is null){a.Root[0]++;return a;}
        int n=ArgumentProducers.ProducerInputs(root);
        if(n<0){a.Root[0]++;return a;}
        int family=ProducerFamily(root);
        a.Root[family==5?1:family==10?2:3]++;a.RootArithmetic[Arithmetic(root)]++;
        a.InputSlots=n;
        for(int j=0;j<n;j++)
        {
            var i=ArgumentProducers.DirectInput(d,root,j);
            a.InputFamilies[i is null?0:ProducerFamily(i)]++;
            a.InputArithmetic[i is null?0:Arithmetic(i)]++;
            a.InputKinds[ArgumentProducers.ProducerInputCategory(d,root,j)]++;
        }
        if(root.OpCode.Code!=Code.Newobj){a.Constructor[0]++;return a;}
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        if(root.Operand is not MethodDefinition ctor||!ReferenceEquals(ctor.Module,d.Module)||
           !ctor.IsConstructor||ctor.IsStatic||!ctor.HasThis||ctor.ReturnType.MetadataType!=MetadataType.Void||
           ctor.Parameters.Count!=n||!BodyOperandBytes(raw,root,ctor)||RawReferenceKind(reader,ctor,false)!=2)
        {a.Constructor[1]++;return a;}
        a.Parameters=ctor.Parameters.Count;
        var body=ReadBoundedBody(pe,reader,ctor);
        a.Constructor[body.Outcome+2]++;
        if(body.Outcome!=2)return a;
        a.BodyCounts=body.Counts;
        byte[] cr=SRM.PEReaderExtensions.GetMethodBody(pe,ctor.RVA).GetILBytes()!;
        var fields=new HashSet<int>();var slots=new HashSet<int>();
        foreach(var i in ctor.Body.Instructions.Where(i=>i.OpCode.Code==Code.Stfld))
        {
            if(i.Operand is not FieldDefinition f||f.IsStatic||!ReferenceEquals(f.Module,d.Module)||
               !ReferenceEquals(f.DeclaringType,ctor.DeclaringType)||!BodyOperandBytes(cr,i,f)||RawReferenceKind(reader,f,true)!=2)
            {a.Stores[0]++;continue;}
            int receiver=ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,1));
            if(receiver!=0){a.Stores[1]++;continue;}
            int value=ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,0));
            if(value<=0){a.Stores[2]++;continue;}
            a.Stores[3]++;slots.Add(value);
            if(!fields.Add(f.MetadataToken.ToInt32()))a.RepeatedFieldStores++;
        }
        a.DistinctParameterSlots=slots.Count;a.DistinctFieldDefinitions=fields.Count;
        Need(a.Stores.Sum()<=body.Counts[6]&&a.DistinctParameterSlots<=a.Parameters&&
            a.DistinctFieldDefinitions+a.RepeatedFieldStores==a.Stores[3]);
        return a;
    }
    private sealed class ReturnShapeCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
        {
            var q=ReadReturnShape(pe,reader,d).Snapshot();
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
    private static void ReturnShapeSelftest()
    {
        int n=0;
        void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_RETURN_SHAPE_SELFTEST_FAILED="+n);throw new InvalidOperationException("return_shape_selftest");}}
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ReturnShapeFixture",new Version(1,0)),"ReturnShapeFixture",ModuleKind.Dll);
        var m=asm.MainModule;var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(t);
        var f=new FieldDefinition("X",FieldAttributes.Public,m.TypeSystem.Int32);t.Fields.Add(f);
        var g=new FieldDefinition("Y",FieldAttributes.Public,m.TypeSystem.Int32);t.Fields.Add(g);
        var ctor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,m.TypeSystem.Void);
        t.Methods.Add(ctor);ctor.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));ctor.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
        void Emit(MethodDefinition x,params Instruction[] ins){foreach(var i in ins)x.Body.GetILProcessor().Append(i);}
        Emit(ctor,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Stfld,f),
            Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Stfld,g),Instruction.Create(OpCodes.Ret));
        MethodDefinition New(string name,TypeReference rt){var x=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,rt);t.Methods.Add(x);return x;}
        void Wrap(MethodDefinition x,params Instruction[] prefix)
        {
            x.Body.Variables.Add(new VariableDefinition(x.ReturnType));var ld=Instruction.Create(OpCodes.Ldloc_0);
            Emit(x,prefix.Concat(new[]{Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld),ld,Instruction.Create(OpCodes.Ret)}).ToArray());
        }
        var arithmetic=New("Arithmetic",m.TypeSystem.Int32);arithmetic.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
        Wrap(arithmetic,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Add),Instruction.Create(OpCodes.Mul));
        var build=New("Build",t);Wrap(build,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Newobj,ctor));
        var extScope=new AssemblyNameReference("ExternalSynthetic",new Version(1,0));m.AssemblyReferences.Add(extScope);
        var et=new TypeReference("Fixtures","External",m,extScope);var ec=new MethodReference(".ctor",m.TypeSystem.Void,et){HasThis=true};
        var external=New("External",et);Wrap(external,Instruction.Create(OpCodes.Newobj,ec));
        var direct=New("Direct",m.TypeSystem.Int32);Emit(direct,Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ret));
        using var stream=new MemoryStream();asm.Write(stream);byte[] data=stream.ToArray();
        using var b=AssemblyDefinition.ReadAssembly(new MemoryStream(data));
        using var pe=new PE.PEReader(new MemoryStream(data));var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=b.MainModule.GetType("Fixtures.Target");
        ReturnShapeResult Read(string name)=>ReadReturnShape(pe,reader,td.Methods.Single(x=>x.Name==name));
        var q=Read("Arithmetic");
        Check(q.Root[1]==1&&q.RootArithmetic[3]==1&&q.Constructor[0]==1);
        Check(q.InputSlots==2&&q.InputArithmetic[1]==1&&q.InputArithmetic[0]==1);
        Check(q.InputKinds[4]==1&&q.InputKinds[9]==1);
        q=Read("Build");Check(q.Root[2]==1&&q.Constructor[4]==1&&q.Parameters==2);
        Check(q.BodyCounts[6]==2&&q.Stores[3]==2);
        Check(q.DistinctFieldDefinitions==2&&q.DistinctParameterSlots==2&&q.RepeatedFieldStores==0);
        Check(q.InputSlots==2&&q.InputKinds[2]==2);
        q=Read("External");Check(q.Constructor[1]==1&&q.BodyCounts.All(v=>v==0));
        Check(Read("Direct").Root[0]==1);
        Console.WriteLine("GT_MANAGED_LIGHT_RETURN_SHAPE_SELFTEST_PASS="+n);
    }
}
