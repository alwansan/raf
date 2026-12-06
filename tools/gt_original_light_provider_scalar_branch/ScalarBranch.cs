// Bounded typed, acyclic scalar IL interpretation. No assembly execution,
// original inputs, private names, offsets, constants or individual values published.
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
    private const int ScalarLimit=256;
    private sealed record ScalarIns(int Op,int Operand=0);
    private sealed record ScalarProgram(ScalarIns[] Instructions,int[] Locals);
    private readonly record struct ScalarValue(int Type,float F,int I);
    private static int ScalarLocalType(TypeReference t)=>t.MetadataType switch {
        MetadataType.Single=>1,MetadataType.Boolean or MetadataType.Int32=>2,_=>0
    };
    private static int ScalarLocal(MethodDefinition m,Instruction i)
    {
        int k=i.OpCode.Code switch {
            Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
            Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
            Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S
                when i.Operand is VariableDefinition v=>v.Index,_=>-1
        };
        return k>=0&&k<m.Body.Variables.Count&&
            (i.Operand is not VariableDefinition v2||ReferenceEquals(v2,m.Body.Variables[k]))?k:-1;
    }
    private static int ScalarOpcode(Instruction i)=>i.OpCode.Code switch {
        Code.Nop=>0,Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0=>1,Code.Ldc_R4=>2,
        Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_M1 or Code.Ldc_I4_0 or Code.Ldc_I4_1 or
        Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3=>4,
        Code.Stloc or Code.Stloc_S or Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3=>5,
        Code.Neg=>6,Code.Add=>7,Code.Sub=>8,Code.Mul=>9,Code.Div=>10,
        Code.Ceq=>11,Code.Cgt=>12,Code.Cgt_Un=>13,Code.Clt=>14,Code.Clt_Un=>15,
        Code.Br or Code.Br_S=>16,Code.Brtrue or Code.Brtrue_S=>17,Code.Brfalse or Code.Brfalse_S=>18,
        Code.Beq or Code.Beq_S=>19,Code.Bne_Un or Code.Bne_Un_S=>20,
        Code.Bgt or Code.Bgt_S=>21,Code.Bgt_Un or Code.Bgt_Un_S=>22,
        Code.Bge or Code.Bge_S=>23,Code.Bge_Un or Code.Bge_Un_S=>24,
        Code.Blt or Code.Blt_S=>25,Code.Blt_Un or Code.Blt_Un_S=>26,
        Code.Ble or Code.Ble_S=>27,Code.Ble_Un or Code.Ble_Un_S=>28,Code.Ret=>29,_=>-1
    };
    private static int ScalarInteger(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,
        Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,
        Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,Code.Ldc_I4_S=>(sbyte)i.Operand,
        Code.Ldc_I4=>(int)i.Operand,_=>throw new InvalidOperationException("scalar_integer")
    };
    // Verify raw opcode bytes and all admitted operands, including relative branch
    // displacement and local/argument index. No member or address operands admitted.
    private static bool ScalarRaw(byte[] raw,Instruction i,int op,int operand)
    {
        int at=i.Offset,n=i.OpCode.Size,len=i.GetSize()-n;
        if(n is not (1 or 2)||at<0||len<0||at>raw.Length-n-len)return false;
        ushort code=unchecked((ushort)i.OpCode.Value);
        if(n==1?raw[at]!=(byte)code:raw[at]!=(byte)(code>>8)||raw[at+1]!=(byte)code)return false;
        var b=raw.AsSpan(at+n,len);
        if(op==2)return len==4&&System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(b)==operand;
        if(op==3)
        {
            if(i.OpCode.Code==Code.Ldc_I4)return len==4&&System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(b)==operand;
            if(i.OpCode.Code==Code.Ldc_I4_S)return len==1&&(sbyte)b[0]==operand;
            return len==0;
        }
        if(op is 1 or 4 or 5)
            return len==0||len==1&&b[0]==operand||len==2&&System.Buffers.Binary.BinaryPrimitives.ReadUInt16LittleEndian(b)==operand;
        if(op>=16&&op<=28)
        {
            if(i.Operand is not Instruction target)return false;
            int rel=target.Offset-(at+i.GetSize());
            return len==1&&(sbyte)b[0]==rel||len==4&&System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(b)==rel;
        }
        return len==0;
    }
    private static ScalarProgram? CompileScalar(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m)
    {
        if(ReadBoundedBody(pe,reader,m).Outcome!=2||!m.IsStatic||m.HasThis||m.Parameters.Count!=1||
           m.Parameters[0].ParameterType.MetadataType!=MetadataType.Single||m.ReturnType.MetadataType!=MetadataType.Single||
           m.Body.HasExceptionHandlers||m.Body.Instructions.Count>ScalarLimit||m.Body.Variables.Count>16)return null;
        var locals=m.Body.Variables.Select(v=>ScalarLocalType(v.VariableType)).ToArray();
        if(locals.Any(k=>k==0))return null;
        var ins=m.Body.Instructions.ToArray();var result=new ScalarIns[ins.Length];
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
        for(int j=0;j<ins.Length;j++)
        {
            var i=ins[j];int op=ScalarOpcode(i),a=0;
            if(op<0)return null;
            if(op==1&&ArgumentProducers.PhysicalArgument(m,i)!=0)return null;
            if(op==2){if(i.Operand is not float f)return null;a=BitConverter.SingleToInt32Bits(f);}
            if(op==3)a=ScalarInteger(i);
            if(op is 4 or 5){a=ScalarLocal(m,i);if(a<0)return null;}
            if(op>=16&&op<=28)
            {
                if(i.Operand is not Instruction t)return null;
                a=Array.IndexOf(ins,t);if(a<=j||a>=ins.Length)return null;
            }
            if(!ScalarRaw(raw,i,op,a))return null;
            result[j]=new(op,a);
        }
        return new(result,locals);
    }
    // Abstractly visit both directions of every conditional, with explicit
    // stack types and definitely-assigned locals; no original data evaluation.
    private static (bool OK,int Paths,int Visited) ScalarFlow(ScalarProgram p)
    {
        int paths=0,states=0;var seen=new HashSet<int>();
        var entries=new Dictionary<int,int[]>();
        bool Walk(int at,List<int> stack,int assigned)
        {
            while(at>=0&&at<p.Instructions.Length&&++states<=4096)
            {
                seen.Add(at);
                if(entries.TryGetValue(at,out var old)){if(!old.SequenceEqual(stack))return false;}
                else entries.Add(at,stack.ToArray());
                var i=p.Instructions[at];int op=i.Op;
                int Pop(){if(stack.Count==0)return 0;int t=stack[^1];stack.RemoveAt(stack.Count-1);return t;}
                if(op==0){}
                else if(op is 1 or 2)stack.Add(1);
                else if(op==3)stack.Add(2);
                else if(op==4){if((assigned&(1<<i.Operand))==0)return false;stack.Add(p.Locals[i.Operand]);}
                else if(op==5){if(Pop()!=p.Locals[i.Operand])return false;assigned|=1<<i.Operand;}
                else if(op==6){if(Pop()!=1)return false;stack.Add(1);}
                else if(op>=7&&op<=10){if(Pop()!=1||Pop()!=1)return false;stack.Add(1);}
                else if(op>=11&&op<=15){int r=Pop(),l=Pop();if(r==0||r!=l)return false;stack.Add(2);}
                else if(op==16){at=i.Operand;continue;}
                else if(op is 17 or 18){if(Pop()!=2)return false;if(!Walk(i.Operand,new(stack),assigned))return false;}
                else if(op>=19&&op<=28){int r=Pop(),l=Pop();if(r==0||r!=l)return false;if(!Walk(i.Operand,new(stack),assigned))return false;}
                else if(op==29){if(Pop()!=1||stack.Count!=0||++paths>ScalarLimit)return false;return true;}
                else return false;
                if(stack.Count>32)return false;at++;
            }
            return false;
        }
        bool ok=Walk(0,new(),0);
        return(ok,paths,seen.Count);
    }
    private static bool ScalarCompare(int op,ScalarValue l,ScalarValue r)
    {
        if(l.Type!=r.Type||l.Type==0)throw new InvalidOperationException("scalar_type");
        bool eq,lt,gt,unordered=false;
        if(l.Type==1)
        {
            unordered=float.IsNaN(l.F)||float.IsNaN(r.F);eq=l.F==r.F;lt=l.F<r.F;gt=l.F>r.F;
        }
        else
        {
            eq=l.I==r.I;bool u=op is 13 or 15 or 20 or 22 or 24 or 26 or 28;
            lt=u?unchecked((uint)l.I)<unchecked((uint)r.I):l.I<r.I;
            gt=u?unchecked((uint)l.I)>unchecked((uint)r.I):l.I>r.I;
        }
        return op switch {
            11 or 19=>eq,12 or 21=>gt,13 or 22=>gt||unordered,
            14 or 25=>lt,15 or 26=>lt||unordered,20=>!eq,
            23=>gt||eq,24=>gt||eq||unordered,27=>lt||eq,28=>lt||eq||unordered,
            _=>throw new InvalidOperationException("scalar_compare")
        };
    }
    private static bool EvalScalar(ScalarProgram p,float x,out float value,out int[] edges)
    {
        value=0;edges=new int[p.Instructions.Length];var locals=new ScalarValue[p.Locals.Length];
        var stack=new Stack<ScalarValue>();int at=0;
        ScalarValue F(float f)=>new(1,f,0);ScalarValue I(int i)=>new(2,0,i);
        for(int steps=0;steps<ScalarLimit&&at>=0&&at<p.Instructions.Length;steps++)
        {
            var i=p.Instructions[at];int op=i.Op;edges[at]|=1;int next=at+1;
            if(op==0){}
            else if(op==1)stack.Push(F(x));
            else if(op==2)stack.Push(F(BitConverter.Int32BitsToSingle(i.Operand)));
            else if(op==3)stack.Push(I(i.Operand));
            else if(op==4)stack.Push(locals[i.Operand]);
            else if(op==5)locals[i.Operand]=stack.Pop();
            else if(op==6)stack.Push(F(-stack.Pop().F));
            else if(op>=7&&op<=10)
            {
                float r=stack.Pop().F,l=stack.Pop().F;
                stack.Push(F(op switch{7=>l+r,8=>l-r,9=>l*r,_=>l/r}));
            }
            else if(op>=11&&op<=15){var r=stack.Pop();var l=stack.Pop();stack.Push(I(ScalarCompare(op,l,r)?1:0));}
            else if(op==16)next=i.Operand;
            else if(op is 17 or 18)
            {
                bool taken=(stack.Pop().I!=0)==(op==17);edges[at]|=taken?2:4;
                if(taken)next=i.Operand;
            }
            else if(op>=19&&op<=28)
            {
                var r=stack.Pop();var l=stack.Pop();bool taken=ScalarCompare(op,l,r);edges[at]|=taken?2:4;
                if(taken)next=i.Operand;
            }
            else if(op==29){value=stack.Pop().F;return stack.Count==0;}
            else return false;
            at=next;
        }
        return false;
    }
    private static bool ScalarEqual(float a,float b)=>float.IsNaN(a)&&float.IsNaN(b)||
        BitConverter.SingleToInt32Bits(a)==BitConverter.SingleToInt32Bits(b);
    private static float[] ScalarSamples()
    {
        var x=new List<float>{float.NegativeInfinity,-float.MaxValue,-100,-2,-1,-float.Epsilon,
            BitConverter.Int32BitsToSingle(unchecked((int)0x80000000)),0,float.Epsilon,
            MathF.BitDecrement(1),1,MathF.BitIncrement(1),2,100,float.MaxValue,float.PositiveInfinity,float.NaN};
        for(int i=-128;i<=128;i++)x.Add(i/32f);
        return x.DistinctBy(BitConverter.SingleToInt32Bits).ToArray();
    }
    // Fixed independent candidate functions; a match is only finite-sample
    // evidence, not a declaration that the original implements that function.
    private static float ScalarCandidate(int k,float x)=>k switch {
        0=>x,1=>x<0?0:x>1?1:x,2=>x< -1?-1:x>1?1:x,
        3=>MathF.Abs(x),4=>x<0?0:x,5=>x>1?1:x,_=>throw new InvalidOperationException("scalar_candidate")
    };
    private sealed class ScalarBranchResult
    {
        // no scalar root, no exact leaf, typed body unsupported, flow unsupported, admitted
        internal int[] Admission=new int[5],BodyCounts=new int[9],CandidateMatches=new int[6];
        internal int Paths,Visited,ConditionalBranches,CoveredBoth,SampleCount,Completed;
        internal object Snapshot()=>new {admission=Admission,body_counts=BodyCounts,
            abstract_return_paths=Paths,abstract_visited_instructions=Visited,
            conditional_branches=ConditionalBranches,synthetic_both_branch_directions=CoveredBoth,
            synthetic_cases=SampleCount,synthetic_completed=Completed,candidate_sample_matches=CandidateMatches};
    }
    private static ScalarBranchResult ReadScalarBranch(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        var a=new ScalarBranchResult();Need(ReadBoundedBody(pe,reader,d).Outcome==2);
        var root=ArgumentProducers.UniqueReturnProducer(d);
        if(root is null||EqOp(root)==0){a.Admission[0]++;return a;}
        var seen=new HashSet<Instruction>();var calls=new HashSet<Instruction>();int budget=256;
        void Walk(Instruction? i,int depth)
        {
            if(i is null||depth>24||budget--<=0||!seen.Add(i))return;
            if(i.OpCode.Code is Code.Call or Code.Callvirt){calls.Add(i);return;}
            if(EqOp(i)>0)for(int j=0;j<2;j++)Walk(ArgumentProducers.DirectInput(d,i,j),depth+1);
        }
        Walk(root,0);
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        if(calls.Count!=1){a.Admission[1]++;return a;}
        var call=calls.Single();
        if(call.OpCode.Code!=Code.Call||call.Operand is not MethodDefinition m||
           !ReferenceEquals(m.Module,d.Module)||!BodyOperandBytes(raw,call,m)||RawReferenceKind(reader,m,false)!=2)
        {a.Admission[1]++;return a;}
        var b=ReadBoundedBody(pe,reader,m);
        if(b.Outcome!=2){a.Admission[2]++;return a;}
        a.BodyCounts=b.Counts;
        var p=CompileScalar(pe,reader,m);
        if(p is null){a.Admission[2]++;return a;}
        var flow=ScalarFlow(p);
        if(!flow.OK){a.Admission[3]++;return a;}
        a.Admission[4]++;a.Paths=flow.Paths;a.Visited=flow.Visited;
        a.ConditionalBranches=p.Instructions.Count(i=>i.Op>=17&&i.Op<=28);
        var coverage=new int[p.Instructions.Length];
        foreach(float x in ScalarSamples())
        {
            a.SampleCount++;
            if(!EvalScalar(p,x,out float y,out int[] edges))continue;
            a.Completed++;
            for(int j=0;j<coverage.Length;j++)coverage[j]|=edges[j];
            for(int k=0;k<a.CandidateMatches.Length;k++)if(ScalarEqual(y,ScalarCandidate(k,x)))a.CandidateMatches[k]++;
        }
        a.CoveredBoth=coverage.Count(x=>(x&6)==6);
        return a;
    }
    private sealed class ScalarBranchCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
        {
            var q=ReadScalarBranch(pe,reader,d).Snapshot();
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
    private static void ScalarBranchSelftest()
    {
        int n=0;void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_SCALAR_BRANCH_SELFTEST_FAILED="+n);throw new InvalidOperationException("scalar_branch_selftest");}}
        var p=new ScalarProgram(new ScalarIns[]{new(1),new(2,0),new(24,5),new(2,0),new(29),new(1),new(2,BitConverter.SingleToInt32Bits(1)),new(28,10),new(2,BitConverter.SingleToInt32Bits(1)),new(29),new(1),new(29)},Array.Empty<int>());
        var flow=ScalarFlow(p);Check(flow.OK&&flow.Paths==3&&flow.Visited==12);
        Check(ScalarSamples().All(x=>EvalScalar(p,x,out var y,out _)&&ScalarEqual(y,ScalarCandidate(1,x))));
        Check(EvalScalar(p,float.NaN,out var nan,out _)&&float.IsNaN(nan));
        Check(EvalScalar(p,BitConverter.Int32BitsToSingle(unchecked((int)0x80000000)),out var zero,out _)&&BitConverter.SingleToInt32Bits(zero)==unchecked((int)0x80000000));
        Check(!ScalarFlow(new ScalarProgram(new ScalarIns[]{new(4,0),new(29)},new[]{1})).OK);
        Check(!ScalarFlow(new ScalarProgram(new ScalarIns[]{new(3,0),new(29)},Array.Empty<int>())).OK);
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ScalarFixture",new Version(1,0)),"ScalarFixture",ModuleKind.Dll);
        var mod=asm.MainModule;var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        MethodDefinition New(string name){var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Single);m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));t.Methods.Add(m);return m;}
        void Emit(MethodDefinition m,params Instruction[] ins){foreach(var i in ins)m.Body.GetILProcessor().Append(i);}
        var callee=New("Clamp");var mid=Instruction.Create(OpCodes.Ldarg_0);var end=Instruction.Create(OpCodes.Ldarg_0);
        Emit(callee,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Bge_Un_S,mid),
             Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Ret),mid,Instruction.Create(OpCodes.Ldc_R4,1f),
             Instruction.Create(OpCodes.Ble_Un_S,end),Instruction.Create(OpCodes.Ldc_R4,1f),Instruction.Create(OpCodes.Ret),end,Instruction.Create(OpCodes.Ret));
        var root=New("Root");root.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));var ld=Instruction.Create(OpCodes.Ldloc_0);
        Emit(root,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,callee),Instruction.Create(OpCodes.Add),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld),ld,Instruction.Create(OpCodes.Ret));
        var bad=New("Backward");var first=Instruction.Create(OpCodes.Nop);Emit(bad,first,Instruction.Create(OpCodes.Br_S,first));
        using var stream=new MemoryStream();asm.Write(stream);byte[] bytes=stream.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(bytes));using var pe=new PE.PEReader(new MemoryStream(bytes));
        var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);var td=parsed.MainModule.GetType("Fixtures.Target");
        var q=ReadScalarBranch(pe,reader,td.Methods.Single(m=>m.Name=="Root"));
        Check(q.Admission[4]==1&&q.Paths==3&&q.ConditionalBranches==2&&q.CoveredBoth==2);
        Check(q.Completed==q.SampleCount&&q.SampleCount>250&&q.CandidateMatches[1]==q.SampleCount);
        Check(q.CandidateMatches[0]<q.SampleCount&&q.CandidateMatches[3]<q.SampleCount);
        Check(CompileScalar(pe,reader,td.Methods.Single(m=>m.Name=="Backward")) is null);
        Console.WriteLine("GT_MANAGED_LIGHT_SCALAR_BRANCH_SELFTEST_PASS="+n);
    }
}
