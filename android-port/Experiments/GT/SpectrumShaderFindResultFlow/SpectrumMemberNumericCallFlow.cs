// Identify the actual call result feeding a specific Int32 field store.
// Keep original IL, private member identities, and candidate values in memory.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumMemberNumericCallFlow
{
    internal sealed record OperandRow(string Origin,string ReferenceOrigin,bool SameWriterParameter,int SourceSites,int FiniteCandidates);
    internal sealed record ReturnRow(string AnalysisStatus,OperandRow Operand);
    internal sealed record CallRow(string DeclarationScope,string PublicApiClass,string PublicApiIdentity,string ReturnKind,int Parameters,
        string[] ParameterKinds,bool InstanceMethod,bool ExactOwnDispatch,string ContextStatus,OperandRow? Receiver,OperandRow[] Arguments,
        SpectrumMemberInputTrace.TraceReport[] ArgumentTraces,SpectrumMemberMinArray.Report? MinArray,
        int BodyInstructions,int ExceptionHandlers,int ReturnSites,ReturnRow[] Returns);
    internal sealed record Report(string Status,int SourceSiteCount,CallRow[] Calls,
        bool OriginalIdentifiersExported,bool OriginalNumericValuesExported,bool OriginalRuntimeValueVerified);
    private static OperandRow Shape(SpectrumAllocationFinite.PrivateOperand p)=>new(p.Origin,p.ReferenceOrigin??"none",
        p.ReferenceArgumentIndex==0||p.ArgumentIndex==0,p.SourceSites.Length,p.Values.Length);
    internal static bool Int32Vector(TypeReference t)=>t is ArrayType a&&a.IsVector&&a.ElementType.MetadataType==MetadataType.Int32;
    internal static string Kind(TypeReference t)=>Int32Vector(t)?"int32_array":t.MetadataType switch {
        MetadataType.Int32=>"int32",MetadataType.UInt32=>"uint32",MetadataType.Boolean=>"boolean",MetadataType.Single=>"single",
        MetadataType.Double=>"double",MetadataType.Int64=>"int64",MetadataType.UInt64=>"uint64",MetadataType.String=>"string",
        MetadataType.Void=>"void",_=>"other"};
    // Only an independently authenticated public Unity core declaration may
    // expose its public API identity. No game-owned identifier is returned.
    internal static string PublicIdentity(MethodReference c,AssemblyDefinition core){
        if(!SpectrumMemberProducer.ExactApi(c,core))return "none";
        var t=core.MainModule.GetType(c.DeclaringType.FullName);
        if(t==null||!t.IsPublic||!t.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal))return "none";
        string identity=t.FullName+"."+c.Name;
        return System.Text.RegularExpressions.Regex.IsMatch(identity,@"\AUnityEngine\.(?:[A-Za-z_][A-Za-z0-9_]*\.)+[A-Za-z_][A-Za-z0-9_]*\z")&&identity.Length<=160?identity:"none";
    }
    private static string Api(MethodReference c,AssemblyDefinition core){
        if(!SpectrumMemberProducer.ExactApi(c,core))return "none";
        if(c.HasThis&&c.ReturnType.MetadataType==MetadataType.Int32&&c.Parameters.Count==0){
            if(c.DeclaringType.FullName is "UnityEngine.Texture" or "UnityEngine.Texture2D" or "UnityEngine.RenderTexture" or
                "UnityEngine.Texture2DArray" or "UnityEngine.Cubemap" or "UnityEngine.Texture3D")
                return c.Name switch {"get_width"=>"texture_width","get_height"=>"texture_height","get_depth"=>"texture_depth",
                    "get_mipmapCount"=>"texture_mip_count","get_volumeDepth"=>"render_texture_volume_depth",_=>"other_public_core"};
            if(c.DeclaringType.FullName=="UnityEngine.ComputeBuffer"&&c.Name=="get_count")return "compute_buffer_count";
        }
        if(!c.HasThis&&c.ReturnType.MetadataType==MetadataType.Int32&&c.Parameters.Count==1&&c.DeclaringType.FullName=="UnityEngine.Mathf"){
            if(c.Name=="Min"&&Int32Vector(c.Parameters[0].ParameterType))return "mathf_min_int32_array";
            var k=c.Parameters[0].ParameterType.MetadataType;
            if(k==MetadataType.Single)return c.Name switch {"RoundToInt"=>"mathf_round_to_int","FloorToInt"=>"mathf_floor_to_int",
                "CeilToInt"=>"mathf_ceil_to_int",_=>"other_public_core"};
            if(k==MetadataType.Int32)return c.Name switch {"ClosestPowerOfTwo"=>"mathf_closest_power_of_two","NextPowerOfTwo"=>"mathf_next_power_of_two",
                "Abs"=>"mathf_abs_int",_=>"other_public_core"};
        }
        return "other_public_core";
    }
    private static bool Observed(string s)=>s is "bounded_alternatives" or "eh_conservative_observed";
    internal static Report Inspect(MethodDefinition writer,SpectrumAllocationFinite.PrivateOperand value,AssemblyDefinition core,FieldDefinition? destination=null,SpectrumFieldStoreFlow.AllocationSite[]? allocations=null){
        Report Result(string status,CallRow[] rows)=>new(status,value.SourceSites.Length,rows,false,false,false);
        if(value.Origin!="numeric_call"||value.SourceSites.Length==0)return Result("call_identity_unresolved",Array.Empty<CallRow>());
        if(value.SourceSites.Length>8||value.SourceSites.Distinct().Count()!=value.SourceSites.Length)return Result("source_site_budget",Array.Empty<CallRow>());
        var rows=new List<CallRow>();var il=writer.Body.Instructions;
        foreach(int index in value.SourceSites){
            if(index<0||index>=il.Count||il[index].OpCode.Code is not(Code.Call or Code.Callvirt)||il[index].Operand is not MethodReference c)
                return Result("source_site_unresolved",Array.Empty<CallRow>());
            var d=SpectrumMemberValueFlow.OwnMethod(c,writer.Module);
            bool exact=d!=null&&c is not GenericInstanceMethod&&!c.HasGenericParameters&&
                (il[index].OpCode.Code==Code.Call||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed);
            string api=Api(c,core);
            string scope=d!=null?"own_module":api!="none"?"authenticated_public_core":"external_or_unresolved";
            var context=SpectrumAllocationFinite.InspectCallContext(writer,index,c,core);
            if(!Observed(context.Status))context=SpectrumAllocationFinite.InspectCallContext(writer,index,c,core,true);
            int ins=0,handlers=0,returnSites=0;var returns=new List<ReturnRow>();
            if(exact&&d!.HasBody&&d.ReturnType.MetadataType==MetadataType.Int32){
                ins=d.Body.Instructions.Count;handlers=d.Body.ExceptionHandlers.Count;
                var indices=d.Body.Instructions.Select((x,j)=>(x,j)).Where(x=>x.x.OpCode.Code==Code.Ret).Select(x=>x.j).ToArray();
                returnSites=indices.Length;
                if(ins<=4096&&indices.Length<=16){
                    foreach(int k in indices){
                        var v=SpectrumAllocationFinite.InspectReturn(d,k,core);
                        if(!Observed(v.Status))v=SpectrumAllocationFinite.InspectReturn(d,k,core,true);
                        var rr=v.Operands.Length==1?Shape(v.Operands[0]):new OperandRow("unknown","none",false,0,0);
                        // Argument zero of a callee is not the original writer argument.
                        returns.Add(new(v.Status,rr with {SameWriterParameter=false}));
                    }
                }
            }
            var traces=context.Operands.Select(op=>SpectrumMemberInputTrace.Inspect(writer,op,core)).ToArray();
            var minArray=api=="mathf_min_int32_array"&&context.Operands.Length==1?
                SpectrumMemberMinArray.Inspect(writer,index,c,context.Operands[0],core,destination,allocations):null;
            rows.Add(new(scope,api,PublicIdentity(c,core),Kind(c.ReturnType),c.Parameters.Count,c.Parameters.Select(x=>Kind(x.ParameterType)).ToArray(),
                c.HasThis,exact,context.Status,context.Receiver==null?null:Shape(context.Receiver),context.Operands.Select(Shape).ToArray(),traces,minArray,
                ins,handlers,returnSites,returns.ToArray()));
        }
        return Result("observed_exact_source_call_sites",rows.ToArray());
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"SyntheticCore",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("AuthoredCallSource",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        var field=new FieldDefinition("AuthoredInt",FieldAttributes.Public|FieldAttributes.Static,game.TypeSystem.Int32);t.Fields.Add(field);
        var d=new MethodDefinition("ReadAuthored",MethodAttributes.Public,game.TypeSystem.Int32);t.Methods.Add(d);
        d.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_I4,512));d.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var m=new MethodDefinition("WriteAuthored",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);t.Methods.Add(m);
        m.Parameters.Add(new ParameterDefinition(t));
        foreach(var x in new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,d),Instruction.Create(OpCodes.Stsfld,field),
            Instruction.Create(OpCodes.Ret)})m.Body.Instructions.Add(x);
        var op=SpectrumAllocationFinite.InspectStore(m,2,field,core).Operands.Single();
        var a=Inspect(m,op,core);
        void Need(bool b){if(!b)throw new InvalidOperationException("member_numeric_call_controls");}
        Need(a.Status=="observed_exact_source_call_sites"&&a.SourceSiteCount==1&&a.Calls.Length==1);
        var row=a.Calls[0];
        Need(row.ExactOwnDispatch&&row.DeclarationScope=="own_module"&&row.Receiver?.SameWriterParameter==true&&
            row.Receiver.ReferenceOrigin=="argument"&&row.ReturnSites==1&&row.Returns[0].Operand.FiniteCandidates==1);
        Need(Inspect(m,op with {SourceSites=Array.Empty<int>()},core).Status=="call_identity_unresolved");
        Need(Inspect(m,op with {SourceSites=new[]{0}},core).Status=="source_site_unresolved");
        SpectrumMemberInputTrace.SelfTest();
        SpectrumMemberMinArray.SelfTest();
        Console.WriteLine("GT_MEMBER_NUMERIC_CALL_FLOW_CONTROLS_PASS");
    }
}
