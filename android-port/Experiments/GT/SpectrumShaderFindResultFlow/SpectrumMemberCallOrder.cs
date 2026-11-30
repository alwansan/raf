// Exact same-module direct calls only; no guessed interprocedural runtime ordering.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumMemberCallOrder
{
    private sealed record Hit(MethodDefinition Caller,int Index,MethodDefinition Callee,bool ExactDispatch);
    internal sealed record Row(string Pass,int SetterMethodDirectCalls,int ConsumerMethodDirectCalls,
        int SetterMethodVirtualCandidates,int ConsumerMethodVirtualCandidates,int SharedDirectCallerMethods,
        int SharedDirectCallerSitePairs,Dictionary<string,int> SetterCallToConsumerCallRelations,
        int ConsumerCallCanReachSetterCallPairs);
    internal sealed record Report(Row[] Rows,bool DirectCallSitesOnly,bool OriginalRuntimeExecutionOrderVerified);
    private static Hit[] Calls(MethodDefinition[] methods,HashSet<MethodDefinition> targets){
        var result=new List<Hit>();
        foreach(var m in methods){
            var il=m.Body.Instructions;
            for(int i=0;i<il.Count;i++){
                if(il[i].OpCode.Code is not(Code.Call or Code.Callvirt)||il[i].Operand is not MethodReference c)continue;
                var d=SpectrumMemberValueFlow.OwnMethod(c,m.Module);
                if(d==null||!targets.Contains(d))continue;
                bool exact=il[i].OpCode.Code==Code.Call||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed;
                result.Add(new(m,i,d,exact));
                if(result.Count>4096)throw new InvalidOperationException("member_call_order_budget");
            }
        }
        return result.ToArray();
    }
    internal static Report Inspect(MethodDefinition[] methods,MethodDefinition setter,
        (MethodDefinition Method,int Index,string Pass)[] passes){
        var target=passes.Where(p=>p.Pass is "pass_2" or "pass_5").OrderBy(p=>p.Pass,StringComparer.Ordinal).ToArray();
        if(target.Length!=2||target.Select(p=>p.Pass).Distinct().Count()!=2||target.Any(p=>p.Method==setter))
            throw new InvalidOperationException("member_call_order_scope");
        var calls=Calls(methods,target.Select(p=>p.Method).Append(setter).ToHashSet());
        var writes=calls.Where(c=>c.Callee==setter).ToArray();
        var rows=new List<Row>();
        foreach(var p in target){
            var consumers=calls.Where(c=>c.Callee==p.Method).ToArray();
            var groups=new Dictionary<string,int>();int back=0,count=0;
            var common=writes.Where(c=>c.ExactDispatch).Select(c=>c.Caller).Intersect(
                consumers.Where(c=>c.ExactDispatch).Select(c=>c.Caller)).ToArray();
            foreach(var m in common)foreach(var a in writes.Where(c=>c.Caller==m&&c.ExactDispatch))
                foreach(var d in consumers.Where(c=>c.Caller==m&&c.ExactDispatch)){
                    if(++count>4096)throw new InvalidOperationException("member_call_pair_budget");
                    var rel=SpectrumMemberValueFlow.Rel(m,a.Index,(m,d.Index,p.Pass));
                    groups[rel.Relation]=groups.GetValueOrDefault(rel.Relation)+1;
                    if(rel.BlitCanReachSetter)back++;
                }
            rows.Add(new(p.Pass,writes.Count(c=>c.ExactDispatch),consumers.Count(c=>c.ExactDispatch),
                writes.Count(c=>!c.ExactDispatch),consumers.Count(c=>!c.ExactDispatch),common.Length,count,groups,back));
        }
        return new(rows.ToArray(),true,false);
    }
    internal static void SelfTest(){
        using var game=ModuleDefinition.CreateModule("AuthoredCallOrder",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        MethodDefinition Make(string name,params Instruction[] il){
            var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);t.Methods.Add(m);
            foreach(var i in il)m.Body.Instructions.Add(i);return m;
        }
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        Instruction C(MethodDefinition m)=>Instruction.Create(OpCodes.Call,m);
        void Need(bool b){if(!b)throw new InvalidOperationException("member_call_order_control");}
        var setter=Make("Setter",R());var p2=Make("P2",R());var p5=Make("P5",R());
        var caller=Make("Caller",C(setter),C(p2),C(p5),R());
        var pass=new[]{(p2,0,"pass_2"),(p5,0,"pass_5")};
        var a=Inspect(new[]{setter,p2,p5,caller},setter,pass);
        Need(a.Rows.All(r=>r.SharedDirectCallerMethods==1&&r.SharedDirectCallerSitePairs==1&&
            r.SetterCallToConsumerCallRelations.GetValueOrDefault("setter_dominates_blit")==1&&r.ConsumerCallCanReachSetterCallPairs==0));
        var reverse=Make("Reverse",C(p5),C(setter),R());
        var z=Inspect(new[]{setter,p2,p5,reverse},setter,pass);
        Need(z.Rows[0].SharedDirectCallerMethods==0&&z.Rows[1].SetterCallToConsumerCallRelations.GetValueOrDefault("no_setter_to_blit_path")==1&&
            z.Rows[1].ConsumerCallCanReachSetterCallPairs==1);
        Console.WriteLine("GT_MEMBER_DIRECT_CALL_ORDER_CONTROLS_PASS");
    }
}
