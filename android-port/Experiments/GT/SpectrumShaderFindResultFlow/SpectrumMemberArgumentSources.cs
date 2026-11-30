// Bounded same-module exact caller-argument trace, exclusively for Int32 field
// stores already proven to be fed by a writer parameter. All candidate values,
// method identities, instruction offsets and receiver objects stay private.
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class SpectrumMemberArgumentSources
{
    internal sealed record Report(string Status,bool WriterIsConstructor,int WriterParameters,int DepthLimit,
        int ExactCallSites,int UnresolvedDispatchSites,int NonCallReferences,int ObservedOperandSites,int ForwardedSites,
        int FiniteTerminalPaths,int UnresolvedTerminalPaths,int CandidateCount,bool AllObservedTerminalPathsFinite,
        Dictionary<string,int> TerminalOrigins,bool OriginalIdentifiersExported,bool OriginalValuesExported,
        bool RuntimeValueVerified,bool CompleteRuntimeCallerSetVerified);
    private sealed record Hit(MethodDefinition Caller,int Index,MethodReference Reference,bool Exact,bool IsCall);
    private sealed record Node(MethodDefinition Method,int Parameter,int Depth,(MethodDefinition,int)[] Chain);
    private static bool Observed(string s)=>s is "bounded_alternatives" or "eh_conservative_observed";
    internal sealed class Index
    {
        private readonly MethodDefinition[] methods;
        private Dictionary<MethodDefinition,List<Hit>>? index;
        private bool indexBudget;
        internal Index(MethodDefinition[] methods){this.methods=methods;}
        private void Build(){
            if(index!=null)return;
            index=new();int total=0;
            foreach(var m in methods){
                if(!m.HasBody)continue;var il=m.Body.Instructions;
                for(int i=0;i<il.Count;i++){
                    var ins=il[i];bool isCall=ins.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj;
                    if(!isCall&&ins.OpCode.Code is not(Code.Ldftn or Code.Ldvirtftn or Code.Jmp or Code.Ldtoken))continue;
                    if(ins.Operand is not MethodReference c||SpectrumMemberValueFlow.OwnMethod(c,m.Module) is not MethodDefinition d)continue;
                    if(++total>250000){indexBudget=true;return;}
                    bool exact=isCall&&c is not GenericInstanceMethod&&!c.HasGenericParameters&&!d.HasGenericParameters&&
                        !d.DeclaringType.HasGenericParameters&&
                        (ins.OpCode.Code!=Code.Callvirt||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed);
                    if(!index.TryGetValue(d,out var list))index[d]=list=new();
                    list.Add(new(m,i,c,exact,isCall));
                }
            }
        }
        internal Report Inspect(MethodDefinition writer,int? ordinal,AssemblyDefinition core){
            const int depthLimit=3,workLimit=64,siteLimit=256;
            var origins=new Dictionary<string,int>();var candidates=new HashSet<int>();
            int exact=0,unresolved=0,noncall=0,observed=0,forwarded=0,finite=0,unknown=0,work=0,sites=0;
            void Leaf(string origin,int[] values){
                origins[origin]=origins.GetValueOrDefault(origin)+1;
                if(values.Length==0)unknown++;else{finite++;candidates.UnionWith(values);}
            }
            Report Done(string status)=>new(status,writer.IsConstructor,writer.Parameters.Count,depthLimit,exact,unresolved,
                noncall,observed,forwarded,finite,unknown,candidates.Count,finite>0&&unknown==0,origins,false,false,false,false);
            if(ordinal is not int n||n<0||n>=writer.Parameters.Count||
                writer.Parameters[n].ParameterType.MetadataType!=MetadataType.Int32){Leaf("argument_ordinal_unresolved",Array.Empty<int>());return Done("argument_ordinal_unresolved");}
            Build();
            if(indexBudget){Leaf("index_budget",Array.Empty<int>());return Done("index_budget");}
            var queue=new Queue<Node>();queue.Enqueue(new(writer,n,0,new[]{(writer,n)}));
            while(queue.Count!=0){
                if(++work>workLimit){while(queue.Count!=0){queue.Dequeue();Leaf("work_budget",Array.Empty<int>());}break;}
                var item=queue.Dequeue();
                if(!index!.TryGetValue(item.Method,out var hits)||hits.Count==0){Leaf("no_direct_caller",Array.Empty<int>());continue;}
                if(sites+hits.Count>siteLimit){Leaf("site_budget",Array.Empty<int>());continue;}
                sites+=hits.Count;
                foreach(var h in hits){
                    if(!h.IsCall){noncall++;Leaf("noncall_reference",Array.Empty<int>());continue;}
                    if(!h.Exact){unresolved++;Leaf("unresolved_dispatch",Array.Empty<int>());continue;}
                    exact++;
                    var q=SpectrumAllocationFinite.InspectCallContext(h.Caller,h.Index,h.Reference,core);
                    if(!Observed(q.Status))q=SpectrumAllocationFinite.InspectCallContext(h.Caller,h.Index,h.Reference,core,true);
                    if(!Observed(q.Status)||q.Operands.Length!=h.Reference.Parameters.Count||
                        item.Parameter>=q.Operands.Length){Leaf("operand_unresolved",Array.Empty<int>());continue;}
                    observed++;
                    var v=q.Operands[item.Parameter];
                    if(v.Values.Length!=0){Leaf("bounded_numeric",v.Values);continue;}
                    if(v.Origin=="numeric_argument"&&v.ArgumentIndex is int k&&k>=0&&k<h.Caller.Parameters.Count&&
                        h.Caller.Parameters[k].ParameterType.MetadataType==MetadataType.Int32){
                        forwarded++;
                        if(item.Chain.Contains((h.Caller,k))){Leaf("cycle",Array.Empty<int>());continue;}
                        if(item.Depth+1>=depthLimit){Leaf("depth_limit",Array.Empty<int>());continue;}
                        queue.Enqueue(new(h.Caller,k,item.Depth+1,item.Chain.Append((h.Caller,k)).ToArray()));continue;
                    }
                    Leaf(v.Origin,Array.Empty<int>());
                }
            }
            return Done("observed_bounded_same_module_paths");
        }
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"AuthoredCore",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("AuthoredArgumentSources",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        MethodDefinition M(string name,bool parameter){
            var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);t.Methods.Add(m);
            if(parameter)m.Parameters.Add(new ParameterDefinition(game.TypeSystem.Int32));return m;
        }
        void Add(MethodDefinition m,params Instruction[] ins){foreach(var i in ins)m.Body.Instructions.Add(i);}
        var writer=M("Write",true);Add(writer,Instruction.Create(OpCodes.Ret));
        var decoy=M("WriteDecoy",true);Add(decoy,Instruction.Create(OpCodes.Ret));
        var forward=M("Forward",true);Add(forward,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,writer),Instruction.Create(OpCodes.Ret));
        var root=M("Root",false);Add(root,Instruction.Create(OpCodes.Ldc_I4,32),Instruction.Create(OpCodes.Call,forward),
            Instruction.Create(OpCodes.Ldc_I4,64),Instruction.Create(OpCodes.Call,writer),
            Instruction.Create(OpCodes.Ldc_I4,128),Instruction.Create(OpCodes.Call,decoy),Instruction.Create(OpCodes.Ret));
        var r=new Index(t.Methods.ToArray()).Inspect(writer,0,core);
        if(r.ExactCallSites!=3||r.ObservedOperandSites!=3||r.ForwardedSites!=1||r.FiniteTerminalPaths!=2||
            r.CandidateCount!=2||r.UnresolvedTerminalPaths!=0||!r.AllObservedTerminalPathsFinite||r.CompleteRuntimeCallerSetVerified)
            throw new InvalidOperationException("member_argument_forward_control");
        var refOnly=M("Reference",false);Add(refOnly,Instruction.Create(OpCodes.Ldftn,writer),Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Ret));
        var r2=new Index(t.Methods.ToArray()).Inspect(writer,0,core);
        if(r2.NonCallReferences!=1||r2.UnresolvedTerminalPaths!=1||r2.AllObservedTerminalPathsFinite)
            throw new InvalidOperationException("member_argument_address_control");
        var cyc=M("Cycle",true);Add(cyc,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,cyc),Instruction.Create(OpCodes.Ret));
        var r3=new Index(t.Methods.ToArray()).Inspect(cyc,0,core);
        if(r3.TerminalOrigins.GetValueOrDefault("cycle")!=1||r3.CandidateCount!=0||r3.AllObservedTerminalPathsFinite)
            throw new InvalidOperationException("member_argument_cycle_control");
        var bad=new Index(t.Methods.ToArray()).Inspect(writer,null,core);
        if(bad.Status!="argument_ordinal_unresolved"||bad.UnresolvedTerminalPaths!=1)
            throw new InvalidOperationException("member_argument_ordinal_control");
        Console.WriteLine("GT_MEMBER_ARGUMENT_SOURCES_CONTROLS_PASS");
    }
}
