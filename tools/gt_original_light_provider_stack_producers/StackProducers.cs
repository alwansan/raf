// Conservative structural stack-origin refinement of only prior unknown stores.
// Authenticated private input; categories and counts only, not execution or values.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class ArgumentProducers
{
    private const int StackStateLimit=2048,StackPathLimit=128;
    // 0 unsupported/bounded/cyclic, 1 entry before producer, 2 all structural
    // origins share a category, 3 multiple categories, 4 unknown category.
    internal readonly record struct StackOrigin(int Outcome,int[] Categories,int States);
    internal sealed record StackSummary(CfgResult Prior,List<StackOrigin> Unknown);
    private static StackOrigin EmptyStack(int outcome)=>new(outcome,new int[Kinds],0);
    private static bool StackStep(Instruction i,int depth,out int next,out int origin)
    {
        next=depth;origin=0;
        if(depth<0||depth>DepthLimit)return false;
        // Both outputs of dup refer to the same input. Deeper slots move by one.
        if(i.OpCode.Code==Code.Dup){next=depth<=1?0:depth-1;return true;}
        if(i.OpCode.Code==Code.Nop||i.OpCode.Code is Code.Br or Code.Br_S)return true;
        if(i.OpCode.FlowControl==FlowControl.Cond_Branch)
        {
            // The CFG already verified targets. Only known conditional effects.
            int pop=i.OpCode.StackBehaviourPop switch
            {
                StackBehaviour.Popi=>1,
                StackBehaviour.Pop1=>1,
                StackBehaviour.Pop1_pop1=>2,
                StackBehaviour.Popi_popi=>2,
                StackBehaviour.Popref_pop1=>2,
                StackBehaviour.Popref_popi=>2,
                _=>-1
            };
            if(pop<0)return false;
            next=depth+pop;return next<=DepthLimit;
        }
        if(!Effects(i,out int pops,out int pushes))return false;
        if(pushes==1&&depth==0)
        {
            origin=Kind(i);
            if(origin==0)return false;
            next=-1;return true;
        }
        next=depth-pushes+pops;
        return next>=0&&next<=DepthLimit;
    }
    private static StackOrigin TraceStack(MethodDefinition m,Instruction store)
    {
        if(!m.HasBody||m.Body.HasExceptionHandlers||m.Body.Instructions.Count>CfgInstructionLimit)return EmptyStack(0);
        var ins=m.Body.Instructions.ToArray();int at=Array.IndexOf(ins,store);
        if(at<0||LocalIndex(store,true)<0)return EmptyStack(0);
        var edges=CfgEdges(m,ins);if(edges is null)return EmptyStack(0);
        var reach=new HashSet<int>();var work=new Stack<int>();work.Push(0);
        while(work.Count>0)
        {
            int n=work.Pop();if(!reach.Add(n))continue;
            foreach(int j in edges[n])work.Push(j);
        }
        if(!reach.Contains(at))return EmptyStack(0);
        var pred=Enumerable.Range(0,ins.Length).Select(_=>new List<int>()).ToArray();
        foreach(int i in reach)foreach(int j in edges[i])pred[j].Add(i);
        var active=new HashSet<(int,int)>();var done=new HashSet<(int,int)>();
        var origins=new Dictionary<int,int>();bool entry=false,unsupported=false,unknown=false;
        var leaders=Leaders(m);
        // State is (instruction whose incoming stack is queried, depth from top).
        // Bound recursion independently of visited-state count. Cycle is inconclusive.
        void Visit(int n,int depth,int level)
        {
            if(unsupported)return;
            var k=(n,depth);
            if(level>StackPathLimit||depth<0||depth>DepthLimit||active.Contains(k)){unsupported=true;return;}
            if(done.Contains(k))return;
            if(done.Count+active.Count>=StackStateLimit){unsupported=true;return;}
            active.Add(k);
            if(n==0)entry=true;
            foreach(int j in pred[n])
            {
                if(!StackStep(ins[j],depth,out int next,out int kind)){unsupported=true;break;}
                if(next<0)
                {
                    // A local load is not a terminal source: keep unknown unless
                    // the pre-existing conservative same-block local trace succeeds.
                    if(kind==8)
                    {
                        int budget=ScanLimit;
                        kind=TraceLocal(m,ins[j],leaders,ref budget,0).terminal;
                    }
                    if(kind<=0||kind==8){unknown=true;continue;}
                    if(origins.TryGetValue(j,out int old)&&old!=kind){unsupported=true;break;}
                    origins[j]=kind;
                }
                else Visit(j,next,level+1);
                if(unsupported)break;
            }
            active.Remove(k);done.Add(k);
        }
        Visit(at,0,0);
        var counts=new int[Kinds];
        foreach(int k in origins.Values)counts[k]++;
        int outcome=unsupported?0:entry?1:unknown||origins.Count==0?4:counts.Count(x=>x>0)==1?2:3;
        // Partial categories remain diagnostic even when a path is unsupported.
        return new(outcome,counts,done.Count);
    }
    internal static StackSummary AnalyzeStack(MethodDefinition m,Instruction sink,Result prior)
    {
        var unknown=new List<StackOrigin>();
        if(prior!=new Result(3,8,0,2))return new(EmptyCfg(0),unknown);
        if(!Sink(sink)||!m.HasBody||m.Body.HasExceptionHandlers)return new(EmptyCfg(1),unknown);
        var leaders=Leaders(m);int budget=ScanLimit;
        var load=Find(sink,leaders,ref budget);
        if(load is null)return new(EmptyCfg(1),unknown);
        var cfg=CfgLocal(m,load,i=>unknown.Add(TraceStack(m,i)));
        if(cfg.Origins[0]!=unknown.Count)throw new InvalidOperationException("stack_unknown_population");
        return new(cfg,unknown);
    }
    internal static void StackSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("StackFixtures",new Version(1,0)),"StackFixtures",ModuleKind.Dll);
        var mod=a.MainModule;var t=new TypeDefinition("Fixtures","Stack",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        var field=new FieldReference("F",mod.TypeSystem.Single,t);
        var value=new MethodReference("V",mod.TypeSystem.Single,t){HasThis=false};
        int n=0;
        Instruction N()=>Instruction.Create(OpCodes.Ldc_R4,1f);
        Instruction A()=>Instruction.Create(OpCodes.Ldarg_0);
        Instruction B(Instruction x)=>Instruction.Create(OpCodes.Br,x);
        Instruction C(Instruction x)=>Instruction.Create(OpCodes.Brtrue,x);
        Instruction D()=>Instruction.Create(OpCodes.Dup);
        Instruction P()=>Instruction.Create(OpCodes.Pop);
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        void Check(Func<MethodDefinition,Instruction,Instruction[]> build,int outcome,int[] kinds)
        {
            n++;
            var m=new MethodDefinition("Test"+n,MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
            t.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Boolean));m.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));
            var s=Instruction.Create(OpCodes.Stloc_0);
            foreach(var i in build(m,s))m.Body.GetILProcessor().Append(i);
            m.Body.GetILProcessor().Append(s);m.Body.GetILProcessor().Append(R());
            var q=TraceStack(m,s);
            if(q.Outcome!=outcome||(outcome!=0&&!q.Categories.SequenceEqual(Enumerable.Range(0,Kinds).Select(k=>kinds.Count(v=>v==k)))))
            {Console.Error.WriteLine("GT_MANAGED_LIGHT_STACK_SELFTEST_FAILED="+n);throw new InvalidOperationException("stack_selftest");}
        }
        Check((m,s)=>new[]{N()},2,new[]{2});
        Check((m,s)=>new[]{N(),B(s)},2,new[]{2});
        Check((m,s)=>new[]{N(),D(),P(),B(s)},2,new[]{2});
        Check((m,s)=>new[]{N(),N(),D(),P(),P(),B(s)},2,new[]{2});
        Check((m,s)=>{var f=Instruction.Create(OpCodes.Ldsfld,field);return new[]{A(),C(f),N(),B(s),f,B(s)};},3,new[]{2,5});
        Check((m,s)=>{var v=N();return new[]{A(),C(v),N(),B(s),v,B(s)};},2,new[]{2,2});
        Check((m,s)=>new[]{N(),A(),C(s),B(s)},2,new[]{2});
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Call,value),B(s)},2,new[]{6});
        Check((m,s)=>new[]{B(s)},1,Array.Empty<int>());
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldloc_0),B(s)},4,Array.Empty<int>());
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),B(s)},2,new[]{2});
        Check((m,s)=>{var loop=Instruction.Create(OpCodes.Nop);return new[]{N(),B(loop),loop,A(),C(loop),B(s)};},0,new[]{2});
        Check((m,s)=>new[]{R(),N(),B(s)},0,Array.Empty<int>());
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldloca,m.Body.Variables[0]),B(s)},0,Array.Empty<int>());
        Check((m,s)=>new[]{N()}.Concat(Enumerable.Range(0,129).Select(_=>Instruction.Create(OpCodes.Nop))).ToArray(),0,Array.Empty<int>());
        Check((m,s)=>{var v=N();return new[]{Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Switch,new[]{v,v}),N(),B(s),v,B(s)};},2,new[]{2,2});
        Console.WriteLine("GT_MANAGED_LIGHT_STACK_SELFTEST_PASS="+n);
    }
}
