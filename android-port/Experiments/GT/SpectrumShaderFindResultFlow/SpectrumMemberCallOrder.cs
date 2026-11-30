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
    internal sealed record AncestorRow(string Pass,int WriterAncestorMethods,int ConsumerAncestorMethods,
        int CommonAncestorMethods,int? MinimumCombinedDepth,int ClosestCommonAncestors,
        int DistinctTopCallPairs,int SameTopCallPairs,Dictionary<string,int> TopCallRelations,int ReverseReachablePairs);
    internal sealed record AncestorReport(int MaxDepth,AncestorRow[] Rows,bool DirectEdgesOnly,bool OriginalRuntimeExecutionOrderVerified);
    private sealed record Route(MethodDefinition Ancestor,int Depth,int TopIndex,MethodDefinition[] Chain);
    private static Route[] Routes(MethodDefinition start,Dictionary<MethodDefinition,Hit[]> reverse,int maxDepth){
        var all=new List<Route>();var q=new Queue<Route>();q.Enqueue(new(start,0,-1,new[]{start}));
        while(q.Count!=0){
            var a=q.Dequeue();if(a.Depth==maxDepth||!reverse.TryGetValue(a.Ancestor,out var incoming))continue;
            foreach(var e in incoming){
                if(a.Chain.Contains(e.Caller))continue;
                var route=new Route(e.Caller,a.Depth+1,e.Index,a.Chain.Append(e.Caller).ToArray());
                all.Add(route);q.Enqueue(route);if(all.Count>4096)throw new InvalidOperationException("member_ancestor_budget");
            }
        }
        return all.ToArray();
    }
    internal static AncestorReport Ancestors(MethodDefinition[] methods,MethodDefinition setter,
        (MethodDefinition Method,int Index,string Pass)[] passes){
        const int maxDepth=4;
        var targets=passes.Where(p=>p.Pass is "pass_2" or "pass_5").OrderBy(p=>p.Pass,StringComparer.Ordinal).ToArray();
        if(targets.Length!=2)throw new InvalidOperationException("member_ancestor_scope");
        var roots=targets.Select(p=>p.Method).Append(setter).ToHashSet();
        var reverse=new Dictionary<MethodDefinition,Hit[]>();
        var frontier=roots;
        for(int depth=0;depth<maxDepth&&frontier.Count>0;depth++){
            var hits=Calls(methods,frontier).Where(h=>h.ExactDispatch).ToArray();
            foreach(var g in hits.GroupBy(h=>h.Callee))reverse[g.Key]=g.ToArray();
            foreach(var m in frontier)if(!reverse.ContainsKey(m))reverse[m]=Array.Empty<Hit>();
            frontier=hits.Select(h=>h.Caller).Where(m=>!reverse.ContainsKey(m)).ToHashSet();
            if(reverse.Count>4096||frontier.Count>4096)throw new InvalidOperationException("member_ancestor_frontier_budget");
        }
        var writer=Routes(setter,reverse,maxDepth);var rows=new List<AncestorRow>();
        foreach(var p in targets){
            var reader=Routes(p.Method,reverse,maxDepth);
            var common=writer.Select(a=>a.Ancestor).Intersect(reader.Select(a=>a.Ancestor)).ToArray();
            var wg=writer.GroupBy(a=>a.Ancestor).ToDictionary(g=>g.Key,g=>g.ToArray());
            var rg=reader.GroupBy(a=>a.Ancestor).ToDictionary(g=>g.Key,g=>g.ToArray());
            int? min=common.Length==0?null:common.Min(m=>wg[m].Min(a=>a.Depth)+rg[m].Min(a=>a.Depth));
            var closest=common.Where(m=>wg[m].Min(a=>a.Depth)+rg[m].Min(a=>a.Depth)==min).ToArray();
            var groups=new Dictionary<string,int>();int same=0,distinct=0,back=0;
            foreach(var m in closest){
                // Unique closest divergent top-level call sites; do not conflate nested callees with runtime order.
                var pairs=wg[m].SelectMany(a=>rg[m].Where(d=>a.Depth+d.Depth==min).Select(d=>(a.TopIndex,d.TopIndex))).Distinct().ToArray();
                foreach(var (a,d) in pairs){
                    if(same+distinct>=4096)throw new InvalidOperationException("member_ancestor_pairs_budget");
                    if(a==d){same++;continue;}
                    distinct++;var rel=SpectrumMemberValueFlow.Rel(m,a,(m,d,p.Pass));
                    groups[rel.Relation]=groups.GetValueOrDefault(rel.Relation)+1;if(rel.BlitCanReachSetter)back++;
                }
            }
            rows.Add(new(p.Pass,wg.Count,rg.Count,common.Length,min,closest.Length,distinct,same,groups,back));
        }
        return new(maxDepth,rows.ToArray(),true,false);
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
        var wrap=Make("Wrapper",C(setter),R());
        var top=Make("Top",C(wrap),C(p2),C(p5),R());
        var ar=Ancestors(new[]{setter,p2,p5,wrap,top},setter,pass);
        Need(ar.Rows.All(x=>x.MinimumCombinedDepth==3&&x.ClosestCommonAncestors==1&&x.DistinctTopCallPairs==1&&
            x.TopCallRelations.GetValueOrDefault("setter_dominates_blit")==1));
        Console.WriteLine("GT_MEMBER_ANCESTOR_ORDER_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_DIRECT_CALL_ORDER_CONTROLS_PASS");
    }
}
