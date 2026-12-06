// Authored, deliberately bounded, intrablock IL operand-origin diagnostic.
// Counts only: never resolves a runtime setter, executes IL, or reports values,
// field/method/local identifiers, offsets, or scene association.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class ArgumentProducers
{
    internal const int Kinds=10;
    // 0 unknown, 1 null, 2 number, 3 string, 4 argument, 5 field,
    // 6 call result, 7 construction, 8 local, 9 other fixed one-value instruction.
    // Boundary: 0 unsupported sink, 1 EH unsupported, 2 leader/no prior, 3 intrablock.
    // Local: 0 not local, 1 traced terminal, 2 no store in block,
    // 3 address exposed, 4 unsupported or bounded.
    internal readonly record struct Result(int Boundary,int Direct,int Terminal,int Local);
    private const int ScanLimit=96,DepthLimit=32,LocalLimit=8;
    private static bool Sink(Instruction i)=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference m
        &&!m.HasThis&&!m.ExplicitThis&&m.Parameters.Count==1&&m.ReturnType.MetadataType==MetadataType.Void
        &&m.CallingConvention==MethodCallingConvention.Default&&m is not MethodSpecification;
    private static HashSet<Instruction> Leaders(MethodDefinition m)
    {
        var body=m.Body.Instructions;var all=body.ToHashSet();var leaders=new HashSet<Instruction>();
        if(body.Count>0)leaders.Add(body[0]);
        foreach(var i in body)
        {
            if(i.Operand is Instruction target)
            { if(!all.Contains(target))throw new InvalidOperationException("producer_target");leaders.Add(target); }
            if(i.Operand is Instruction[] targets)
                foreach(var t in targets)
                { if(!all.Contains(t))throw new InvalidOperationException("producer_target");leaders.Add(t); }
            if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw)
                if(i.Next is not null)leaders.Add(i.Next);
        }
        return leaders;
    }
    private static int LocalIndex(Instruction i,bool store)
    {
        int n=i.OpCode.Code switch
        {
            Code.Ldloc_0 when !store=>0,Code.Ldloc_1 when !store=>1,Code.Ldloc_2 when !store=>2,Code.Ldloc_3 when !store=>3,
            Code.Stloc_0 when store=>0,Code.Stloc_1 when store=>1,Code.Stloc_2 when store=>2,Code.Stloc_3 when store=>3,
            Code.Ldloc or Code.Ldloc_S when !store&&i.Operand is VariableDefinition v=>v.Index,
            Code.Stloc or Code.Stloc_S when store&&i.Operand is VariableDefinition v=>v.Index,
            _=>-1
        };
        return n;
    }
    private static bool AddressExposed(MethodDefinition m,int local)
    {
        foreach(var i in m.Body.Instructions)
            if(i.OpCode.Code is Code.Ldloca or Code.Ldloca_S)
                if(i.Operand is not VariableDefinition v||v.Index==local||v.Index<0||v.Index>=m.Body.Variables.Count)return true;
        return false;
    }
    private static bool Effects(Instruction i,out int pops,out int pushes)
    {
        pops=pushes=0;
        if(i.OpCode.FlowControl is not (FlowControl.Next or FlowControl.Call))return false;
        if(i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj)
        {
            if(i.Operand is not MethodReference m||m.ExplicitThis||((int)m.CallingConvention&15)==5||m.Parameters.Count>DepthLimit)return false;
            if(i.OpCode.Code==Code.Callvirt&&!m.HasThis)return false;
            if(i.OpCode.Code==Code.Newobj)
            {
                if(!m.HasThis||m.Name!=".ctor"||m.ReturnType.MetadataType!=MetadataType.Void)return false;
                pops=m.Parameters.Count;pushes=1;return true;
            }
            pops=m.Parameters.Count+(m.HasThis?1:0);pushes=m.ReturnType.MetadataType==MetadataType.Void?0:1;return true;
        }
        if(i.OpCode.FlowControl==FlowControl.Call)return false;
        var pop=i.OpCode.StackBehaviourPop.ToString().ToLowerInvariant();
        if(pop!="pop0")
        {
            var parts=pop.Split('_');
            if(parts.Length>3||parts.Any(p=>p is not ("pop1" or "popi" or "popi8" or "popr4" or "popr8" or "popref")))return false;
            pops=parts.Length;
        }
        pushes=i.OpCode.StackBehaviourPush.ToString().ToLowerInvariant() switch
        {
            "push0"=>0,"push1" or "pushi" or "pushi8" or "pushr4" or "pushr8" or "pushref"=>1,_=>-1
        };
        // Dup/multiple pushes, variable effects and prefixes are never guessed.
        return pushes>=0;
    }
    private static int Kind(Instruction i)=>i.OpCode.Code switch
    {
        Code.Ldnull=>1,
        Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_M1 or Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8=>2,
        Code.Ldstr=>3,
        Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3=>4,
        Code.Ldfld or Code.Ldsfld=>5,
        Code.Call or Code.Callvirt=>6,
        Code.Newobj=>7,
        Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3=>8,
        Code.Ldloca or Code.Ldloca_S or Code.Ldarga or Code.Ldarga_S or Code.Ldflda or Code.Ldsflda=>0,
        _=>9
    };
    private static Instruction? Find(Instruction before,HashSet<Instruction> leaders,ref int budget)
    {
        int depth=0;var cursor=before;
        while(budget>0&&!leaders.Contains(cursor)&&cursor.Previous is Instruction p)
        {
            budget--;
            if(!Effects(p,out int pops,out int pushes))return null;
            if(pushes==1&&depth==0)return Kind(p)==0?null:p;
            depth=depth-pushes+pops;
            if(depth<0||depth>DepthLimit)return null;
            cursor=p;
        }
        return null;
    }
    private static (int terminal,int localState) TraceLocal(MethodDefinition m,Instruction load,HashSet<Instruction> leaders,ref int budget,int chain)
    {
        if(chain>=LocalLimit)return(0,4);
        int local=LocalIndex(load,false);
        if(local<0||local>=m.Body.Variables.Count)return(0,4);
        if(AddressExposed(m,local))return(0,3);
        var cursor=load;
        while(budget>0&&!leaders.Contains(cursor)&&cursor.Previous is Instruction p)
        {
            budget--;
            if(LocalIndex(p,true)==local)
            {
                var producer=Find(p,leaders,ref budget);
                if(producer is null)return(0,4);
                int k=Kind(producer);
                if(k==8)return TraceLocal(m,producer,leaders,ref budget,chain+1);
                return k==0?(0,4):(k,1);
            }
            cursor=p;
        }
        return budget==0?(0,4):(0,2);
    }
    internal static Result Analyze(MethodDefinition method,Instruction sink)
    {
        if(!Sink(sink)||!method.HasBody||!method.Body.Instructions.Contains(sink))return new(0,0,0,0);
        if(method.Body.HasExceptionHandlers)return new(1,0,0,0);
        var leaders=Leaders(method);
        if(leaders.Contains(sink)||sink.Previous is null)return new(2,0,0,0);
        int budget=ScanLimit;
        var producer=Find(sink,leaders,ref budget);
        if(producer is null)return new(3,0,0,0);
        int direct=Kind(producer);
        if(direct!=8)return new(3,direct,direct,0);
        var (terminal,state)=TraceLocal(method,producer,leaders,ref budget,0);
        return new(3,direct,terminal,state);
    }
    internal static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ProducerFixtures",new Version(1,0)),"ProducerFixtures",ModuleKind.Dll);
        var mod=a.MainModule;var type=new TypeDefinition("Fixtures","Scope",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
        var setter=new MethodReference("Sink",mod.TypeSystem.Void,type){HasThis=false};
        setter.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        var value=new MethodReference("Value",mod.TypeSystem.Single,type){HasThis=false};
        var side=new MethodReference("Side",mod.TypeSystem.Void,type){HasThis=false};
        side.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        var field=new FieldReference("Value",mod.TypeSystem.Single,type);
        int n=0;
        void Check(Func<MethodDefinition,Instruction,Instruction[]> build,Result expected,bool eh=false,bool wrong=false)
        {
            n++;
            var m=new MethodDefinition("Test"+n,MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
            type.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
            m.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));m.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));
            var sink=Instruction.Create(OpCodes.Call,wrong?side:setter);
            if(wrong)sink=Instruction.Create(OpCodes.Call,value);
            var body=build(m,sink);
            foreach(var i in body)m.Body.GetILProcessor().Append(i);
            m.Body.GetILProcessor().Append(sink);m.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
            if(eh)m.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally));
            if(Analyze(m,sink)!=expected){Console.Error.WriteLine("GT_MANAGED_LIGHT_PRODUCER_SELFTEST_FAILED="+n);throw new InvalidOperationException("producer_selftest");}
        }
        Instruction N()=>Instruction.Create(OpCodes.Ldc_R4,1f);
        Check((m,s)=>new[]{N()},new(3,2,2,0));
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldnull)},new(3,1,1,0));
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldstr,"authored")},new(3,3,3,0));
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldarg_0)},new(3,4,4,0));
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldsfld,field)},new(3,5,5,0));
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Call,value)},new(3,6,6,0));
        Check((m,s)=>new[]{N(),N(),Instruction.Create(OpCodes.Add)},new(3,9,9,0));
        Check((m,s)=>new[]{N(),N(),Instruction.Create(OpCodes.Call,side),Instruction.Create(OpCodes.Nop)},new(3,2,2,0));
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0)},new(3,8,2,1));
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Stloc_1),Instruction.Create(OpCodes.Ldloc_1)},new(3,8,2,1));
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldsfld,field),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0)},new(3,8,5,1));
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Ldloc_0)},new(3,8,0,2));
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloca,m.Body.Variables[0]),Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Ldloc_0)},new(3,8,0,3));
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Dup)},new(3,0,0,0));
        Check((m,s)=>new[]{N(),Instruction.Create(OpCodes.Br,s)},new(2,0,0,0));
        Check((m,s)=>{var ld=Instruction.Create(OpCodes.Ldloc_0);return new[]{N(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br,ld),ld};},new(3,8,0,2));
        Check((m,s)=>new[]{N()},new(1,0,0,0),eh:true);
        Check((m,s)=>new[]{N()},new(0,0,0,0),wrong:true);
        Check((m,s)=>new[]{N()}.Concat(Enumerable.Range(0,97).Select(_=>Instruction.Create(OpCodes.Nop))).ToArray(),new(3,0,0,0));
        var ctor=new MethodReference(".ctor",mod.TypeSystem.Void,type){HasThis=true};
        Check((m,s)=>new[]{Instruction.Create(OpCodes.Newobj,ctor)},new(3,7,7,0));
        Console.WriteLine("GT_MANAGED_LIGHT_PRODUCER_SELFTEST_PASS="+n);
    }
}
