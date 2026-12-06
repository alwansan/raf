// Prove a restricted scalar program on exhaustive binary32 order partitions.
// Symbolic input identity (not representative sample evaluation) is preserved.
// No original assemblies executed, original names, tokens or values exported.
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
    // Float symbols: original x, +0, 1, -0. Integers are exact.
    private readonly record struct PartitionValue(int Kind,int I=0);
    // Order categories: negative (including -infinity), -0, +0,
    // strictly between 0 and 1, exactly 1, above 1 (including infinity), NaN.
    // This comparison uses order classes, not sampled numeric representatives.
    private static int PartitionRank(int kind,int domain)
        =>kind switch {1=>domain==6?-1:domain==2?1:domain,2 or 4=>1,3=>4,_=>-2};
    private static bool? PartitionCompare(int op,PartitionValue l,PartitionValue r,int domain)
    {
        bool eq,lt,gt,unordered=false;
        if(l.Kind==5&&r.Kind==5)
        {
            bool u=op is 13 or 15 or 20 or 22 or 24 or 26 or 28;
            eq=l.I==r.I;
            lt=u?unchecked((uint)l.I)<unchecked((uint)r.I):l.I<r.I;
            gt=u?unchecked((uint)l.I)>unchecked((uint)r.I):l.I>r.I;
        }
        else if(l.Kind>=1&&l.Kind<=4&&r.Kind>=1&&r.Kind<=4)
        {
            int a=PartitionRank(l.Kind,domain),b=PartitionRank(r.Kind,domain);
            unordered=a==-1||b==-1;
            eq=!unordered&&a==b;lt=!unordered&&a<b;gt=!unordered&&a>b;
        }
        else return null;
        return op switch {
            11 or 19=>eq,12 or 21=>gt,13 or 22=>gt||unordered,
            14 or 25=>lt,15 or 26=>lt||unordered,20=>!eq,
            23=>gt||eq,24=>gt||eq||unordered,27=>lt||eq,28=>lt||eq||unordered,_=>null
        };
    }
    private static int PartitionReturn(ScalarProgram p,int domain)
    {
        if(domain<0||domain>6)return 0;
        var stack=new Stack<PartitionValue>();var locals=new PartitionValue[p.Locals.Length];int at=0;
        for(int steps=0;steps<ScalarLimit&&at>=0&&at<p.Instructions.Length;steps++)
        {
            var i=p.Instructions[at];int op=i.Op;int next=at+1;
            if(op==0){}
            else if(op==1)stack.Push(new(1));
            else if(op==2)
            {
                int k=i.Operand==0?2:i.Operand==BitConverter.SingleToInt32Bits(1)?3:
                    i.Operand==unchecked((int)0x80000000)?4:0;
                if(k==0)return 0;stack.Push(new(k));
            }
            else if(op==3)stack.Push(new(5,i.Operand));
            else if(op==4){if(locals[i.Operand].Kind==0)return 0;stack.Push(locals[i.Operand]);}
            else if(op==5){if(stack.Count==0)return 0;locals[i.Operand]=stack.Pop();}
            // Deliberately reject arithmetic: this proof has no abstract
            // transfer for changing x or thresholds.
            else if(op>=11&&op<=15)
            {
                if(stack.Count<2)return 0;var r=stack.Pop();var l=stack.Pop();
                bool? b=PartitionCompare(op,l,r,domain);if(!b.HasValue)return 0;
                stack.Push(new(5,b.Value?1:0));
            }
            else if(op==16)next=i.Operand;
            else if(op is 17 or 18)
            {
                if(stack.Count==0)return 0;var b=stack.Pop();if(b.Kind!=5)return 0;
                if((b.I!=0)==(op==17))next=i.Operand;
            }
            else if(op>=19&&op<=28)
            {
                if(stack.Count<2)return 0;var r=stack.Pop();var l=stack.Pop();
                bool? b=PartitionCompare(op,l,r,domain);if(!b.HasValue)return 0;
                if(b.Value)next=i.Operand;
            }
            else if(op==29)
            {
                if(stack.Count!=1)return 0;
                int kind=stack.Pop().Kind;return kind>=1&&kind<=4?kind:0;
            }
            else return 0;
            at=next;
        }
        return 0;
    }
    private static bool ClampPartitionMatch(int domain,int result)
    {
        // Preserve -0 and original NaN identity. On singleton positive zero
        // and one, returning the original input or exact constant is equivalent.
        return domain switch {
            0=>result==2,1=>result is 1 or 4,2=>result is 1 or 2,
            3=>result==1,4=>result is 1 or 3,5=>result==3,6=>result==1,_=>false
        };
    }
    private static int[] ProveClamp(ScalarProgram p)
    {
        if(!ScalarFlow(p).OK)return new int[7];
        // Reject unsupported instructions anywhere in the body, not just those
        // seen by one class. Constants are checked exactly as binary32 bits.
        foreach(var i in p.Instructions)
            if(i.Op<0||i.Op>29||i.Op>=6&&i.Op<=10||
                i.Op==2&&i.Operand!=0&&i.Operand!=BitConverter.SingleToInt32Bits(1)&&i.Operand!=unchecked((int)0x80000000))
                return new int[7];
        return Enumerable.Range(0,7).Select(k=>PartitionReturn(p,k)).ToArray();
    }
    private static MethodDefinition? PartitionCallee(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d,Instruction root)
    {
        var seen=new HashSet<Instruction>();var calls=new HashSet<Instruction>();int budget=256;
        void Visit(Instruction? i,int depth)
        {
            if(i is null||depth>24||budget--<=0||!seen.Add(i))return;
            if(i.OpCode.Code is Code.Call or Code.Callvirt){calls.Add(i);return;}
            if(EqOp(i)>0)for(int j=0;j<2;j++)Visit(ArgumentProducers.DirectInput(d,i,j),depth+1);
        }
        Visit(root,0);if(calls.Count!=1)return null;
        var call=calls.Single();byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        return call.OpCode.Code==Code.Call&&call.Operand is MethodDefinition m&&ReferenceEquals(m.Module,d.Module)&&
            BodyOperandBytes(raw,call,m)&&RawReferenceKind(reader,m,false)==2?m:null;
    }
    // Reconstruct a typed scalar caller with one exact local Clamp01 call.
    // Code 7 is clamp; arguments use the same private EqNode identity as
    // the already admitted float32 constructor expression reconstruction.
    private static EqNode? ClampTree(MethodDefinition d,MethodDefinition callee,SRM.MetadataReader reader,
        byte[] raw,Instruction? i,HashSet<Instruction> used,ref int budget,int depth=0)
    {
        if(i is null||depth>24||budget--<=0)return null;used.Add(i);
        int op=EqOp(i);
        if(op>0)
        {
            var l=ClampTree(d,callee,reader,raw,ArgumentProducers.DirectInput(d,i,1),used,ref budget,depth+1);
            var r=ClampTree(d,callee,reader,raw,ArgumentProducers.DirectInput(d,i,0),used,ref budget,depth+1);
            return l is null||r is null?null:new(op,0,0,l,r);
        }
        if(i.OpCode.Code==Code.Call&&ReferenceEquals(i.Operand,callee)&&BodyOperandBytes(raw,i,callee)&&RawReferenceKind(reader,callee,false)==2)
        {
            var x=ClampTree(d,callee,reader,raw,ArgumentProducers.DirectInput(d,i,0),used,ref budget,depth+1);
            return x is null?null:new(7,0,0,x);
        }
        int slot=ArgumentProducers.PhysicalArgument(d,i);
        return slot>=0&&EqArgType(d,slot)?.MetadataType==MetadataType.Single?new(1,slot,0):null;
    }
    private static EqNode? ClampForward(MethodDefinition d,MethodDefinition callee,SRM.MetadataReader reader,
        byte[] raw,Instruction first,Instruction stop,out int count)
    {
        var stack=new Stack<EqNode>();count=0;
        for(Instruction? i=first;i is not null;i=i.Next)
        {
            if(++count>256)return null;
            int slot=ArgumentProducers.PhysicalArgument(d,i),op=EqOp(i);
            if(slot>=0&&EqArgType(d,slot)?.MetadataType==MetadataType.Single)stack.Push(new(1,slot,0));
            else if(op>0&&stack.Count>=2){var r=stack.Pop();var l=stack.Pop();stack.Push(new(op,0,0,l,r));}
            else if(i.OpCode.Code==Code.Call&&ReferenceEquals(i.Operand,callee)&&stack.Count>=1&&
                BodyOperandBytes(raw,i,callee)&&RawReferenceKind(reader,callee,false)==2)
                stack.Push(new(7,0,0,stack.Pop()));
            else return null;
            if(i==stop)return stack.Count==1?stack.Pop():null;
        }
        return null;
    }
    private static float ClampEval(EqNode n,Dictionary<int,float> x)
        =>n.Kind switch {
            1=>x[n.Slot],3=>ClampEval(n.Left!,x)+ClampEval(n.Right!,x),
            4=>ClampEval(n.Left!,x)-ClampEval(n.Right!,x),
            5=>ClampEval(n.Left!,x)*ClampEval(n.Right!,x),
            7=>ScalarCandidate(1,ClampEval(n.Left!,x)),_=>throw new InvalidOperationException("clamp_tree")
        };
    private static bool ClampNumeric(MethodDefinition d,MethodDefinition callee,ScalarProgram p,
        Instruction first,Instruction stop,Dictionary<int,float> input,out float value)
    {
        value=0;var stack=new Stack<float>();int count=0;
        for(Instruction? i=first;i is not null;i=i.Next)
        {
            if(++count>256)return false;
            int slot=ArgumentProducers.PhysicalArgument(d,i);
            if(slot>=0){if(!input.TryGetValue(slot,out float f))return false;stack.Push(f);}
            else if(i.OpCode.Code==Code.Call&&ReferenceEquals(i.Operand,callee)&&stack.Count>=1)
            {
                if(!EvalScalar(p,stack.Pop(),out float f,out _))return false;stack.Push(f);
            }
            else
            {
                if(stack.Count<2)return false;
                float r=stack.Pop(),l=stack.Pop();int op=EqOp(i);
                if(op==0)return false;stack.Push(op==3?l+r:op==4?l-r:l*r);
            }
            if(i==stop){if(stack.Count!=1)return false;value=stack.Pop();return true;}
        }
        return false;
    }
    private sealed class PartitionResult
    {
        // root irrelevant, callee unsupported, partition mismatch, admitted all seven.
        internal int[] Admission=new int[4],Returns=new int[7];
        internal int[] Caller=new int[4]; // not attempted, typed unsupported, shape mismatch, equivalent
        internal int CallerNodes,CallerInstructions,CallerArgumentSlots,Cases,Passed;
        internal object Snapshot()=>new {admission=Admission,partition_return_symbols=Returns,
            caller_outcomes=Caller,caller_nodes=CallerNodes,caller_instructions=CallerInstructions,
            caller_argument_slots=CallerArgumentSlots,synthetic_cases=Cases,synthetic_pass=Passed};
    }
    private static PartitionResult ReadScalarPartition(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        Need(ReadBoundedBody(pe,reader,d).Outcome==2);
        var a=new PartitionResult();var root=ArgumentProducers.UniqueReturnProducer(d);
        if(root is null||EqOp(root)==0){a.Admission[0]++;a.Caller[0]++;return a;}
        var callee=PartitionCallee(pe,reader,d,root);
        var p=callee is null?null:CompileScalar(pe,reader,callee);
        if(p is null){a.Admission[1]++;a.Caller[0]++;return a;}
        a.Returns=ProveClamp(p);
        if(!Enumerable.Range(0,7).All(i=>ClampPartitionMatch(i,a.Returns[i])))
        {a.Admission[2]++;a.Caller[0]++;return a;}
        a.Admission[3]++;
        if(d.ReturnType.MetadataType!=MetadataType.Single){a.Caller[1]++;return a;}
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        var used=new HashSet<Instruction>();int budget=256;
        var tree=ClampTree(d,callee!,reader,raw,root,used,ref budget);
        if(tree is null){a.Caller[1]++;return a;}
        a.CallerNodes=256-budget;
        var first=used.OrderBy(i=>i.Offset).First();
        var f=ClampForward(d,callee!,reader,raw,first,root,out int count);a.CallerInstructions=count;
        if(f is null||f!=tree){a.Caller[2]++;return a;}
        var slots=used.Select(i=>ArgumentProducers.PhysicalArgument(d,i)).Where(k=>k>=0).Distinct().OrderBy(k=>k).ToArray();
        a.CallerArgumentSlots=slots.Length;
        if(slots.Length is not (2 or 3)){a.Caller[1]++;return a;}
        a.Caller[3]++;
        // Cross product of explicit boundary and ordinary input classes. The
        // call partition proof is independent of these finite numeric cases.
        float[] sample={float.NegativeInfinity,-2,-float.Epsilon,
            BitConverter.Int32BitsToSingle(unchecked((int)0x80000000)),0,float.Epsilon,
            .25f,MathF.BitDecrement(1),1,MathF.BitIncrement(1),2,float.PositiveInfinity,float.NaN};
        float[] third=slots.Length==3?sample:new[]{0f};
        foreach(float x in sample)foreach(float y in sample)foreach(float t in third)
        {
            var input=new Dictionary<int,float>{{slots[0],x},{slots[1],y}};
            if(slots.Length==3)input.Add(slots[2],t);
            a.Cases++;
            if(ClampNumeric(d,callee!,p,first,root,input,out float z)&&ScalarEqual(z,ClampEval(tree,input)))a.Passed++;
        }
        return a;
    }
    // Authored renderer contract: compare exact ordered trees against the public
    // interpolation candidate, and separately census pre-expression parameter writes.
    // Never infer live renderer inputs or publish private tokens or names.
    private static EqNode RendererLerp(EqNode a,EqNode b,EqNode t)
        =>new(3,0,0,a,new(5,0,0,new(4,0,0,b,a),t));
    private static int[] RendererPrefix(MethodDefinition d,Instruction first)
    {
        // total instructions, calls, parameter stores, stores to physical slot 2,
        // address loads and branches. A nonzero count is a separate binding hazard.
        var result=new int[6];
        foreach(var i in d.Body.Instructions)
        {
            if(i==first)break;
            result[0]++;
            if(i.OpCode.Code is Code.Call or Code.Callvirt or Code.Calli)result[1]++;
            if(i.OpCode.Code is Code.Starg or Code.Starg_S)
            {
                result[2]++;
                if(i.Operand is ParameterDefinition p&&p.Index+(d.HasThis?1:0)==2)result[3]++;
            }
            if(i.OpCode.Code is Code.Ldarga or Code.Ldarga_S)result[4]++;
            if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)result[5]++;
        }
        return result;
    }
    // Narrow entry-prefix proof, independent of the expression tree. Only
    // no-ops (scalar) or a single exact float32 arg2 -> local Clamp01 -> arg2
    // sequence (vector) are admitted. All other prefix forms stay unsupported.
    private sealed class PrefixBinding
    {
        internal int[] Outcomes=new int[4],Symbols=new int[7]; // not checked, identity, clamped, rejected
        internal int Instructions,Calls,Stores,Cases,Passed;
        internal object Snapshot()=>new {outcomes=Outcomes,return_symbols=Symbols,instructions=Instructions,
            calls=Calls,stores=Stores,synthetic_cases=Cases,synthetic_pass=Passed};
    }
    private static PrefixBinding ProveRendererPrefix(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d,
        Instruction first,bool vector)
    {
        var q=new PrefixBinding();
        PrefixBinding Reject(){q.Outcomes[3]=1;return q;}
        if(!d.IsStatic||d.HasThis||!d.HasBody||d.Body.HasExceptionHandlers||
           d.Parameters.Count!=3||EqArgType(d,2)?.MetadataType!=MetadataType.Single)return Reject();
        var ins=d.Body.Instructions.TakeWhile(i=>i!=first).ToArray();
        q.Instructions=ins.Length;
        if(!d.Body.Instructions.Contains(first)||ins.Length>4)return Reject();
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        int offset=0;var active=new List<Instruction>();
        foreach(var i in ins)
        {
            if(i.Offset!=offset)return Reject();
            offset+=i.GetSize();
            if(i.OpCode.Code==Code.Nop){if(!ScalarRaw(raw,i,0,0))return Reject();}
            else active.Add(i);
        }
        if(offset!=first.Offset)return Reject();
        if(!vector)
        {
            if(active.Count!=0)return Reject();
            q.Outcomes[1]=1;return q;
        }
        if(active.Count!=3)return Reject();
        var load=active[0];var call=active[1];var store=active[2];
        if(load.OpCode.Code is not (Code.Ldarg_2 or Code.Ldarg or Code.Ldarg_S)||
           ArgumentProducers.PhysicalArgument(d,load)!=2||!ScalarRaw(raw,load,1,2))return Reject();
        if(call.OpCode.Code!=Code.Call||call.Operand is not MethodDefinition callee||
           !ReferenceEquals(callee.Module,d.Module)||!ScalarRaw(raw,call,2,callee.MetadataToken.ToInt32())||
           !BodyOperandBytes(raw,call,callee)||RawReferenceKind(reader,callee,false)!=2)return Reject();
        q.Calls=1;
        if(store.OpCode.Code is not (Code.Starg or Code.Starg_S)||store.Operand is not ParameterDefinition arg||
           !ReferenceEquals(arg,d.Parameters[2])||!ScalarRaw(raw,store,5,2))return Reject();
        q.Stores=1;
        var p=CompileScalar(pe,reader,callee);
        if(p is null||!ScalarFlow(p).OK)return Reject();
        q.Symbols=ProveClamp(p);
        if(!Enumerable.Range(0,7).All(i=>ClampPartitionMatch(i,q.Symbols[i])))return Reject();
        float[] samples={float.NegativeInfinity,-2,-float.Epsilon,BitConverter.Int32BitsToSingle(unchecked((int)0x80000000)),
            0,float.Epsilon,.25f,MathF.BitDecrement(1),1,MathF.BitIncrement(1),2,float.PositiveInfinity,float.NaN};
        foreach(var x in samples)
        {
            q.Cases++;
            if(EvalScalar(p,x,out float v,out _)&&ScalarEqual(v,ScalarCandidate(1,x)))q.Passed++;
        }
        if(q.Cases!=q.Passed)return Reject();
        q.Outcomes[2]=1;return q;
    }
    private sealed class RendererContractResult
    {
        internal int[] Shape=new int[4],Prefix=new int[6]; // unsupported, scalar match, vector match, shape mismatch
        internal int MatchedChannels;
        internal PrefixBinding Binding=new();
        internal object Snapshot()=>new {shape=Shape,prefix=Prefix,matched_channels=MatchedChannels};
    }
    private static RendererContractResult ReadRendererContract(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        var a=new RendererContractResult();
        var root=ArgumentProducers.UniqueReturnProducer(d);
        if(root is null||!d.IsStatic||d.Parameters.Count!=3||
           EqArgType(d,2)?.MetadataType!=MetadataType.Single)
        {a.Shape[0]++;return a;}
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        var used=new HashSet<Instruction>();int budget=256;
        if(EqOp(root)>0&&d.ReturnType.MetadataType==MetadataType.Single&&
           EqArgType(d,0)?.MetadataType==MetadataType.Single&&EqArgType(d,1)?.MetadataType==MetadataType.Single)
        {
            var proof=ReadScalarPartition(pe,reader,d);
            if(proof.Caller[3]!=1||proof.CallerArgumentSlots!=3){a.Shape[0]++;return a;}
            var callee=PartitionCallee(pe,reader,d,root);
            var tree=callee is null?null:ClampTree(d,callee,reader,raw,root,used,ref budget);
            if(tree is null||used.Count==0){a.Shape[0]++;return a;}
            a.Prefix=RendererPrefix(d,used.OrderBy(i=>i.Offset).First());
            if(tree==RendererLerp(new(1,0,0),new(1,1,0),new(7,0,0,new(1,2,0))))
            {a.Shape[1]++;a.MatchedChannels=1;a.Binding=ProveRendererPrefix(pe,reader,d,used.OrderBy(i=>i.Offset).First(),false);}else a.Shape[3]++;
            return a;
        }
        if(root.OpCode.Code!=Code.Newobj||root.Operand is not MethodDefinition ctor||
           EqArgType(d,0) is not TypeReference t0||EqArgType(d,1) is not TypeReference t1||
           TypeKey(t0)!=TypeKey(d.ReturnType)||TypeKey(t1)!=TypeKey(d.ReturnType))
        {a.Shape[0]++;return a;}
        var eq=ReadReturnEquivalence(pe,reader,d);
        if(eq.Trees[2]!=1||eq.OutputMappings!=4){a.Shape[0]++;return a;}
        var fields=new Dictionary<int,int>();
        foreach(var i in ctor.Body.Instructions.Where(i=>i.OpCode.Code==Code.Stfld))
        {
            if(i.Operand is not FieldDefinition f){a.Shape[0]++;return a;}
            int slot=ArgumentProducers.PhysicalArgument(ctor,ArgumentProducers.DirectInput(ctor,i,0));
            if(slot<1||slot>4||!fields.TryAdd(slot,f.MetadataToken.ToInt32())){a.Shape[0]++;return a;}
        }
        for(int j=0;j<4;j++)
        {
            var tree=EqTree(d,reader,raw,ArgumentProducers.DirectInput(d,root,3-j),used,ref budget);
            if(tree is null||!fields.TryGetValue(j+1,out int f)){a.Shape[0]++;return a;}
            if(tree==RendererLerp(new(2,0,f),new(2,1,f),new(1,2,0)))a.MatchedChannels++;
        }
        if(used.Count==0){a.Shape[0]++;return a;}
        a.Prefix=RendererPrefix(d,used.OrderBy(i=>i.Offset).First());
        a.Shape[a.MatchedChannels==4?2:3]++;
        if(a.MatchedChannels==4)a.Binding=ProveRendererPrefix(pe,reader,d,used.OrderBy(i=>i.Offset).First(),true);
        return a;
    }
    private sealed class ScalarPartitionCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
        {
            var contract=ReadRendererContract(pe,reader,d);
            var q=new {partition=ReadScalarPartition(pe,reader,d).Snapshot(),renderer_contract=contract.Snapshot(),prefix_binding=contract.Binding.Snapshot()};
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
    private static void ScalarPartitionSelftest()
    {
        int n=0;void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_SCALAR_PARTITION_SELFTEST_FAILED="+n);throw new InvalidOperationException("scalar_partition_selftest");}}
        var p=new ScalarProgram(new ScalarIns[]{new(1),new(2,0),new(24,5),new(2,0),new(29),new(1),new(2,BitConverter.SingleToInt32Bits(1)),new(28,10),new(2,BitConverter.SingleToInt32Bits(1)),new(29),new(1),new(29)},Array.Empty<int>());
        var results=ProveClamp(p);
        Check(results.SequenceEqual(new[]{2,1,1,1,1,3,1}));
        Check(Enumerable.Range(0,7).All(k=>ClampPartitionMatch(k,results[k])));
        Check(!ClampPartitionMatch(1,2)&&!ClampPartitionMatch(2,4)&&!ClampPartitionMatch(6,2));
        Check(PartitionCompare(13,new(1),new(3),6)==true&&PartitionCompare(12,new(1),new(3),6)==false);
        Check(PartitionCompare(11,new(1),new(2),1)==true&&PartitionCompare(11,new(1),new(2),2)==true);
        var altered=p.Instructions.ToArray();altered[1]=new(2,BitConverter.SingleToInt32Bits(.5f));
        Check(ProveClamp(new(altered,p.Locals)).All(x=>x==0));
        altered=p.Instructions.ToArray();altered[2]=new(23,5);
        Check(!ClampPartitionMatch(6,ProveClamp(new(altered,p.Locals))[6]));
        Check(ProveClamp(new(new ScalarIns[]{new(1),new(6),new(29)},Array.Empty<int>())).All(x=>x==0));
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("PartitionFixture",new Version(1,0)),"PartitionFixture",ModuleKind.Dll);
        var mod=asm.MainModule;var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        MethodDefinition New(string name,int args){var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Single);for(int j=0;j<args;j++)m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));t.Methods.Add(m);return m;}
        void Emit(MethodDefinition m,params Instruction[] ins){foreach(var i in ins)m.Body.GetILProcessor().Append(i);}
        var callee=New("Clamp",1);var mid=Instruction.Create(OpCodes.Ldarg_0);var end=Instruction.Create(OpCodes.Ldarg_0);
        Emit(callee,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Bge_Un_S,mid),
             Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Ret),mid,Instruction.Create(OpCodes.Ldc_R4,1f),
             Instruction.Create(OpCodes.Ble_Un_S,end),Instruction.Create(OpCodes.Ldc_R4,1f),Instruction.Create(OpCodes.Ret),end,Instruction.Create(OpCodes.Ret));
        var root=New("Root",2);root.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));var ld=Instruction.Create(OpCodes.Ldloc_0);
        Emit(root,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldarg_0),
             Instruction.Create(OpCodes.Sub),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Call,callee),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Add),
             Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld),ld,Instruction.Create(OpCodes.Ret));
        // Positive three-argument and negative four-argument authored fixtures.
        var root3=New("RootThree",3);root3.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));var ld3=Instruction.Create(OpCodes.Ldloc_0);
        Emit(root3,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldarg_0),
             Instruction.Create(OpCodes.Sub),Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Call,callee),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Add),
             Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld3),ld3,Instruction.Create(OpCodes.Ret));
        var root4=New("RootFour",4);root4.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));var ld4=Instruction.Create(OpCodes.Ldloc_0);
        Emit(root4,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldarg_3),
             Instruction.Create(OpCodes.Sub),Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Call,callee),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Add),
             Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br_S,ld4),ld4,Instruction.Create(OpCodes.Ret));
        // Independently authored prefix fixtures. These are not original methods.
        var identity=New("Identity",1);Emit(identity,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        MethodDefinition Prefix(string name,int input,int output,MethodDefinition leaf,bool extra=false)
        {
            var m=New(name,3);
            Emit(m,Instruction.Create(OpCodes.Nop),Instruction.Create(OpCodes.Ldarg_S,m.Parameters[input]),
                Instruction.Create(OpCodes.Call,leaf),Instruction.Create(OpCodes.Starg_S,m.Parameters[output]));
            if(extra)Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Pop));
            Emit(m,Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Ret));
            return m;
        }
        Prefix("PrefixGood",2,2,callee);Prefix("PrefixWrongInput",1,2,callee);
        Prefix("PrefixWrongStore",2,1,callee);Prefix("PrefixWrongCall",2,2,identity);
        Prefix("PrefixExtra",2,2,callee,true);
        using var stream=new MemoryStream();asm.Write(stream);byte[] bytes=stream.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(bytes));using var pe=new PE.PEReader(new MemoryStream(bytes));
        var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);var td=parsed.MainModule.GetType("Fixtures.Target");
        var q=ReadScalarPartition(pe,reader,td.Methods.Single(m=>m.Name=="Root"));
        Check(q.Admission[3]==1&&q.Caller[3]==1&&q.CallerArgumentSlots==2);
        Check(q.Cases==169&&q.Passed==169&&q.CallerNodes==8&&q.CallerInstructions==8);
        var q3=ReadScalarPartition(pe,reader,td.Methods.Single(m=>m.Name=="RootThree"));
        Check(q3.Admission[3]==1&&q3.Caller[3]==1&&q3.CallerArgumentSlots==3);
        Check(q3.Cases==2197&&q3.Passed==2197&&q3.CallerNodes==8&&q3.CallerInstructions==8);
        Check(q3.Returns.SequenceEqual(q.Returns));
        var q4=ReadScalarPartition(pe,reader,td.Methods.Single(m=>m.Name=="RootFour"));
        Check(q4.Admission[3]==1&&q4.Caller[1]==1&&q4.CallerArgumentSlots==4);
        Check(q4.Cases==0&&q4.Passed==0&&q4.CallerNodes==8&&q4.CallerInstructions==8);
        var canonical=ReadRendererContract(pe,reader,td.Methods.Single(m=>m.Name=="RootThree"));
        Check(canonical.Shape[1]==1&&canonical.MatchedChannels==1&&canonical.Prefix.SequenceEqual(new int[6]));
        Check(ReadRendererContract(pe,reader,td.Methods.Single(m=>m.Name=="Root")).Shape[0]==1);
        Check(ReadRendererContract(pe,reader,td.Methods.Single(m=>m.Name=="RootFour")).Shape[0]==1);
        var ra=new EqNode(2,0,17);var rb=new EqNode(2,1,17);var rt=new EqNode(1,2,0);
        Check(RendererLerp(ra,rb,rt)==new EqNode(3,0,0,ra,new EqNode(5,0,0,new EqNode(4,0,0,rb,ra),rt)));
        Check(RendererLerp(ra,rb,rt)!=RendererLerp(rb,ra,rt));
        Check(RendererLerp(ra,rb,rt)!=RendererLerp(ra,new(2,1,18),rt));
        Check(canonical.Binding.Outcomes[1]==1&&canonical.Binding.Instructions==0);
        PrefixBinding ReadPrefix(string name)
        {
            var m=td.Methods.Single(x=>x.Name==name);
            return ProveRendererPrefix(pe,reader,m,m.Body.Instructions[m.Body.Instructions.Count-2],true);
        }
        var good=ReadPrefix("PrefixGood");
        Check(good.Outcomes[2]==1&&good.Calls==1&&good.Stores==1&&good.Instructions==4);
        Check(good.Symbols.SequenceEqual(results)&&good.Cases==13&&good.Passed==13);
        Check(ReadPrefix("PrefixWrongInput").Outcomes[3]==1);
        Check(ReadPrefix("PrefixWrongStore").Outcomes[3]==1);
        Check(ReadPrefix("PrefixWrongCall").Outcomes[3]==1);
        Check(ReadPrefix("PrefixExtra").Outcomes[3]==1);
        Console.WriteLine("GT_MANAGED_LIGHT_SCALAR_PARTITION_SELFTEST_PASS="+n);
    }
}
