// Independent count-only CFG census of the previously unresolved local load.
// Structural paths are not runtime paths. No values, identities or IL offsets.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class ArgumentProducers
{
    // outcome 0 not target; 1 unsupported/bound; 2 structurally unreachable;
    // 3 entry without store may reach; 4 one store with known category;
    // 5 multiple stores, same known category; 6 multiple known categories;
    // 7 at least one store has untraced operand.
    internal readonly record struct CfgResult(int Outcome,int Stores,int[] Origins,bool Entry);
    private const int CfgInstructionLimit=8192,CfgStoreLimit=256;
    private static CfgResult EmptyCfg(int outcome)=>new(outcome,0,new int[Kinds],false);
    private static List<int>[]? CfgEdges(MethodDefinition m,Instruction[] instructions)
    {
        if(m.Body.HasExceptionHandlers||instructions.Length==0||instructions.Length>CfgInstructionLimit)return null;
        var index=instructions.Select((i,n)=>(i,n)).ToDictionary(x=>x.i,x=>x.n);
        var edges=Enumerable.Range(0,instructions.Length).Select(_=>new List<int>()).ToArray();
        for(int n=0;n<instructions.Length;n++)
        {
            var i=instructions[n];var e=edges[n];
            bool Next(){if(n+1==instructions.Length)return false;e.Add(n+1);return true;}
            bool Target(Instruction t){if(!index.TryGetValue(t,out int k))return false;e.Add(k);return true;}
            switch(i.OpCode.FlowControl)
            {
                case FlowControl.Next:
                    if(!Next())return null;break;
                case FlowControl.Call:
                    if(i.OpCode.Code is not (Code.Call or Code.Callvirt or Code.Newobj)||!Next())return null;break;
                case FlowControl.Branch:
                    if(i.OpCode.Code is not (Code.Br or Code.Br_S)||i.Operand is not Instruction b||!Target(b))return null;
                    break;
                case FlowControl.Cond_Branch:
                    if(i.OpCode.Code==Code.Switch)
                    {
                        if(i.Operand is not Instruction[] targets||targets.Length>CfgInstructionLimit||targets.Any(t=>!Target(t)))return null;
                    }
                    else if(i.Operand is not Instruction c||!Target(c))return null;
                    if(!Next())return null;break;
                case FlowControl.Return:
                    if(i.OpCode.Code!=Code.Ret)return null;break;
                case FlowControl.Throw:
                    if(i.OpCode.Code!=Code.Throw)return null;break;
                default:return null;
            }
            if(e.Count>1)edges[n]=e.Distinct().ToList();
        }
        if(edges.Sum(e=>e.Count)>CfgInstructionLimit*8)return null;
        return edges;
    }
    private static CfgResult CfgLocal(MethodDefinition m,Instruction load,Action<Instruction>? unknown=null)
    {
        if(!m.HasBody||m.Body.HasExceptionHandlers||m.Body.Instructions.Count>CfgInstructionLimit)return EmptyCfg(1);
        int local=LocalIndex(load,false);
        if(local<0||local>=m.Body.Variables.Count||AddressExposed(m,local))return EmptyCfg(1);
        var instructions=m.Body.Instructions.ToArray();int target=Array.IndexOf(instructions,load);
        if(target<0)return EmptyCfg(1);
        // Reject invalid local instructions, including malformed explicit operands.
        foreach(var i in instructions)
        {
            if(i.OpCode.Name.StartsWith("stloc",StringComparison.Ordinal)&&LocalIndex(i,true)<0)return EmptyCfg(1);
            if(i.OpCode.Name.StartsWith("ldloc",StringComparison.Ordinal)&&i.OpCode.Code is not (Code.Ldloca or Code.Ldloca_S)&&LocalIndex(i,false)<0)return EmptyCfg(1);
            int slot=Math.Max(LocalIndex(i,true),LocalIndex(i,false));
            if(slot>=m.Body.Variables.Count)return EmptyCfg(1);
            if(i.Operand is VariableDefinition v&&(v.Index<0||v.Index>=m.Body.Variables.Count||!ReferenceEquals(v,m.Body.Variables[v.Index])))return EmptyCfg(1);
        }
        var edges=CfgEdges(m,instructions);if(edges is null)return EmptyCfg(1);
        var reach=new HashSet<int>();var work=new Stack<int>();work.Push(0);
        while(work.Count>0)
        {
            int i=work.Pop();if(!reach.Add(i))continue;
            foreach(int j in edges[i])work.Push(j);
        }
        if(!reach.Contains(target))return EmptyCfg(2);
        var predecessors=Enumerable.Range(0,instructions.Length).Select(_=>new List<int>()).ToArray();
        foreach(int i in reach)foreach(int j in edges[i])predecessors[j].Add(i);
        var visited=new HashSet<int>();var stores=new HashSet<int>();bool entry=target==0;
        foreach(int i in predecessors[target])work.Push(i);
        // Reverse structural reaching definitions; each path stops at its nearest store.
        while(work.Count>0)
        {
            int i=work.Pop();if(!visited.Add(i))continue;
            if(LocalIndex(instructions[i],true)==local)
            {stores.Add(i);if(stores.Count>CfgStoreLimit)return EmptyCfg(1);continue;}
            if(i==0)entry=true;
            foreach(int j in predecessors[i])work.Push(j);
        }
        var origins=new int[Kinds];var leaders=Leaders(m);
        foreach(int i in stores)
        {
            int budget=ScanLimit;
            var producer=Find(instructions[i],leaders,ref budget);
            int k=producer is null?0:Kind(producer);
            if(k==8&&producer is not null)k=TraceLocal(m,producer,leaders,ref budget,0).terminal;
            if(k<0||k>=Kinds||k==8)throw new InvalidOperationException("cfg_origin");
            origins[k]++;
            if(k==0)unknown?.Invoke(instructions[i]);
        }
        int outcome=entry?3:stores.Count==0||origins[0]>0?7:stores.Count==1?4:
            origins.Count(k=>k>0)==1?5:6;
        return new(outcome,stores.Count,origins,entry);
    }
    internal static CfgResult AnalyzeCfg(MethodDefinition m,Instruction sink,Result prior)
    {
        if(prior!=new Result(3,8,0,2))return EmptyCfg(0);
        if(!Sink(sink)||!m.HasBody||m.Body.HasExceptionHandlers)return EmptyCfg(1);
        var leaders=Leaders(m);int budget=ScanLimit;
        var load=Find(sink,leaders,ref budget);
        return load is null?EmptyCfg(1):CfgLocal(m,load);
    }
    internal static void CfgSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("CfgFixtures",new Version(1,0)),"CfgFixtures",ModuleKind.Dll);
        var mod=a.MainModule;var t=new TypeDefinition("Fixtures","Cfg",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        var sink=new MethodReference("Sink",mod.TypeSystem.Void,t){HasThis=false};sink.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        var field=new FieldReference("Field",mod.TypeSystem.Single,t);
        var value=new MethodReference("Value",mod.TypeSystem.Single,t){HasThis=false};
        int n=0;
        Instruction N()=>Instruction.Create(OpCodes.Ldc_R4,1f);
        Instruction S()=>Instruction.Create(OpCodes.Stloc_0);
        Instruction L()=>Instruction.Create(OpCodes.Ldloc_0);
        Instruction B(Instruction x)=>Instruction.Create(OpCodes.Br,x);
        Instruction C(Instruction x)=>Instruction.Create(OpCodes.Brtrue,x);
        Instruction A()=>Instruction.Create(OpCodes.Ldarg_0);
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        void Check(Func<MethodDefinition,Instruction,Instruction[]> build,int outcome,int stores,int[] kinds,bool entry=false,bool direct=false)
        {
            n++;
            var m=new MethodDefinition("Test"+n,MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
            t.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Boolean));m.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));
            var load=L();var call=Instruction.Create(OpCodes.Call,sink);
            foreach(var i in build(m,load))m.Body.GetILProcessor().Append(i);
            m.Body.GetILProcessor().Append(load);m.Body.GetILProcessor().Append(call);m.Body.GetILProcessor().Append(R());
            var q=direct?CfgLocal(m,load):AnalyzeCfg(m,call,Analyze(m,call));
            if(q.Outcome!=outcome||q.Stores!=stores||q.Entry!=entry||q.Origins.Sum()!=stores||
                !q.Origins.SequenceEqual(Enumerable.Range(0,Kinds).Select(k=>kinds.Count(v=>v==k))))
            {Console.Error.WriteLine("GT_MANAGED_LIGHT_CFG_SELFTEST_FAILED="+n);throw new InvalidOperationException("cfg_selftest");}
        }
        Check((m,l)=>new[]{N(),S(),B(l)},4,1,new[]{2});
        Check((m,l)=>{var v=Instruction.Create(OpCodes.Ldsfld,field);return new[]{A(),C(v),N(),S(),B(l),v,S(),B(l)};},6,2,new[]{2,5});
        Check((m,l)=>{var v=N();return new[]{A(),C(v),N(),S(),B(l),v,S(),B(l)};},5,2,new[]{2,2});
        Check((m,l)=>new[]{A(),C(l),N(),S(),B(l)},3,1,new[]{2},true);
        Check((m,l)=>new[]{B(l),N(),S(),B(l)},3,0,Array.Empty<int>(),true);
        Check((m,l)=>new[]{R(),N(),S(),B(l)},2,0,Array.Empty<int>());
        Check((m,l)=>{var loop=A();return new[]{N(),S(),B(loop),loop,C(loop),B(l)};},4,1,new[]{2});
        Check((m,l)=>{var loop=A();return new[]{B(loop),loop,C(loop),B(l)};},3,0,Array.Empty<int>(),true);
        Check((m,l)=>{var v=Instruction.Create(OpCodes.Call,value);return new[]{A(),C(v),N(),S(),B(l),v,S(),B(l)};},6,2,new[]{2,6});
        Check((m,l)=>new[]{N(),S(),N(),S(),B(l)},4,1,new[]{2});
        Check((m,l)=>new[]{N(),B(S())},1,0,Array.Empty<int>(),direct:true);
        Check((m,l)=>new[]{N(),S(),Instruction.Create(OpCodes.Ldloca,m.Body.Variables[0]),Instruction.Create(OpCodes.Pop),B(l)},1,0,Array.Empty<int>(),direct:true);
        Check((m,l)=>new[]{N(),Instruction.Create(OpCodes.Dup),S(),Instruction.Create(OpCodes.Pop),B(l)},7,1,new[]{0});
        Check((m,l)=>{var v=N();return new[]{Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Switch,new[]{v,v}),N(),S(),B(l),v,S(),B(l)};},5,2,new[]{2,2});
        Check((m,l)=>new[]{N(),S()},0,0,Array.Empty<int>());
        Check((m,l)=>{m.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally));return new[]{N(),S(),B(l)};},1,0,Array.Empty<int>(),direct:true);
        Console.WriteLine("GT_MANAGED_LIGHT_CFG_SELFTEST_PASS="+n);
    }
}
