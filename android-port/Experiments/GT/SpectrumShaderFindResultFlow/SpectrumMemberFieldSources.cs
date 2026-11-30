// Private declaration join: no game names, tokens, IL or numeric values emitted.
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class SpectrumMemberFieldSources
{
    internal sealed record PathRow(string Status,int[] Groups);
    internal sealed record FieldRow(int Group,string TypeKind,bool Static,bool Readonly,bool MetadataConstant,
        int Reads,int Stores,int ConstructorStores,int StaticConstructorStores,int MethodStores,int AddressSites,
        int ObservedInt32Stores,int FiniteInt32Stores,int AllocationMethodStores,int AllocationDimensionTraces,
        int AllocationGetterDimensionTraces,Dictionary<string,int> Int32StoreOrigins,
        SpectrumMemberArgumentSources.Report[] ArgumentWriterTraces);
    internal sealed record Report(string Status,PathRow[] ElementPaths,int? DestinationGroup,FieldRow[] Fields,
        int AllocationSites,int DimensionOperands,int ObservedDimensionTraces,int PartialDimensionTraces,
        int DimensionTracesWithOwnCalls,int DimensionTracesWithUnresolvedDispatch,int DimensionTracesWithOtherOwnBodies,
        bool OriginalIdentifiersExported,bool OriginalNumericValuesExported,bool RuntimeIdentityVerified,bool RuntimeOrderVerified);
    private static bool Observed(string s)=>s is "bounded_alternatives" or "eh_conservative_observed";
    private static FieldDefinition? Own(FieldReference f,ModuleDefinition m){
        if(f.DeclaringType.Scope is not ModuleDefinition mod||mod!=m)return null;
        try{return f.Resolve() is FieldDefinition d&&d.Module==m?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    // Accept only the exact original declaration and the simplest receiver/static
    // field getter. No method name, IL, receiver instance or value is exported.
    private static FieldDefinition? ExactGetter(MethodDefinition d){
        if(d.HasGenericParameters||d.DeclaringType.HasGenericParameters||!d.HasBody||d.Body.ExceptionHandlers.Count!=0||
            d.Parameters.Count!=0||d.ReturnType.MetadataType!=MetadataType.Int32)return null;
        var il=d.Body.Instructions;
        if(d.HasThis&&il.Count==3&&il[0].OpCode.Code==Code.Ldarg_0&&il[1].OpCode.Code==Code.Ldfld&&il[2].OpCode.Code==Code.Ret&&
            il[1].Operand is FieldReference fr&&Own(fr,d.Module) is FieldDefinition f&&
            !f.IsStatic&&f.DeclaringType==d.DeclaringType&&f.FieldType.MetadataType==MetadataType.Int32)return f;
        if(!d.HasThis&&il.Count==2&&il[0].OpCode.Code==Code.Ldsfld&&il[1].OpCode.Code==Code.Ret&&
            il[0].Operand is FieldReference sf&&Own(sf,d.Module) is FieldDefinition fd&&fd.IsStatic&&
            fd.FieldType.MetadataType==MetadataType.Int32)return fd;
        return null;
    }
    private static IEnumerable<TypeDefinition> Types(TypeDefinition t){
        yield return t;foreach(var n in t.NestedTypes)foreach(var d in Types(n))yield return d;
    }
    private static SpectrumAllocationFinite.PrivateResult Input(MethodDefinition m,int site,AssemblyDefinition core){
        var i=m.Body.Instructions[site];
        if((i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj)&&i.Operand is MethodReference c){
            var q=SpectrumAllocationFinite.InspectCallContext(m,site,c,core);
            return Observed(q.Status)?q:SpectrumAllocationFinite.InspectCallContext(m,site,c,core,true);
        }
        var r=SpectrumAllocationFinite.InspectInputs(m,site,i,core);
        return Observed(r.Status)?r:SpectrumAllocationFinite.InspectInputs(m,site,i,core,true);
    }
    internal static Report Inspect(MethodDefinition writer,SpectrumAllocationFinite.PrivateOperand[] elements,FieldDefinition? destination,
        SpectrumFieldStoreFlow.AllocationSite[] allocations,AssemblyDefinition core){
        var groups=new List<FieldDefinition>();var paths=new List<PathRow>();
        int Id(FieldDefinition f){int n=groups.IndexOf(f);if(n>=0)return n+1;if(groups.Count>=32)return 0;groups.Add(f);return groups.Count;}
        foreach(var op in elements){
            if(op.Origin!="numeric_field"){paths.Add(new("not_field_operand",Array.Empty<int>()));continue;}
            var chain=new List<int>();var v=op;bool complete=false;
            for(int depth=0;depth<6;depth++){
                if(v.TraceSites.Length!=1)break;
                int site=v.TraceSites[0];if(site<0||site>=writer.Body.Instructions.Count)break;
                var ins=writer.Body.Instructions[site];
                if(ins.OpCode.Code is not(Code.Ldfld or Code.Ldsfld)){
                    complete=chain.Count>0&&(ins.OpCode.Code is Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarg or Code.Ldarg_S);
                    break;
                }
                if(ins.Operand is not FieldReference fr||Own(fr,writer.Module) is not FieldDefinition field)break;
                int id=Id(field);if(id==0)break;chain.Add(id);
                if(ins.OpCode.Code==Code.Ldsfld){complete=true;break;}
                var r=Input(writer,site,core);
                if(!Observed(r.Status)||r.Operands.Length!=1)break;v=r.Operands[0];
            }
            paths.Add(new(complete?"resolved_declaration_chain":chain.Count>0?"partial_declaration_chain":"unresolved_field",chain.ToArray()));
        }
        int? dest=destination!=null&&destination.Module==writer.Module?Id(destination):null;
        if(dest==0)dest=null;
        var lookup=groups.Select((f,j)=>(f,j)).ToDictionary(x=>x.f,x=>x.j);
        var methods=writer.Module.Types.SelectMany(Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        var allocMethods=allocations.Select(a=>a.Method).ToHashSet();
        int n=groups.Count;
        var reads=new int[n];var stores=new int[n];var ctor=new int[n];var cctor=new int[n];
        var addresses=new int[n];var observed=new int[n];var finite=new int[n];var allocWrites=new int[n];var refs=new int[n];
        var getters=new int[n];var storeOrigins=Enumerable.Range(0,n).Select(_=>new Dictionary<string,int>()).ToArray();
        var writerTraces=Enumerable.Range(0,n).Select(_=>new List<SpectrumMemberArgumentSources.Report>()).ToArray();
        var callerIndex=new SpectrumMemberArgumentSources.Index(methods);
        foreach(var m in methods)foreach(var ins in m.Body.Instructions){
            if(ins.OpCode.Code is not(Code.Ldfld or Code.Ldsfld or Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda)||
                ins.Operand is not FieldReference fr||Own(fr,m.Module) is not FieldDefinition f||!lookup.TryGetValue(f,out int g))continue;
            if(ins.OpCode.Code is Code.Ldfld or Code.Ldsfld){reads[g]++;continue;}
            if(ins.OpCode.Code is Code.Ldflda or Code.Ldsflda){addresses[g]++;continue;}
            stores[g]++;
            if(m.IsConstructor){if(m.IsStatic)cctor[g]++;else ctor[g]++;}
            if(allocMethods.Contains(m))allocWrites[g]++;
            if(f.FieldType.MetadataType!=MetadataType.Int32||stores[g]>128)continue;
            int index=m.Body.Instructions.IndexOf(ins);
            var q=SpectrumAllocationFinite.InspectStore(m,index,fr,core);
            if(!Observed(q.Status))q=SpectrumAllocationFinite.InspectStore(m,index,fr,core,false,true);
            if(Observed(q.Status)&&q.Operands.Length==1){
                observed[g]++;if(q.Operands[0].Values.Length>0)finite[g]++;
                string origin=q.Operands[0].Origin;storeOrigins[g][origin]=storeOrigins[g].GetValueOrDefault(origin)+1;
                if(origin=="numeric_argument"&&writerTraces[g].Count<16)
                    writerTraces[g].Add(callerIndex.Inspect(m,q.Operands[0].ArgumentIndex,core));
            }
        }
        int dimensions=0,done=0,partial=0,ownCalls=0,unresolvedDispatch=0,otherBodies=0;
        foreach(var a in allocations.Take(32)){
            if(a.Method.Module!=writer.Module||!a.Method.HasBody||a.Index<0||a.Index>=a.Method.Body.Instructions.Count||
                a.Method.Body.Instructions[a.Index].Operand!=a.Call||a.Roles.Length!=a.Call.Parameters.Count)continue;
            var q=SpectrumAllocationFinite.InspectCallContext(a.Method,a.Index,a.Call,core);
            if(!Observed(q.Status))q=SpectrumAllocationFinite.InspectCallContext(a.Method,a.Index,a.Call,core,true);
            for(int k=0;k<a.Roles.Length;k++){
                if(a.Roles[k] is not("width" or "height" or "depth" or "depth_buffer" or "size"))continue;
                dimensions++;if(!Observed(q.Status)||q.Operands.Length!=a.Roles.Length){partial++;continue;}
                var hit=new HashSet<int>();var getterHit=new HashSet<int>();var visited=new HashSet<int>();int budget=48;
                bool incomplete=false,hasOwnCall=false,unresolved=false,otherBody=false;
                void Walk(SpectrumAllocationFinite.PrivateOperand v,int depth){
                    if(depth>5||v.TraceSites.Length==0){incomplete=true;return;}
                    foreach(int site in v.TraceSites){
                        if(--budget<0||site<0||site>=a.Method.Body.Instructions.Count){incomplete=true;continue;}
                        if(!visited.Add(site))continue;
                        var ins=a.Method.Body.Instructions[site];
                        if(ins.OpCode.Code is Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda){
                            if(ins.Operand is FieldReference fr&&Own(fr,a.Method.Module) is FieldDefinition f){
                                if(lookup.TryGetValue(f,out int j))hit.Add(j);
                            }else incomplete=true;
                        }
                        if((ins.OpCode.Code is Code.Call or Code.Callvirt)&&ins.Operand is MethodReference call&&
                            SpectrumMemberValueFlow.OwnMethod(call,a.Method.Module) is MethodDefinition method){
                            hasOwnCall=true;
                            bool exact=call is not GenericInstanceMethod&&!call.HasGenericParameters&&
                                (ins.OpCode.Code==Code.Call||!method.IsVirtual||method.IsFinal||method.DeclaringType.IsSealed);
                            if(!exact)unresolved=true;
                            else if(ExactGetter(method) is FieldDefinition gf){
                                if(lookup.TryGetValue(gf,out int gg))getterHit.Add(gg);
                            }else otherBody=true;
                        }
                        var r=Input(a.Method,site,core);
                        if(!Observed(r.Status)){incomplete=true;continue;}
                        if(r.Receiver!=null)Walk(r.Receiver,depth+1);
                        foreach(var child in r.Operands)Walk(child,depth+1);
                    }
                }
                Walk(q.Operands[k],0);
                foreach(int j in hit)refs[j]++;
                foreach(int j in getterHit)getters[j]++;
                if(hasOwnCall)ownCalls++;if(unresolved)unresolvedDispatch++;if(otherBody)otherBodies++;
                if(incomplete)partial++;else done++;
            }
        }
        var rows=groups.Select((f,j)=>new FieldRow(j+1,SpectrumMemberNumericCallFlow.Kind(f.FieldType),f.IsStatic,f.IsInitOnly,f.HasConstant,
            reads[j],stores[j],ctor[j],cctor[j],stores[j]-ctor[j]-cctor[j],addresses[j],observed[j],finite[j],allocWrites[j],refs[j],getters[j],storeOrigins[j],writerTraces[j].ToArray())).ToArray();
        return new(allocations.Length>32?"allocation_budget":"observed_declaration_census",paths.ToArray(),dest,rows,
            Math.Min(allocations.Length,32),dimensions,done,partial,ownCalls,unresolvedDispatch,otherBodies,false,false,false,false);
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"AuthoredCore",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("AuthoredFieldSources",ModuleKind.Dll);
        var holder=new TypeDefinition("Synthetic","Holder",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(holder);
        var owner=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(owner);
        var inner=new FieldDefinition("Number",FieldAttributes.Public,game.TypeSystem.Int32);holder.Fields.Add(inner);
        var outer=new FieldDefinition("Holder",FieldAttributes.Public,holder);owner.Fields.Add(outer);
        var decoy=new FieldDefinition("Number",FieldAttributes.Public,game.TypeSystem.Int32);owner.Fields.Add(decoy);
        var m=new MethodDefinition("Read",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Int32);owner.Methods.Add(m);
        m.Parameters.Add(new ParameterDefinition(owner));
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,outer),Instruction.Create(OpCodes.Ldfld,inner),Instruction.Create(OpCodes.Ret)})m.Body.Instructions.Add(i);
        var w=new MethodDefinition("Write",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);owner.Methods.Add(w);
        w.Parameters.Add(new ParameterDefinition(holder));w.Parameters.Add(new ParameterDefinition(owner));
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4,32),Instruction.Create(OpCodes.Stfld,inner),
            Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldc_I4,64),Instruction.Create(OpCodes.Stfld,decoy),Instruction.Create(OpCodes.Ret)})w.Body.Instructions.Add(i);
        var q=SpectrumAllocationFinite.InspectReturn(m,3,core).Operands.Single();
        var r=Inspect(m,new[]{q},null,Array.Empty<SpectrumFieldStoreFlow.AllocationSite>(),core);
        if(r.ElementPaths.Single().Status!="resolved_declaration_chain"||r.Fields.Length!=2||
            r.Fields[0].Stores!=1||r.Fields[0].FiniteInt32Stores!=1||r.Fields[1].Stores!=0||
            r.Fields[0].Reads!=1||r.Fields[1].Reads!=1)throw new InvalidOperationException("member_field_sources_control");
        var bad=Inspect(m,new[]{q with {TraceSites=Array.Empty<int>()}},null,Array.Empty<SpectrumFieldStoreFlow.AllocationSite>(),core);
        if(bad.ElementPaths.Single().Status!="unresolved_field"||bad.Fields.Length!=0)throw new InvalidOperationException("member_field_sources_unknown_control");
        var getter=new MethodDefinition("ReadGetter",MethodAttributes.Public,game.TypeSystem.Int32);holder.Methods.Add(getter);
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,inner),Instruction.Create(OpCodes.Ret)})getter.Body.Instructions.Add(i);
        var fakeGetter=new MethodDefinition("ReadGetter",MethodAttributes.Public,game.TypeSystem.Int32);owner.Methods.Add(fakeGetter);
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,decoy),Instruction.Create(OpCodes.Ret)})fakeGetter.Body.Instructions.Add(i);
        var sink=new MethodDefinition("AuthoredAllocation",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);owner.Methods.Add(sink);
        sink.Parameters.Add(new ParameterDefinition(game.TypeSystem.Int32));sink.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var a=new MethodDefinition("Allocate",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);owner.Methods.Add(a);
        a.Parameters.Add(new ParameterDefinition(holder));a.Parameters.Add(new ParameterDefinition(owner));
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,getter),Instruction.Create(OpCodes.Call,sink),
            Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Call,fakeGetter),Instruction.Create(OpCodes.Call,sink),Instruction.Create(OpCodes.Ret)})a.Body.Instructions.Add(i);
        var linked=Inspect(m,new[]{q},null,new[]{
            new SpectrumFieldStoreFlow.AllocationSite(a,2,sink,new[]{"width"}),
            new SpectrumFieldStoreFlow.AllocationSite(a,5,sink,new[]{"width"})},core);
        if(linked.DimensionOperands!=2||linked.DimensionTracesWithOwnCalls!=2||
            linked.Fields[0].AllocationGetterDimensionTraces!=1||linked.Fields[0].AllocationDimensionTraces!=0||
            linked.Fields[0].Int32StoreOrigins.Values.Sum()!=1||linked.Fields[1].AllocationGetterDimensionTraces!=0||
            linked.DimensionTracesWithUnresolvedDispatch!=0||linked.DimensionTracesWithOtherOwnBodies!=0)
            throw new InvalidOperationException("member_field_getter_join_control");
        SpectrumMemberArgumentSources.SelfTest();
        Console.WriteLine("GT_MEMBER_FIELD_SOURCES_CONTROLS_PASS");
    }
}
