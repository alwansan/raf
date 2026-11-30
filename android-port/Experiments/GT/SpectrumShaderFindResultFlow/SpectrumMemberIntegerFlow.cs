// Bounded original integer writer/caller operand census. Exact numeric literals
// remain private; no runtime execution or instance equality is inferred.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumMemberIntegerFlow
{
    private sealed record StoreSite(MethodDefinition Method,int Index,FieldReference Reference);
    private sealed record CallSite(MethodDefinition Caller,int Index,MethodReference Reference,bool Exact);
    private sealed record Pending(MethodDefinition Method,int Parameter,int Depth,(MethodDefinition,int)[] Chain);
    internal sealed record Report(string Status,int FieldStoreSites,int FieldAddressSites,int InputFieldStoreSites,int InputFieldAddressSites,
        int WriterParameters,bool WriterIsConstructor,string StoreAnalysisStatus,string StoreOrigin,int? StoreArgumentOrdinal,
        int WriterBodyInstructions,int WriterBodyVariables,int WriterExceptionHandlers,string WriterFullCfgStatus,string WriterLocalBlockStatus,
        int LocalBlockFallbacks,int WriterDirectCallerSites,int WriterUnresolvedDispatchSites,
        string WriterEhConservativeStatus,int EhConservativeFallbacks,DirectParameterCensus? WriterParameterCensus,
        SpectrumMemberNumericCallFlow.Report? WrittenNumericCall,
        int MaxCallerDepth,int ExactCallSites,int UnresolvedDispatchSites,int FiniteTerminalPaths,int UnresolvedTerminalPaths,
        int NoCallerPaths,int CyclePaths,int DepthLimitedPaths,int CandidateCount,
        bool AllCandidatesPositive,bool AllCandidatesPowerOfTwo,bool AllCandidatesWithin65536,bool AllObservedDirectPathsFinite,
        bool AllObservedOperandsFinite,bool SiteLocalEvidenceNotFullCfg,
        Dictionary<string,int> TerminalOriginCounts,bool OriginalNumericValuesExported,bool OriginalRuntimeValueVerified);
    internal sealed record DirectParameterCensus(string ParameterKind,int DirectSites,int ObservedSites,int FiniteSites,int UnknownSites,
        int CandidateCount,bool AllCandidatesPositive,bool AllCandidatesPowerOfTwo,
        Dictionary<string,int> Origins,Dictionary<string,int> AnalysisModes,bool LinkedToWrittenValue);
    private static FieldDefinition? OwnField(FieldReference f,ModuleDefinition m){
        if(f.DeclaringType.Scope is not ModuleDefinition mod||mod!=m)return null;
        try{var d=f.Resolve();return d?.Module==m?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private static (StoreSite[] Sites,int Address) Stores(MethodDefinition[] methods,FieldDefinition field){
        var sites=new List<StoreSite>();int address=0;
        foreach(var m in methods){
            var il=m.Body.Instructions;
            for(int i=0;i<il.Count;i++){
                var x=il[i];
                if(x.OpCode.Code is not(Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda)||
                    x.Operand is not FieldReference f||OwnField(f,m.Module)!=field)continue;
                if(x.OpCode.Code is Code.Ldflda or Code.Ldsflda)address++;else sites.Add(new(m,i,f));
            }
        }
        return (sites.ToArray(),address);
    }
    private static CallSite[] Calls(MethodDefinition[] methods,MethodDefinition target){
        var hits=new List<CallSite>();
        foreach(var m in methods){
            var il=m.Body.Instructions;
            for(int i=0;i<il.Count;i++){
                var x=il[i];
                if(x.OpCode.Code is not(Code.Call or Code.Callvirt or Code.Newobj)||x.Operand is not MethodReference c||
                    SpectrumMemberValueFlow.OwnMethod(c,m.Module)!=target)continue;
                bool exact=c is not GenericInstanceMethod&&!c.HasGenericParameters&&
                    (x.OpCode.Code!=Code.Callvirt||!target.IsVirtual||target.IsFinal||target.DeclaringType.IsSealed);
                hits.Add(new(m,i,c,exact));
            }
        }
        return hits.ToArray();
    }
    internal static Report Inspect(MethodDefinition[] methods,FieldDefinition input,FieldDefinition field,MethodDefinition getter,AssemblyDefinition core,SpectrumFieldStoreFlow.AllocationSite[]? allocations=null){
        const int depthLimit=4;
        if(field.FieldType.MetadataType!=MetadataType.Int32||getter.DeclaringType!=field.DeclaringType||
            !getter.HasThis||getter.Parameters.Count!=0||getter.ReturnType.MetadataType!=MetadataType.Int32)
            throw new InvalidOperationException("member_integer_scope");
        var (stores,address)=Stores(methods,field);var (inputStores,inputAddress)=Stores(methods,input);
        var values=new HashSet<int>();var origins=new Dictionary<string,int>();
        int callSites=0,unresolvedDispatch=0,finite=0,unknown=0,noCaller=0,cycle=0,depthLimited=0,work=0;
        int writerParams=0;bool constructor=false;int? argOrdinal=null;string analysis="not_attempted",origin="unknown";
        int writerInstructions=0,writerVariables=0,writerHandlers=0,localFallbacks=0,writerCalls=0,writerVirtual=0;
        string fullCfg="not_attempted",localStatus="not_attempted",ehStatus="not_attempted";
        int ehFallbacks=0;
        DirectParameterCensus? parameterCensus=null;
        SpectrumMemberNumericCallFlow.Report? numericCall=null;
        string status="unique_store_unresolved";
        var queue=new Queue<Pending>();
        var cache=new Dictionary<MethodDefinition,CallSite[]>();
        void Terminal(string key,int[] candidates){
            origins[key]=origins.GetValueOrDefault(key)+1;
            if(candidates.Length==0)unknown++;
            else{finite++;values.UnionWith(candidates);}
        }
        void Follow(MethodDefinition m,SpectrumAllocationFinite.PrivateOperand op,int depth,(MethodDefinition,int)[] chain){
            if(op.Values.Length!=0){Terminal("bounded_numeric",op.Values);return;}
            if(op.ArgumentIndex is int n&&n>=0&&n<m.Parameters.Count&&m.Parameters[n].ParameterType.MetadataType==MetadataType.Int32){
                if(depth>=depthLimit){depthLimited++;Terminal("depth_limit",Array.Empty<int>());return;}
                if(chain.Contains((m,n))){cycle++;Terminal("cycle",Array.Empty<int>());return;}
                queue.Enqueue(new(m,n,depth,chain.Append((m,n)).ToArray()));return;
            }
            Terminal(op.Origin,Array.Empty<int>());
        }
        bool Observed(SpectrumAllocationFinite.PrivateResult a,int count)=>a.Operands.Length==count&&
            a.Status is "bounded_alternatives" or "local_block_observed" or "eh_conservative_observed";
        bool Useful(SpectrumAllocationFinite.PrivateResult a,int index)=>index<a.Operands.Length&&
            (a.Operands[index].Origin!="unknown"||a.Operands[index].Values.Length!=0||a.Operands[index].ArgumentIndex!=null);
        if(stores.Length==1&&address==0&&inputStores.Length==1&&inputAddress==0){
            var s=stores[0];writerParams=s.Method.Parameters.Count;constructor=s.Method.IsConstructor;
            writerInstructions=s.Method.Body.Instructions.Count;writerVariables=s.Method.Body.Variables.Count;
            writerHandlers=s.Method.Body.ExceptionHandlers.Count;
            var allWriterCalls=Calls(methods,s.Method);
            writerCalls=allWriterCalls.Count(x=>x.Exact);writerVirtual=allWriterCalls.Count(x=>!x.Exact);
            cache[s.Method]=allWriterCalls;
            var a=SpectrumAllocationFinite.InspectStore(s.Method,s.Index,s.Reference,core);
            fullCfg=a.Status;
            if(a.Status!="bounded_alternatives"||a.Operands.Length!=1){
                a=SpectrumAllocationFinite.InspectStore(s.Method,s.Index,s.Reference,core,true);
                localStatus=a.Status;
                if(a.Status=="local_block_observed")localFallbacks++;
            }
            if(!Observed(a,1)||!Useful(a,0)){
                var e=SpectrumAllocationFinite.InspectStore(s.Method,s.Index,s.Reference,core,false,true);
                ehStatus=e.Status;
                if(Observed(e,1)&&Useful(e,0)){a=e;ehFallbacks++;}
            }
            analysis=a.Status;
            // Independently classify every exact direct argument at the
            // single-parameter writer, even if the store's source is unknown.
            if(writerParams==1&&allWriterCalls.Length<=128){
                var types=s.Method.Parameters[0].ParameterType.MetadataType;
                string kind=types switch {MetadataType.Int32=>"int32",MetadataType.UInt32=>"uint32",MetadataType.Boolean=>"boolean",_=>"other"};
                var pv=new HashSet<int>();var po=new Dictionary<string,int>();var pm=new Dictionary<string,int>();
                int observed=0,known=0,exactCount=0;
                foreach(var hit in allWriterCalls.Where(x=>x.Exact)){
                    exactCount++;
                    var q=SpectrumAllocationFinite.InspectCall(hit.Caller,hit.Index,hit.Reference,core);
                    if(!Observed(q,1)||!Useful(q,0)){
                        var l=SpectrumAllocationFinite.InspectCall(hit.Caller,hit.Index,hit.Reference,core,true);
                        if(Observed(l,1)&&Useful(l,0))q=l;
                        else {
                            var e=SpectrumAllocationFinite.InspectCall(hit.Caller,hit.Index,hit.Reference,core,false,true);
                            if(Observed(e,1)&&Useful(e,0))q=e;
                        }
                    }
                    pm[q.Status]=pm.GetValueOrDefault(q.Status)+1;
                    string origin2=Observed(q,1)?q.Operands[0].Origin:"unresolved";
                    po[origin2]=po.GetValueOrDefault(origin2)+1;
                    if(Observed(q,1)){observed++;if(q.Operands[0].Values.Length>0){known++;pv.UnionWith(q.Operands[0].Values);}}
                }
                parameterCensus=new(kind,exactCount,observed,known,exactCount-known,pv.Count,pv.Count>0&&pv.All(n=>n>0),
                    pv.Count>0&&pv.All(n=>n>0&&(n&(n-1))==0),po,pm,
                    Observed(a,1)&&a.Operands[0].ArgumentIndex==0);
            }
            if(Observed(a,1)){
                var op=a.Operands[0];origin=op.Origin;argOrdinal=op.ArgumentIndex;status="observed_unique_integer_store";
                if(op.Origin=="numeric_call")numericCall=SpectrumMemberNumericCallFlow.Inspect(s.Method,op,core,field,allocations);
                Follow(s.Method,op,0,Array.Empty<(MethodDefinition,int)>());
                while(queue.Count!=0){
                    if(++work>128){while(queue.Count!=0){queue.Dequeue();depthLimited++;Terminal("work_budget",Array.Empty<int>());}break;}
                    var item=queue.Dequeue();
                    if(!cache.TryGetValue(item.Method,out var hits)){hits=Calls(methods,item.Method);cache[item.Method]=hits;}
                    if(hits.Length==0){noCaller++;Terminal("no_direct_caller",Array.Empty<int>());continue;}
                    if(hits.Length>128||callSites+unresolvedDispatch+hits.Length>512){
                        depthLimited++;Terminal("call_budget",Array.Empty<int>());continue;
                    }
                    foreach(var hit in hits){
                        if(!hit.Exact){unresolvedDispatch++;Terminal("unresolved_dispatch",Array.Empty<int>());continue;}
                        callSites++;
                        var a2=SpectrumAllocationFinite.InspectCall(hit.Caller,hit.Index,hit.Reference,core);
                        if(a2.Status!="bounded_alternatives"||item.Parameter>=a2.Operands.Length){
                            a2=SpectrumAllocationFinite.InspectCall(hit.Caller,hit.Index,hit.Reference,core,true);
                            if(a2.Status=="local_block_observed")localFallbacks++;
                        }
                        if(!Useful(a2,item.Parameter)){
                            var e=SpectrumAllocationFinite.InspectCall(hit.Caller,hit.Index,hit.Reference,core,false,true);
                            if(item.Parameter<e.Operands.Length&&e.Status=="eh_conservative_observed"&&Useful(e,item.Parameter)){
                                a2=e;ehFallbacks++;
                            }
                        }
                        if((a2.Status!="bounded_alternatives"&&a2.Status!="local_block_observed"&&a2.Status!="eh_conservative_observed")||
                            item.Parameter>=a2.Operands.Length){
                            Terminal("call_operand_unresolved",Array.Empty<int>());continue;
                        }
                        Follow(hit.Caller,a2.Operands[item.Parameter],item.Depth+1,item.Chain);
                    }
                }
            }
        }
        return new(status,stores.Length,address,inputStores.Length,inputAddress,writerParams,constructor,analysis,origin,argOrdinal,
            writerInstructions,writerVariables,writerHandlers,fullCfg,localStatus,localFallbacks,writerCalls,writerVirtual,
            ehStatus,ehFallbacks,parameterCensus,numericCall,depthLimit,callSites,unresolvedDispatch,finite,unknown,noCaller,cycle,depthLimited,values.Count,
            values.Count>0&&values.All(v=>v>0),values.Count>0&&values.All(v=>v>0&&(v&(v-1))==0),
            values.Count>0&&values.All(v=>v>0&&v<=65536),finite>0&&unknown==0&&localFallbacks==0&&ehFallbacks==0,
            finite>0&&unknown==0,localFallbacks>0,origins,false,false);
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"SyntheticCore",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("AuthoredIntegerWriter",ModuleKind.Dll);
        var holder=new TypeDefinition("Synthetic","Holder",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(holder);
        var owner=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(owner);
        var input=new FieldDefinition("AuthoredInput",FieldAttributes.Public|FieldAttributes.Static,holder);owner.Fields.Add(input);
        var field=new FieldDefinition("AuthoredInteger",FieldAttributes.Public,game.TypeSystem.Int32);holder.Fields.Add(field);
        var getter=new MethodDefinition("Read",MethodAttributes.Public,game.TypeSystem.Int32);holder.Methods.Add(getter);
        getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ldfld,field));getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var writer=new MethodDefinition("Write",MethodAttributes.Public,game.TypeSystem.Void);holder.Methods.Add(writer);
        writer.Parameters.Add(new ParameterDefinition(game.TypeSystem.Int32));
        void Fill(MethodDefinition m,params Instruction[] il){foreach(var i in il)m.Body.Instructions.Add(i);}
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        Instruction N(int n)=>Instruction.Create(OpCodes.Ldc_I4,n);
        Fill(writer,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Stfld,field),R());
        MethodDefinition Make(string name,params Instruction[] il){
            var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);owner.Methods.Add(m);Fill(m,il);return m;
        }
        var init=Make("Init",Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Stsfld,input),R());
        var wrap=Make("Wrapper");wrap.Parameters.Add(new ParameterDefinition(game.TypeSystem.Int32));
        Fill(wrap,Instruction.Create(OpCodes.Ldsfld,input),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,writer),R());
        var caller=Make("Caller",N(512),Instruction.Create(OpCodes.Call,wrap),N(256),Instruction.Create(OpCodes.Call,wrap),R());
        void Need(bool b){if(!b)throw new InvalidOperationException("member_integer_writer_control");}
        var a=Inspect(new[]{getter,writer,init,wrap,caller},input,field,getter,core);
        Need(a.Status=="observed_unique_integer_store"&&a.StoreArgumentOrdinal==0&&a.ExactCallSites==3&&
            a.FiniteTerminalPaths==2&&a.CandidateCount==2&&a.AllCandidatesPositive&&a.AllCandidatesPowerOfTwo&&a.AllObservedDirectPathsFinite);
        var z=Inspect(new[]{getter,writer,init,wrap},input,field,getter,core);
        Need(z.NoCallerPaths==1&&z.UnresolvedTerminalPaths==1&&!z.AllObservedDirectPathsFinite);
        var addr=Make("Address",Instruction.Create(OpCodes.Ldsfld,input),Instruction.Create(OpCodes.Ldflda,field),Instruction.Create(OpCodes.Pop),R());
        Need(Inspect(new[]{getter,writer,init,wrap,caller,addr},input,field,getter,core).Status=="unique_store_unresolved");
        // Force the same writer into an authored EH region; the complete
        // evaluator must still decline it, but the exact store operands survive.
        var originalRet=writer.Body.Instructions.Last();
        var handler=Instruction.Create(OpCodes.Pop);
        var end=Instruction.Create(OpCodes.Ret);
        originalRet.OpCode=OpCodes.Leave;originalRet.Operand=end;
        writer.Body.Instructions.Add(handler);writer.Body.Instructions.Add(Instruction.Create(OpCodes.Leave,end));writer.Body.Instructions.Add(end);
        writer.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch){
            TryStart=writer.Body.Instructions[0],TryEnd=handler,HandlerStart=handler,HandlerEnd=end,CatchType=game.TypeSystem.Object});
        var local=Inspect(new[]{getter,writer,init,wrap,caller},input,field,getter,core);
        Need(local.WriterFullCfgStatus=="body_unsupported"&&local.WriterLocalBlockStatus=="local_block_observed"&&
            local.LocalBlockFallbacks==1&&local.WriterExceptionHandlers==1&&local.WriterDirectCallerSites==1&&local.StoreArgumentOrdinal==0&&
            local.CandidateCount==2&&local.AllObservedOperandsFinite&&!local.AllObservedDirectPathsFinite&&local.SiteLocalEvidenceNotFullCfg);
        Need(a.WriterParameterCensus!=null&&a.WriterParameterCensus.DirectSites==1&&a.WriterParameterCensus.LinkedToWrittenValue&&
            a.WriterParameterCensus.FiniteSites==0&&a.WriterParameterCensus.Origins.GetValueOrDefault("numeric_argument")==1);
        SpectrumMemberNumericCallFlow.SelfTest();
        Console.WriteLine("GT_MEMBER_INTEGER_PARAMETER_CENSUS_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_INTEGER_LOCAL_WRITER_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_INTEGER_WRITER_CONTROLS_PASS");
    }
}
