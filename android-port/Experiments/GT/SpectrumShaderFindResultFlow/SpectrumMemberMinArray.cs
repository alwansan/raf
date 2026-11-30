// Private, bounded census of the exact Mathf.Min(Int32[]) builder.
// No original literals, indices of IL instructions or private identifiers
// are emitted. A finite minimum domain requires a closed local builder;
// structural store observations alone never establish its complete value.
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class SpectrumMemberMinArray
{
    internal sealed record ElementRow(bool IndexResolved,bool WithinLength,string ValueOrigin,int FiniteCandidates,
        SpectrumMemberInputTrace.TraceReport ValueTrace);
    internal sealed record Report(string Status,int AllocationSites,int LengthCandidates,int? ElementCount,
        int ObservedElementStores,int UnknownIndexStores,int DistinctCoveredIndices,int UnmatchedElementStores,
        bool ClosedLocalBuilder,bool AllIndicesCovered,bool AllElementsFinite,int MinimumCandidateCount,
        bool AllMinimumCandidatesPositive,bool AllMinimumCandidatesPowerOfTwo,ElementRow[] Elements,
        SpectrumMemberFieldSources.Report? FieldSources,bool OriginalNumericValuesExported,bool OriginalRuntimeValueVerified);
    private static bool Observed(string s)=>s is "bounded_alternatives" or "eh_conservative_observed";
    private static SpectrumAllocationFinite.PrivateResult Inputs(MethodDefinition m,int index,AssemblyDefinition core){
        var il=m.Body.Instructions;
        var a=SpectrumAllocationFinite.InspectInputs(m,index,il[index],core);
        return Observed(a.Status)?a:SpectrumAllocationFinite.InspectInputs(m,index,il[index],core,true);
    }
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
        Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S
            when i.Operand is VariableDefinition v=>v.Index,_=>-1};
    private static bool Load(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool Save(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static bool ElementStore(Instruction i)=>i.OpCode.Code==Code.Stelem_I4||
        i.OpCode.Code==Code.Stelem_Any&&i.Operand is TypeReference t&&t.MetadataType==MetadataType.Int32;
    private static bool Count(string name,string zero,out int n){
        n=0;if(name==zero)return true;
        if(name is "Varpop" or "Varpush" or "PopAll")return false;
        n=name.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return n is >=1 and <=3;
    }
    // Token-based closed-builder check. Other values are opaque; any use of
    // the tracked array other than local aliasing/dup/element store is refused.
    // The interval cannot be entered halfway via a branch or EH boundary.
    private static bool Closed(MethodDefinition m,int allocation,int target,HashSet<int> observedStores){
        var il=m.Body.Instructions;
        if(target<=allocation||target-allocation>512)return false;
        var entries=new HashSet<Instruction>();
        foreach(var i in il){
            if(i.Operand is Instruction br)entries.Add(br);
            else if(i.Operand is Instruction[] branches)foreach(var x in branches)entries.Add(x);
        }
        foreach(var eh in m.Body.ExceptionHandlers)
            foreach(var x in new[]{eh.TryStart,eh.TryEnd,eh.HandlerStart,eh.HandlerEnd,eh.FilterStart})
                if(x!=null)entries.Add(x);
        var addressed=il.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
        var locals=new HashSet<int>();var stack=new List<bool>{true};var used=new HashSet<int>();
        bool[] Pop(int n){
            if(n<0||n>256)throw new InvalidOperationException("min_array_stack_bound");
            if(n>stack.Count)stack.InsertRange(0,Enumerable.Repeat(false,n-stack.Count));
            var a=stack.GetRange(stack.Count-n,n).ToArray();stack.RemoveRange(stack.Count-n,n);return a;
        }
        for(int j=allocation+1;j<target;j++){
            var i=il[j];var op=i.OpCode.Code;
            if(entries.Contains(i)||i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw||
                op is Code.Calli or Code.Jmp or Code.Leave or Code.Leave_S or Code.Endfinally or Code.Endfilter)return false;
            if(op==Code.Dup){var a=Pop(1)[0];stack.Add(a);stack.Add(a);continue;}
            if(Save(i)){
                int k=Local(i);bool v=Pop(1)[0];
                if(k<0||v&&addressed.Contains(k))return false;
                if(v)locals.Add(k);else locals.Remove(k);continue;
            }
            if(Load(i)){stack.Add(locals.Contains(Local(i)));continue;}
            if((op is Code.Ldloca or Code.Ldloca_S)&&locals.Contains(Local(i)))return false;
            if(ElementStore(i)){
                var a=Pop(3);
                if(a[1]||a[2])return false;
                if(a[0])used.Add(j);
                continue;
            }
            int pops,pushes;
            if(op is Code.Call or Code.Callvirt or Code.Newobj){
                if(i.Operand is not MethodReference c)return false;
                bool ctor=op==Code.Newobj;
                pops=c.Parameters.Count+(c.HasThis&&!ctor?1:0);
                pushes=ctor||c.ReturnType.MetadataType!=MetadataType.Void?1:0;
            }else if(!Count(i.OpCode.StackBehaviourPop.ToString(),"Pop0",out pops)||
                !Count(i.OpCode.StackBehaviourPush.ToString(),"Push0",out pushes))return false;
            if(pops>256||Pop(pops).Any(x=>x))return false;
            for(int k=0;k<pushes;k++)stack.Add(false);
            if(stack.Count>256)return false;
        }
        return !entries.Contains(il[target])&&stack.Count>0&&stack[^1]&&used.SetEquals(observedStores);
    }
    internal static Report Inspect(MethodDefinition m,int target,MethodReference call,SpectrumAllocationFinite.PrivateOperand argument,AssemblyDefinition core,FieldDefinition? destination=null,SpectrumFieldStoreFlow.AllocationSite[]? allocations=null){
        Report Empty(string status,int sites=0)=>new(status,sites,0,null,0,0,0,0,false,false,false,0,false,false,
            Array.Empty<ElementRow>(),null,false,false);
        if(SpectrumMemberNumericCallFlow.PublicIdentity(call,core)!="UnityEngine.Mathf.Min"||call.HasThis||
            call.ReturnType.MetadataType!=MetadataType.Int32||call.Parameters.Count!=1||
            !SpectrumMemberNumericCallFlow.Int32Vector(call.Parameters[0].ParameterType))return Empty("signature_unresolved");
        var il=m.Body.Instructions;
        if(target<0||target>=il.Count||il[target].Operand!=call||il.Count>4096)return Empty("site_unresolved");
        var sites=argument.TraceSites;
        if(sites.Length!=1)return Empty("allocation_unresolved",sites.Length);
        int a=sites[0];
        if(a<0||a>=target||il[a].OpCode.Code!=Code.Newarr||il[a].Operand is not TypeReference element||
            element.MetadataType!=MetadataType.Int32)return Empty("allocation_unresolved",sites.Length);
        var len=Inputs(m,a,core);
        var lengths=Observed(len.Status)&&len.Operands.Length==1?len.Operands[0].Values:Array.Empty<int>();
        int? count=lengths.Length==1&&lengths[0] is >=1 and <=64?lengths[0]:null;
        var stores=new HashSet<int>();var values=new Dictionary<int,int[]>();var rows=new List<ElementRow>();var inputs=new List<SpectrumAllocationFinite.PrivateOperand>();
        int unknown=0,unmatched=0;
        for(int j=a+1;j<target;j++){
            if(!ElementStore(il[j]))continue;
            if(stores.Count+unmatched>=128)return Empty("store_budget",1);
            var v=Inputs(m,j,core);
            if(!Observed(v.Status)||v.Operands.Length!=3||!v.Operands[0].TraceSites.SequenceEqual(new[]{a})){unmatched++;continue;}
            stores.Add(j);
            var ix=v.Operands[1].Values;bool resolved=ix.Length==1;
            bool within=resolved&&count!=null&&ix[0]>=0&&ix[0]<count.Value;
            if(!resolved)unknown++;
            if(within){
                if(values.ContainsKey(ix[0]))values[ix[0]]=Array.Empty<int>();
                else values.Add(ix[0],v.Operands[2].Values);
            }
            inputs.Add(v.Operands[2]);
            rows.Add(new(resolved,within,v.Operands[2].Origin,v.Operands[2].Values.Length,
                SpectrumMemberInputTrace.Inspect(m,v.Operands[2],core)));
        }
        bool closed=Closed(m,a,target,stores);
        bool covered=count!=null&&unknown==0&&stores.Count==count.Value&&values.Count==count.Value;
        bool finite=closed&&covered&&values.Values.All(v=>v.Length>0);
        // Cross-element combinations are intentionally overapproximated.
        // No actual game value or runtime execution is claimed.
        var minimum=finite?values.OrderBy(kv=>kv.Key).Select(kv=>kv.Value).Aggregate((x,y)=>x.SelectMany(i=>y.Select(j=>Math.Min(i,j))).Distinct().ToArray()):Array.Empty<int>();
        return new("observed_array_builder",1,lengths.Length,count,stores.Count,unknown,values.Count,unmatched,
            closed,covered,finite,minimum.Length,minimum.Length>0&&minimum.All(n=>n>0),
            minimum.Length>0&&minimum.All(n=>n>0&&(n&(n-1))==0),rows.ToArray(),
            SpectrumMemberFieldSources.Inspect(m,inputs.ToArray(),destination,allocations??Array.Empty<SpectrumFieldStoreFlow.AllocationSite>(),core),false,false);
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"AuthoredCore",ModuleKind.Dll);
        var cm=core.MainModule;
        var math=new TypeDefinition("UnityEngine","Mathf",TypeAttributes.Public|TypeAttributes.Abstract|TypeAttributes.Sealed,cm.TypeSystem.Object);cm.Types.Add(math);
        var min=new MethodDefinition("Min",MethodAttributes.Public|MethodAttributes.Static,cm.TypeSystem.Int32);
        min.Parameters.Add(new ParameterDefinition(new ArrayType(cm.TypeSystem.Int32)));math.Methods.Add(min);
        using var game=ModuleDefinition.CreateModule("AuthoredMinArray",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        var m=new MethodDefinition("Read",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Int32);t.Methods.Add(m);
        Instruction N(int n)=>Instruction.Create(OpCodes.Ldc_I4,n);
        var call=game.ImportReference(min);
        foreach(var x in new[]{N(2),Instruction.Create(OpCodes.Newarr,game.TypeSystem.Int32),Instruction.Create(OpCodes.Dup),N(0),N(512),
            Instruction.Create(OpCodes.Stelem_I4),Instruction.Create(OpCodes.Dup),N(1),N(256),Instruction.Create(OpCodes.Stelem_I4),
            Instruction.Create(OpCodes.Call,call),Instruction.Create(OpCodes.Ret)})m.Body.Instructions.Add(x);
        var arg=SpectrumAllocationFinite.InspectCallContext(m,10,call,core).Operands.Single();
        var a=Inspect(m,10,call,arg,core);
        void Need(bool b){if(!b)throw new InvalidOperationException("member_min_array_control");}
        Need(a.Status=="observed_array_builder"&&a.ElementCount==2&&a.ObservedElementStores==2&&a.AllIndicesCovered&&
            a.ClosedLocalBuilder&&a.AllElementsFinite&&a.MinimumCandidateCount==1&&a.AllMinimumCandidatesPowerOfTwo);
        m.Body.Instructions[7].Operand=0;
        var duplicate=Inspect(m,10,call,arg,core);
        Need(!duplicate.AllIndicesCovered&&!duplicate.AllElementsFinite&&duplicate.MinimumCandidateCount==0);
        Need(Inspect(m,10,call,arg with {TraceSites=Array.Empty<int>()},core).Status=="allocation_unresolved");
        SpectrumMemberFieldSources.SelfTest();
        Console.WriteLine("GT_MEMBER_MIN_ARRAY_CONTROLS_PASS");
    }
}
