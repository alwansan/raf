// GT: count source-authentic Spectrum Shader.Find return consumption in managed IL.
// SHA-original source input; no class/method/field names, IL or Shader source exported.
// Field->Material ctor is a source-IL candidate, NOT Unity rendering proof.
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const string ShaderType = "UnityEngine.Shader";
    private static bool TypedFind(Instruction x) =>
        x.OpCode.Code == Code.Call && x.Operand is MethodReference m &&
        m.Name == "Find" && m.DeclaringType.FullName == ShaderType &&
        m.ReturnType.FullName == ShaderType && !m.HasThis &&
        m.Parameters.Count == 1 &&
        m.Parameters[0].ParameterType.FullName == "System.String";

    private static bool Literal(Instruction x, string target) =>
        x.OpCode.Code == Code.Ldstr && x.Operand is string s &&
        string.Equals(s, target, StringComparison.Ordinal);

    private static bool MaterialShaderCtor(Instruction x) =>
        x.OpCode.Code == Code.Newobj && x.Operand is MethodReference m &&
        m.DeclaringType.FullName == "UnityEngine.Material" &&
        m.Name == ".ctor" && m.Parameters.Count == 1 &&
        m.Parameters[0].ParameterType.FullName == ShaderType;

    private static int SkipNops(IList<Instruction> il, int idx)
    {
        int n = 0;
        while(idx < il.Count && il[idx].OpCode.Code == Code.Nop && n++ < 4) idx++;
        return idx;
    }


    private static VariableDefinition? TypedShaderLocal(MethodDefinition method, Instruction ins, bool load)
    {
        if(!method.HasBody) return null;
        int idx = ins.OpCode.Code switch
        {
            Code.Stloc_0 when !load => 0, Code.Stloc_1 when !load => 1,
            Code.Stloc_2 when !load => 2, Code.Stloc_3 when !load => 3,
            Code.Ldloc_0 when load => 0, Code.Ldloc_1 when load => 1,
            Code.Ldloc_2 when load => 2, Code.Ldloc_3 when load => 3,
            _ => -1
        };
        if(idx<0)
        {
            var code=ins.OpCode.Code;
            if(load ? code is Code.Ldloc or Code.Ldloc_S
                    : code is Code.Stloc or Code.Stloc_S)
                idx=ins.Operand is VariableDefinition v ? v.Index : -1;
        }
        if(idx<0 || idx>=method.Body.Variables.Count)return null;
        var local=method.Body.Variables[idx];
        return local.VariableType.FullName==ShaderType ? local : null;
    }

    private static bool TypedSingleShaderCall(Instruction x) =>
        x.OpCode.Code is Code.Call or Code.Callvirt &&
        x.Operand is MethodReference m &&
        m.Parameters.Count==1 &&
        m.Parameters[0].ParameterType.FullName==ShaderType;

    private static bool Direct(IList<Instruction> il, int at, string name)
    {
        int p = at-1,n=0;
        while(p>=0 && il[p].OpCode.Code == Code.Nop && n++<4) p--;
        return p>=0 && Literal(il[p],name);
    }

    // Only classify the immediate, typed consumer shape of a source-local
    // load. No method/field/IL identifiers leave this tool. A predicate is
    // not a Material/Graphics binding and an alias still needs more tracing.
    private static string SafeShaderLocalConsumer(IList<Instruction> il, int load)
    {
        int idx = SkipNops(il, load+1);
        if(idx>=il.Count)return "unclassified";
        var inst=il[idx];
        if(inst.OpCode.Code is Code.Brtrue or Code.Brtrue_S or
            Code.Brfalse or Code.Brfalse_S)return "reference_branch_guard";
        if(inst.OpCode.Code==Code.Pop)return "discard";
        if(inst.OpCode.Code is Code.Stloc or Code.Stloc_S or
            Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)
            return "local_alias_candidate";
        if(inst.OpCode.Code==Code.Ldnull)
        {
            int pair=SkipNops(il,idx+1);
            if(pair<il.Count)
            {
                var c=il[pair];
                if(c.OpCode.Code==Code.Ceq)return "null_equality_check";
                if(c.OpCode.Code is Code.Call or Code.Callvirt &&
                    c.Operand is MethodReference comparison &&
                    comparison.DeclaringType.FullName=="UnityEngine.Object" &&
                    comparison.Name is "op_Equality" or "op_Inequality" &&
                    comparison.Parameters.Count==2 &&
                    comparison.Parameters.All(p=>p.ParameterType.FullName=="UnityEngine.Object"))
                    return "unity_object_null_comparison";
            }
        }
        if(inst.OpCode.Code is Code.Call or Code.Callvirt &&
            inst.Operand is MethodReference method)
        {
            if(method.DeclaringType.FullName=="UnityEngine.Object" &&
                method.Name=="op_Implicit" &&
                method.ReturnType.FullName=="System.Boolean" &&
                method.Parameters.Count==1 &&
                method.Parameters[0].ParameterType.FullName=="UnityEngine.Object")
                return "unity_object_truthiness";
            if(method.HasThis && (method.DeclaringType.FullName==ShaderType ||
                method.DeclaringType.FullName=="UnityEngine.Object"))
                return "shader_instance_receiver";
            if(method.Parameters.Any(p=>p.ParameterType.FullName==ShaderType))
                return "multi_parameter_shader_call_candidate";
            return "other_method_call_unproven_stack_binding";
        }
        if(inst.OpCode.Code is Code.Ldarg or Code.Ldarg_S or
            Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or
            Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or
            Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldnull or Code.Ldstr or
            Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_0 or Code.Ldc_I4_1 or
            Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or
            Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or
            Code.Ldc_I4_M1 or Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8)
            return "additional_stack_operand_pending";
        if(inst.OpCode.Code is Code.Ldfld or Code.Ldsfld)
            return "field_read_candidate";
        if(inst.OpCode.Code is Code.Stfld or Code.Stsfld)
            return "field_store_candidate";
        if(inst.OpCode.Code is Code.Newobj) return "constructor_candidate";
        if(inst.OpCode.Code is Code.Dup) return "duplicate_stack_reference";
        if(inst.OpCode.Code is Code.Ceq or Code.Cgt or Code.Clt)
            return "comparison_consumer";
        if(inst.OpCode.Code is Code.Castclass or Code.Isinst)
            return "runtime_reference_type_check";
        if(inst.OpCode.Code is Code.Box or Code.Unbox_Any)
            return "boxing_or_unboxing_candidate";
        if(inst.OpCode.Code is Code.Br or Code.Br_S or Code.Leave or Code.Leave_S)
            return "unconditional_branch_after_load";
        return "unclassified";
    }

    // Recovered Material object leaves the newobj instruction on the stack.
    // Classify its *next* source instruction only; a game-method handoff is
    // not renderer usage until the callee and object identity are traced.
    private static string SafeMaterialNewobjResultNext(IList<Instruction> il, int at)
    {
        int index=SkipNops(il,at+1);
        if(index>=il.Count)return "unclassified";
        var ins=il[index];
        if(ins.OpCode.Code is Code.Call or Code.Callvirt &&
           ins.Operand is MethodReference call)
        {
            if(call.DeclaringType.FullName=="UnityEngine.Renderer" &&
               call.Name is "set_material" or "set_sharedMaterial" &&
               call.Parameters.Count==1 &&
               call.Parameters[0].ParameterType.FullName=="UnityEngine.Material")
                return "Unity_Renderer_material_assignment_candidate";
            if(call.DeclaringType.FullName=="UnityEngine.Graphics")
                return "Unity_Graphics_direct_call_candidate";
            if(call.DeclaringType.FullName=="UnityEngine.Material")
                return "Unity_Material_method_call_candidate";
            if(call.DeclaringType.FullName.StartsWith(
                   "System.Collections.Generic.List" + "`1<",StringComparison.Ordinal) &&
               call.Name=="Add" &&
               call.Parameters.Count==1 &&
               call.Parameters[0].ParameterType.FullName=="UnityEngine.Material")
                return "typed_Material_collection_add_candidate";
            if(call.DeclaringType.Scope is ModuleDefinition)
                return "own_game_method_handoff_candidate";
            return "other_method_handoff_candidate";
        }
        if(ins.OpCode.Code is Code.Stfld or Code.Stsfld)
            return "field_store_candidate";
        if(ins.OpCode.Code is Code.Stloc or Code.Stloc_S or
            Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)
            return "local_store_candidate";
        if(ins.OpCode.Code==Code.Stelem_Ref)
            return "array_element_store_candidate";
        if(ins.OpCode.Code==Code.Dup)
            return "stack_duplication";
        if(ins.OpCode.Code==Code.Pop)
            return "discard";
        if(ins.OpCode.Code is Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0 or
            Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or
            Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or
            Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldnull)
            return "additional_stack_load_pending";
        return "unclassified";
    }

    private static string SourceMaterialDupeFollowUp(
        IList<Instruction> il, int materialAt, string constructorOwnerType)
    {
        int dupAt=SkipNops(il,materialAt+1);
        if(dupAt>=il.Count || il[dupAt].OpCode.Code!=Code.Dup)
            return "no_immediate_dupe";
        int argAt=SkipNops(il,dupAt+1);
        if(argAt>=il.Count)return "unclassified_after_dupe";
        var arg=il[argAt];
        bool inlineInt=arg.OpCode.Code is Code.Ldc_I4 or Code.Ldc_I4_S or
            Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or
            Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or
            Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I4_M1;
        bool inlineValue=inlineInt || arg.OpCode.Code is Code.Ldstr or Code.Ldnull;
        if(!inlineValue)
            return arg.OpCode.Code is Code.Call or Code.Callvirt
                ? "immediate_method_after_dupe" : "other_after_dupe";
        int methodAt=SkipNops(il,argAt+1);
        if(methodAt>=il.Count ||
           il[methodAt].OpCode.Code is not (Code.Call or Code.Callvirt) ||
           il[methodAt].Operand is not MethodReference method)
            return inlineInt?"integer_argument_without_immediate_call":
                "literal_argument_without_immediate_call";
        bool materialOrObjectSetter=(method.DeclaringType.FullName=="UnityEngine.Material" ||
             method.DeclaringType.FullName=="UnityEngine.Object") &&
             method.HasThis && method.Parameters.Count==1 &&
             method.ReturnType.FullName=="System.Void" &&
             method.Name.StartsWith("set_",StringComparison.Ordinal);
        if(!materialOrObjectSetter)return "post_dupe_other_method_call";
        int afterSetter=SkipNops(il,methodAt+1);
        if(afterSetter<il.Count &&
           il[afterSetter].OpCode.Code==Code.Stfld &&
           il[afterSetter].Operand is FieldReference fr &&
           fr.FieldType.FullName=="UnityEngine.Material" &&
           fr.DeclaringType.FullName==constructorOwnerType)
            return "setter_then_own_Material_field_store";
        if(afterSetter<il.Count && il[afterSetter].OpCode.Code is Code.Stloc or
           Code.Stloc_S or Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)
            return "setter_then_local_store";
        return "setter_then_other_consumer";
    }

    private static FieldDefinition? SourceMaterialDupeOwnField(
        IList<Instruction> il, int materialAt, MethodDefinition ctor)
    {
        int dupIndex=SkipNops(il,materialAt+1);
        if(dupIndex>=il.Count || il[dupIndex].OpCode.Code!=Code.Dup)
            return null;
        int valueIndex=SkipNops(il,dupIndex+1);
        if(valueIndex>=il.Count)return null;
        int setterIndex=SkipNops(il,valueIndex+1);
        if(setterIndex>=il.Count ||
           il[setterIndex].OpCode.Code is not (Code.Call or Code.Callvirt) ||
           il[setterIndex].Operand is not MethodReference m ||
           !m.HasThis || m.Parameters.Count!=1 ||
           m.ReturnType.FullName!="System.Void" ||
           !m.Name.StartsWith("set_",StringComparison.Ordinal) ||
           m.DeclaringType.FullName is not ("UnityEngine.Material" or "UnityEngine.Object"))
            return null;
        int storeIndex=SkipNops(il,setterIndex+1);
        if(storeIndex>=il.Count ||
           il[storeIndex].OpCode.Code!=Code.Stfld ||
           il[storeIndex].Operand is not FieldReference fr ||
           fr.FieldType.FullName!="UnityEngine.Material" ||
           fr.DeclaringType.FullName!=ctor.DeclaringType.FullName)
            return null;
        try
        {
            var def=fr.Resolve();
            return def?.Module==ctor.Module && def.FieldType.FullName=="UnityEngine.Material"
                ? def : null;
        }
        catch(AssemblyResolutionException){return null;}
        catch(ResolutionException){return null;}
    }

    private static bool ImmediateCtorOwnShaderFieldStore(
        IList<Instruction> il, int storeAt, MethodDefinition ctor)
    {
        if(ctor.IsStatic || ctor.Parameters.Count!=3 || storeAt<2 ||
           il[storeAt].OpCode.Code!=Code.Stfld ||
           il[storeAt].Operand is not FieldReference fr ||
           fr.FieldType.FullName!=ShaderType)
            return false;
        int value=storeAt-1;
        for(int n=0;value>=0 && il[value].OpCode.Code==Code.Nop && n<4;n++)
            value--;
        if(value<1)return false;
        var last=il[value];
        // Instance ctor uses ldarg.3 for the third formal parameter.
        bool lastArg=last.OpCode.Code==Code.Ldarg_3 ||
            (last.OpCode.Code is Code.Ldarg or Code.Ldarg_S &&
             last.Operand is ParameterDefinition p && p.Index==2 &&
             p.ParameterType.FullName==ShaderType);
        int receiver=value-1;
        for(int n=0;receiver>=0 && il[receiver].OpCode.Code==Code.Nop && n<4;n++)
            receiver--;
        if(!lastArg || receiver<0 || il[receiver].OpCode.Code!=Code.Ldarg_0)
            return false;
        return fr.DeclaringType.FullName==ctor.DeclaringType.FullName;
    }

    private static FieldDefinition? ResolvedShaderField(Instruction x, ModuleDefinition module)
    {
        if(x.OpCode.Code is not (Code.Stfld or Code.Stsfld or Code.Ldfld or Code.Ldsfld))
            return null;
        if(x.Operand is not FieldReference fr || fr.FieldType.FullName != ShaderType)
            return null;
        try
        {
            var def=fr.Resolve();
            return def is not null && def.Module==module && def.FieldType.FullName==ShaderType
                ? def : null;
        }
        catch(AssemblyResolutionException) { return null; }
        catch(ResolutionException) { return null; }
    }

    private static IEnumerable<TypeDefinition> Types(TypeDefinition t)
    {
        yield return t;
        foreach(var n in t.NestedTypes)
            foreach(var item in Types(n)) yield return item;
    }

    private static object Scan(AssemblyDefinition asm, string target, AssemblyDefinition core, string? memberName=null, string? memberOutput=null)
    {
        var methods=asm.Modules.SelectMany(m=>m.Types.SelectMany(Types))
            .SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        int sourceLiterals=0,totalTypedFind=0,directFind=0;
        var sources=new List<(MethodDefinition Method,int At,FieldDefinition? Field,VariableDefinition? Local,string Kind)>();
        foreach(var m in methods)
        {
            var il=m.Body.Instructions;
            for(int i=0;i<il.Count;i++)
            {
                if(Literal(il[i],target)) sourceLiterals++;
                if(!TypedFind(il[i])) continue;
                totalTypedFind++;
                if(!Direct(il,i,target)) continue;
                directFind++;
                int n=SkipNops(il,i+1);
                string kind="unresolved";
                FieldDefinition? f=null;
                VariableDefinition? local=null;
                if(n<il.Count)
                {
                    if(il[n].OpCode.Code is Code.Stfld or Code.Stsfld)
                    {
                        f=ResolvedShaderField(il[n],m.Module);
                        kind=f is null ? "unresolved" :
                            (il[n].OpCode.Code==Code.Stfld ? "instance_shader_field" : "static_shader_field");
                    }
                    else if(il[n].OpCode.Code is Code.Stloc or Code.Stloc_S or
                            Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)
                    {
                        local=TypedShaderLocal(m,il[n],false);
                        kind=local is null?"unresolved":"shader_local_unfollowed";
                    }
                    else if(il[n].OpCode.Code==Code.Ret && m.ReturnType.FullName==ShaderType)
                        kind="shader_return";
                    else if(il[n].OpCode.Code==Code.Pop)
                        kind="discarded_pop";
                    else if(MaterialShaderCtor(il[n]))
                        kind="direct_material_constructor";
                }
                sources.Add((m,i,f,local,kind));
            }
        }
        // Fail closed if new source identity/permutation changed. This count is
        // independently established by CI43300958608 and is not a guessed call.
        if(sourceLiterals!=1 || directFind!=1 || sources.Count!=1)
            throw new InvalidOperationException("source_Spectrum_typed_Find_identity_drift");
        var source=sources[0];
        int resolvedField=source.Field is null?0:1;
        int fieldReads=0,fieldReadMethods=0,fieldToMaterialCtor=0;
        int fieldReaderMethodsWithCtor=0;
        if(source.Field is not null)
        {
            foreach(var method in methods)
            {
                var il=method.Body.Instructions;
                int inMethod=0;
                for(int i=0;i<il.Count;i++)
                {
                    if(il[i].OpCode.Code is not (Code.Ldfld or Code.Ldsfld))
                        continue;
                    var def=ResolvedShaderField(il[i],method.Module);
                    if(def!=source.Field)continue;
                    inMethod++;
                    int j=SkipNops(il,i+1);
                    if(j<il.Count && MaterialShaderCtor(il[j]))fieldToMaterialCtor++;
                }
                if(inMethod>0)
                {
                    fieldReads+=inMethod;fieldReadMethods++;
                    if(il.Any(MaterialShaderCtor))fieldReaderMethodsWithCtor++;
                }
            }
        }
        // Follow the exact typed source shader-local in its original method.
        // Stop at the first control-flow boundary or local overwrite; linear
        // candidates must never be promoted to interprocedural runtime proof.
        int sourceLocalResolved=source.Local is null?0:1;
        int localLinearLoads=0,localLinearReturns=0,localLinearMaterialCtors=0;
        int localLinearShaderFieldStores=0,localLinearOneShaderCallArgs=0;
        int localLinearOtherConsumers=0,localLinearBoundaries=0,localOverwrites=0;
        int localCfgReachedInstructionCount=0,localCfgBranchNodes=0;
        int localCfgLoadsWithNoOverwriteOnSomePath=0;
        int localCfgShaderReturnCandidates=0,localCfgMaterialCtorCandidates=0;
        int localCfgFieldStoreCandidates=0,localCfgTypedShaderCallCandidates=0;
        int localCfgUnclassifiedConsumers=0,localCfgOverwriteBoundaries=0;
        int localCfgBranchGuardConsumers=0,localCfgUnityObjectTruthiness=0;
        int localCfgNullEqualityConsumers=0,localCfgUnityObjectNullComparison=0;
        int localCfgShaderInstanceReceivers=0,localCfgAliases=0,localCfgDiscards=0;
        int localCfgExtraStackOperand=0,localCfgFieldRead=0,localCfgFieldStore=0;
        int localCfgConstructor=0,localCfgDuplicate=0,localCfgComparison=0;
        int localCfgRuntimeTypeCheck=0,localCfgBoxing=0,localCfgUnconditionalBranch=0;
        int localCfgOtherMethodCall=0,localCfgMultiArgShaderCall=0;
        int localCfgCtorExactMaterial=0,localCfgCtorLastExactShader=0;
        int localCfgCtorHasExactShader=0,localCfgCtorGameOwned=0;
        int localCfgCtorUnityEngineOther=0,localCfgCtorOther=0;
        int localCfgCtorParameterCount=0;
        int localCfgOwnCtorResolvedWithBody=0,localCfgOwnCtorBodyInstructions=0;
        int localCfgOwnCtorShaderFieldStoreCandidates=0;
        int localCfgOwnCtorDirectLastShaderArgFieldStores=0;
        int localCfgOwnCtorNewUnityMaterialShader=0;
        int localCfgOwnCtorUnityMaterialShaderSetterCalls=0;
        int localCfgOwnCtorGraphicsCalls=0,localCfgOwnCtorRenderTextureCalls=0;
        int localCfgOwnCtorMaterialDirectLastShaderArgument=0;
        int localCfgOwnCtorMaterialDirectFieldStore=0;
        int localCfgOwnCtorMaterialLocalStore=0;
        int localCfgOwnCtorMatNextRenderer=0,localCfgOwnCtorMatNextGraphics=0;
        int localCfgOwnCtorMatNextMaterialMethod=0,localCfgOwnCtorMatNextCollection=0;
        int localCfgOwnCtorMatNextOwnMethod=0,localCfgOwnCtorMatNextOtherMethod=0;
        int localCfgOwnCtorMatNextField=0,localCfgOwnCtorMatNextLocal=0;
        int localCfgOwnCtorMatNextArray=0,localCfgOwnCtorMatNextDup=0;
        int localCfgOwnCtorMatNextPop=0,localCfgOwnCtorMatNextExtraLoad=0;
        int localCfgOwnCtorMatNextUnknown=0;
        int localCfgMatDupeSetterOwnField=0,localCfgMatDupeSetterLocal=0;
        int localCfgMatDupeSetterOther=0,localCfgMatDupePostCallOther=0;
        int localCfgMatDupeIntNoCall=0,localCfgMatDupeLiteralNoCall=0;
        int localCfgMatDupeImmediateCall=0,localCfgMatDupeOther=0;
        FieldDefinition? sourceDynamicSpectrumMaterialField=null;
        int sourceMaterialFieldReaderSites=0,sourceMaterialFieldReaderMethods=0;
        int sourceMaterialFieldImmediateMaterialInstanceCalls=0;
        int sourceMaterialFieldReaderMethodsWithGraphics=0;
        int sourceMaterialFieldReaderMethodsWithRenderer=0;
        int sourceMaterialFieldReaderMethodsWithRenderTexture=0;
        int sourceMaterialSourceToGraphicsTypedArgs=0;
        int sourceMaterialSourceToGraphicsBlitTypedArgs=0;
        int sourceMaterialSourceToGraphicsOtherTypedArgs=0;
        int sourceMaterialSourceToRenderTextureTypedArgs=0;
        int sourceMaterialSourceToOtherMethodTypedArgs=0;
        int sourceMaterialSourceToMaterialReceiverCalls=0;
        int sourceMaterialIntraBlockFieldStores=0;
        int sourceMaterialIntraBlockLocalStores=0;
        int sourceMaterialSourceTracesReachedBranch=0;
        int sourceMaterialSourceTracesStoppedUnsupported=0;
        var sourceSpectrumPassHits=new Dictionary<(MethodDefinition,int),string>();
        var sourceSpectrumDefinitionHits=new Dictionary<(MethodDefinition,int),(string Category,string Shape)>();
        var sourceSpectrumTextureRows=new Dictionary<string,SpectrumBlitTextureFlow.Row>();
        var sourceSpectrumProducerRows=new Dictionary<string,string>();
        var sourceSpectrumFieldSlots=new List<(string Slot,FieldDefinition Field)>();
        var sourceSpectrumWrappers=new Dictionary<string,SpectrumBlitResourceIdentity.Wrapper>();
        var sourceSpectrumReturnRows=new Dictionary<string,SpectrumProducerReturnFlow.Row>();
        var sourceSpectrumProducerMethods=new List<(string Slot,MethodDefinition Method)>();
        var sourceSpectrumReturnFields=new List<(string Slot,FieldDefinition Field)>();
        if(source.Local is not null)
        {
            var il=source.Method.Body.Instructions;
            int store=SkipNops(il,source.At+1);
            for(int i=store+1;i<il.Count;i++)
            {
                if(il[i].OpCode.FlowControl is FlowControl.Branch
                    or FlowControl.Cond_Branch or FlowControl.Return
                    or FlowControl.Throw)
                {
                    localLinearBoundaries++;
                    break;
                }
                if(TypedShaderLocal(source.Method,il[i],false)==source.Local)
                {
                    localOverwrites++;
                    break;
                }
                if(TypedShaderLocal(source.Method,il[i],true)!=source.Local)
                    continue;
                localLinearLoads++;
                int j=SkipNops(il,i+1);
                if(j>=il.Count){localLinearOtherConsumers++;continue;}
                Instruction next=il[j];
                if(MaterialShaderCtor(next))localLinearMaterialCtors++;
                else if(next.OpCode.Code==Code.Ret &&
                        source.Method.ReturnType.FullName==ShaderType)
                    localLinearReturns++;
                else if(next.OpCode.Code is Code.Stfld or Code.Stsfld &&
                        ResolvedShaderField(next,source.Method.Module) is not null)
                    localLinearShaderFieldStores++;
                else if(TypedSingleShaderCall(next))
                    localLinearOneShaderCallArgs++;
                else localLinearOtherConsumers++;
            }
            // A conservative intra-procedural graph traversal. Branches and
            // loops are traversed, but local overwrites terminate that path.
            // Source-local loads are CANDIDATES, never runtime truth: CFG
            // path-existence is not proof of actual execution or SSA parity.
            var instructionIndex=il.Select((instruction,index)=>(instruction,index))
                .ToDictionary(x=>x.instruction,x=>x.index);
            var pending=new Stack<int>();
            var visited=new HashSet<int>();
            var recordedLoads=new HashSet<int>();
            pending.Push(store+1);
            void Enqueue(Instruction? instruction)
            {
                if(instruction is null || !instructionIndex.TryGetValue(instruction,out int index))
                    throw new InvalidOperationException("source_CIL_branch_target_unverified");
                pending.Push(index);
            }
            while(pending.Count>0)
            {
                int i=pending.Pop();
                if(i<0 || i>=il.Count || !visited.Add(i))continue;
                if(visited.Count>16384)
                    throw new InvalidOperationException("source_CIL_Cfg_probe_budget_exceeded");
                var inst=il[i];
                if(TypedShaderLocal(source.Method,inst,false)==source.Local)
                {
                    localCfgOverwriteBoundaries++;
                    continue;
                }
                var localLoad=TypedShaderLocal(source.Method,inst,true)==source.Local;
                if(localLoad && recordedLoads.Add(i))
                {
                    localCfgLoadsWithNoOverwriteOnSomePath++;
                    string shape=SafeShaderLocalConsumer(il,i);
                    if(shape=="reference_branch_guard")localCfgBranchGuardConsumers++;
                    if(shape=="unity_object_truthiness")localCfgUnityObjectTruthiness++;
                    if(shape=="null_equality_check")localCfgNullEqualityConsumers++;
                    if(shape=="unity_object_null_comparison")localCfgUnityObjectNullComparison++;
                    if(shape=="shader_instance_receiver")localCfgShaderInstanceReceivers++;
                    if(shape=="local_alias_candidate")localCfgAliases++;
                    if(shape=="discard")localCfgDiscards++;
                    if(shape=="additional_stack_operand_pending")localCfgExtraStackOperand++;
                    if(shape=="field_read_candidate")localCfgFieldRead++;
                    if(shape=="field_store_candidate")localCfgFieldStore++;
                    if(shape=="constructor_candidate")localCfgConstructor++;
                    if(shape=="constructor_candidate")
                    {
                        int ctorAt=SkipNops(il,i+1);
                        if(il[ctorAt].Operand is not MethodReference constructor ||
                           constructor.Name!=".ctor")
                            throw new InvalidOperationException("source_CIL_ctor_operand_invalid");
                        localCfgCtorParameterCount+=constructor.Parameters.Count;
                        if(constructor.DeclaringType.FullName=="UnityEngine.Material")
                            localCfgCtorExactMaterial++;
                        else if(constructor.DeclaringType.Namespace.StartsWith("UnityEngine",
                                 StringComparison.Ordinal))
                            localCfgCtorUnityEngineOther++;
                        else if(constructor.DeclaringType.Scope is ModuleDefinition)
                            localCfgCtorGameOwned++;
                        else
                            localCfgCtorOther++;
                        if(constructor.Parameters.Any(p=>p.ParameterType.FullName==ShaderType))
                            localCfgCtorHasExactShader++;
                        if(constructor.Parameters.Count>0 &&
                           constructor.Parameters[^1].ParameterType.FullName==ShaderType)
                            localCfgCtorLastExactShader++;
                        // Follow the *original* same-module constructor, never
                        // infer its implementation from a Unity API guess.
                        if(constructor.DeclaringType.Scope is ModuleDefinition)
                        {
                            MethodDefinition? originalCtor;
                            try {originalCtor=constructor.Resolve();}
                            catch(AssemblyResolutionException) {originalCtor=null;}
                            catch(ResolutionException) {originalCtor=null;}
                            if(originalCtor is not null &&
                               originalCtor.Module==source.Method.Module &&
                               originalCtor.HasBody)
                            {
                                localCfgOwnCtorResolvedWithBody++;
                                var ctorIl=originalCtor.Body.Instructions;
                                localCfgOwnCtorBodyInstructions+=ctorIl.Count;
                                for(int j=0;j<ctorIl.Count;j++)
                                {
                                    var ci=ctorIl[j];
                                    if(ci.OpCode.Code==Code.Stfld &&
                                       ci.Operand is FieldReference fr &&
                                       fr.FieldType.FullName==ShaderType)
                                    {
                                        localCfgOwnCtorShaderFieldStoreCandidates++;
                                        if(ImmediateCtorOwnShaderFieldStore(
                                            ctorIl,j,originalCtor))
                                            localCfgOwnCtorDirectLastShaderArgFieldStores++;
                                    }
                                    if(MaterialShaderCtor(ci))
                                    {
                                        localCfgOwnCtorNewUnityMaterialShader++;
                                        int prev=j-1;
                                        for(int n=0;prev>=0 && ctorIl[prev].OpCode.Code==Code.Nop && n<4;n++)
                                            prev--;
                                        bool provenLastOriginalShader=prev>=0 &&
                                            (ctorIl[prev].OpCode.Code==Code.Ldarg_3 ||
                                             (ctorIl[prev].OpCode.Code is Code.Ldarg or Code.Ldarg_S &&
                                              ctorIl[prev].Operand is ParameterDefinition parameter &&
                                              parameter.Index==2 &&
                                              parameter.ParameterType.FullName==ShaderType));
                                        if(provenLastOriginalShader)
                                            localCfgOwnCtorMaterialDirectLastShaderArgument++;
                                        int postNewMaterialIndex=SkipNops(ctorIl,j+1);
                                        if(postNewMaterialIndex<ctorIl.Count &&
                                           ctorIl[postNewMaterialIndex].OpCode.Code==Code.Stfld &&
                                           ctorIl[postNewMaterialIndex].Operand is FieldReference matField &&
                                           matField.FieldType.FullName=="UnityEngine.Material" &&
                                           matField.DeclaringType.FullName==originalCtor.DeclaringType.FullName)
                                            localCfgOwnCtorMaterialDirectFieldStore++;
                                        if(postNewMaterialIndex<ctorIl.Count &&
                                           ctorIl[postNewMaterialIndex].OpCode.Code is Code.Stloc or Code.Stloc_S or
                                              Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)
                                            localCfgOwnCtorMaterialLocalStore++;
                                        string materialNext=SafeMaterialNewobjResultNext(ctorIl,j);
                                        string postDupe=SourceMaterialDupeFollowUp(ctorIl,j,
                                            originalCtor.DeclaringType.FullName);
                                        if(postDupe=="setter_then_own_Material_field_store")
                                        {
                                            localCfgMatDupeSetterOwnField++;
                                            var resolvedMaterial=SourceMaterialDupeOwnField(
                                                ctorIl,j,originalCtor);
                                            if(resolvedMaterial is null)
                                                throw new InvalidOperationException("source_dynamic_Material_field_identity_missing");
                                            if(sourceDynamicSpectrumMaterialField is not null &&
                                               sourceDynamicSpectrumMaterialField!=resolvedMaterial)
                                                throw new InvalidOperationException("multiple_source_dynamic_Material_field_identities");
                                            sourceDynamicSpectrumMaterialField=resolvedMaterial;
                                        }
                                        else if(postDupe=="setter_then_local_store")localCfgMatDupeSetterLocal++;
                                        else if(postDupe=="setter_then_other_consumer")localCfgMatDupeSetterOther++;
                                        else if(postDupe=="post_dupe_other_method_call")localCfgMatDupePostCallOther++;
                                        else if(postDupe=="integer_argument_without_immediate_call")localCfgMatDupeIntNoCall++;
                                        else if(postDupe=="literal_argument_without_immediate_call")localCfgMatDupeLiteralNoCall++;
                                        else if(postDupe=="immediate_method_after_dupe")localCfgMatDupeImmediateCall++;
                                        else if(postDupe=="other_after_dupe")localCfgMatDupeOther++;
                                        if(materialNext=="Unity_Renderer_material_assignment_candidate")localCfgOwnCtorMatNextRenderer++;
                                        else if(materialNext=="Unity_Graphics_direct_call_candidate")localCfgOwnCtorMatNextGraphics++;
                                        else if(materialNext=="Unity_Material_method_call_candidate")localCfgOwnCtorMatNextMaterialMethod++;
                                        else if(materialNext=="typed_Material_collection_add_candidate")localCfgOwnCtorMatNextCollection++;
                                        else if(materialNext=="own_game_method_handoff_candidate")localCfgOwnCtorMatNextOwnMethod++;
                                        else if(materialNext=="other_method_handoff_candidate")localCfgOwnCtorMatNextOtherMethod++;
                                        else if(materialNext=="field_store_candidate")localCfgOwnCtorMatNextField++;
                                        else if(materialNext=="local_store_candidate")localCfgOwnCtorMatNextLocal++;
                                        else if(materialNext=="array_element_store_candidate")localCfgOwnCtorMatNextArray++;
                                        else if(materialNext=="stack_duplication")localCfgOwnCtorMatNextDup++;
                                        else if(materialNext=="discard")localCfgOwnCtorMatNextPop++;
                                        else if(materialNext=="additional_stack_load_pending")localCfgOwnCtorMatNextExtraLoad++;
                                        else localCfgOwnCtorMatNextUnknown++;
                                    }
                                    if(ci.OpCode.Code is Code.Call or Code.Callvirt &&
                                       ci.Operand is MethodReference call)
                                    {
                                        if(call.DeclaringType.FullName=="UnityEngine.Material" &&
                                           call.Name=="set_shader" &&
                                           call.Parameters.Count==1 &&
                                           call.Parameters[0].ParameterType.FullName==ShaderType)
                                            localCfgOwnCtorUnityMaterialShaderSetterCalls++;
                                        if(call.DeclaringType.FullName=="UnityEngine.Graphics")
                                            localCfgOwnCtorGraphicsCalls++;
                                        if(call.DeclaringType.FullName=="UnityEngine.RenderTexture")
                                            localCfgOwnCtorRenderTextureCalls++;
                                    }
                                }
                            }
                        }
                    }
                    if(shape=="duplicate_stack_reference")localCfgDuplicate++;
                    if(shape=="comparison_consumer")localCfgComparison++;
                    if(shape=="runtime_reference_type_check")localCfgRuntimeTypeCheck++;
                    if(shape=="boxing_or_unboxing_candidate")localCfgBoxing++;
                    if(shape=="unconditional_branch_after_load")localCfgUnconditionalBranch++;
                    if(shape=="other_method_call_unproven_stack_binding")localCfgOtherMethodCall++;
                    if(shape=="multi_parameter_shader_call_candidate")localCfgMultiArgShaderCall++;
                    int next=SkipNops(il,i+1);
                    if(next>=il.Count)localCfgUnclassifiedConsumers++;
                    else if(MaterialShaderCtor(il[next]))localCfgMaterialCtorCandidates++;
                    else if(il[next].OpCode.Code==Code.Ret &&
                            source.Method.ReturnType.FullName==ShaderType)
                        localCfgShaderReturnCandidates++;
                    else if(il[next].OpCode.Code is Code.Stfld or Code.Stsfld &&
                            ResolvedShaderField(il[next],source.Method.Module) is not null)
                        localCfgFieldStoreCandidates++;
                    else if(TypedSingleShaderCall(il[next]))
                        localCfgTypedShaderCallCandidates++;
                    else localCfgUnclassifiedConsumers++;
                }
                var flow=inst.OpCode.FlowControl;
                if(flow is FlowControl.Return or FlowControl.Throw)continue;
                if(flow==FlowControl.Branch)
                {
                    localCfgBranchNodes++;
                    Enqueue(inst.Operand as Instruction);
                    continue;
                }
                if(flow==FlowControl.Cond_Branch)
                {
                    localCfgBranchNodes++;
                    if(inst.Operand is Instruction branchTarget) Enqueue(branchTarget);
                    else if(inst.Operand is Instruction[] targets)
                    {
                        foreach(var targetOfSwitch in targets)Enqueue(targetOfSwitch);
                    }
                    else throw new InvalidOperationException("source_conditional_branch_target_invalid");
                }
                if(i+1<il.Count)pending.Push(i+1);
            }
            localCfgReachedInstructionCount=visited.Count;
        }
        // Search only the exact resolved, source-owned Material field. This
        // confirms the object survives construction; method-level renderer
        // calls are candidates until the same object reaches that call.
        if(sourceDynamicSpectrumMaterialField is not null)
        {
            foreach(var method in methods)
            {
                bool seenInMethod=false;
                var bodyIl=method.Body.Instructions;
                for(int j=0;j<bodyIl.Count;j++)
                {
                    var ins=bodyIl[j];
                    if(ins.OpCode.Code is not (Code.Ldfld or Code.Ldsfld) ||
                       ins.Operand is not FieldReference fr ||
                       fr.FieldType.FullName!="UnityEngine.Material")
                        continue;
                    FieldDefinition? resolved;
                    try {resolved=fr.Resolve();}
                    catch(AssemblyResolutionException){resolved=null;}
                    catch(ResolutionException){resolved=null;}
                    if(resolved!=sourceDynamicSpectrumMaterialField)continue;
                    sourceMaterialFieldReaderSites++;
                    seenInMethod=true;
                    // Independently trace exact operand provenance in the
                    // same straight-line CIL region; method co-presence alone
                    // must NOT turn into a purported Graphics argument.
                    var flow = OriginalMaterialCallFlow.Trace(method,j);
                    foreach(var hit in SpectrumBlitPassFlow.Trace(method,j)) {
                        var key=(method,hit.Index);
                        if(sourceSpectrumPassHits.TryGetValue(key,out var prior) && prior!=hit.Category)
                            throw new InvalidOperationException("source_pass_category_conflict");
                        sourceSpectrumPassHits[key]=hit.Category;
                    }
                    foreach(var hit in SpectrumBlitPassFlow.Trace(method,j,core)) {
                        var key=(method,hit.Index);var value=(hit.Category,hit.Shape);
                        if(sourceSpectrumDefinitionHits.TryGetValue(key,out var priorDefinition) && priorDefinition!=value)
                            throw new InvalidOperationException("source_definition_category_conflict");
                        sourceSpectrumDefinitionHits[key]=value;
                    }
                    sourceMaterialSourceToGraphicsTypedArgs += flow.GraphicsMaterialArguments;
                    sourceMaterialSourceToGraphicsBlitTypedArgs += flow.GraphicsBlitMaterialArguments;
                    sourceMaterialSourceToGraphicsOtherTypedArgs += flow.GraphicsOtherMaterialArguments;
                    sourceMaterialSourceToRenderTextureTypedArgs += flow.RenderTextureMaterialArguments;
                    sourceMaterialSourceToOtherMethodTypedArgs += flow.OtherMethodMaterialArguments;
                    sourceMaterialSourceToMaterialReceiverCalls += flow.MaterialReceiverCalls;
                    sourceMaterialIntraBlockFieldStores += flow.MaterialFieldStores;
                    sourceMaterialIntraBlockLocalStores += flow.MaterialLocalStores;
                    if(flow.ReachedBranchBoundary)sourceMaterialSourceTracesReachedBranch++;
                    if(flow.UnsupportedInstruction)sourceMaterialSourceTracesStoppedUnsupported++;
                    int next=SkipNops(bodyIl,j+1);
                    if(next<bodyIl.Count &&
                       bodyIl[next].OpCode.Code is Code.Call or Code.Callvirt &&
                       bodyIl[next].Operand is MethodReference invoked &&
                       invoked.HasThis &&
                       invoked.DeclaringType.FullName=="UnityEngine.Material")
                        sourceMaterialFieldImmediateMaterialInstanceCalls++;
                }
                if(!seenInMethod)continue;
                sourceMaterialFieldReaderMethods++;
                if(bodyIl.Any(x=>x.OpCode.Code is Code.Call or Code.Callvirt &&
                    x.Operand is MethodReference m &&
                    m.DeclaringType.FullName=="UnityEngine.Graphics"))
                    sourceMaterialFieldReaderMethodsWithGraphics++;
                if(bodyIl.Any(x=>x.OpCode.Code is Code.Call or Code.Callvirt &&
                    x.Operand is MethodReference m &&
                    m.DeclaringType.FullName=="UnityEngine.Renderer"))
                    sourceMaterialFieldReaderMethodsWithRenderer++;
                if(bodyIl.Any(x=>x.OpCode.Code is Code.Call or Code.Callvirt &&
                    x.Operand is MethodReference m &&
                    m.DeclaringType.FullName=="UnityEngine.RenderTexture"))
                    sourceMaterialFieldReaderMethodsWithRenderTexture++;
            }
        }
        if(sourceDynamicSpectrumMaterialField!=null) {
            foreach(var kv in sourceSpectrumDefinitionHits) {
                if(!sourceSpectrumTextureRows.TryAdd(kv.Value.Category,SpectrumBlitTextureFlow.Trace(kv.Key.Item1,kv.Key.Item2,
                    sourceDynamicSpectrumMaterialField,kv.Value.Category,core,operands=>{
                        string key=kv.Value.Category;
                        sourceSpectrumProducerRows.Add(key,SpectrumBlitResourceIdentity.Producer(operands.SourceProducer,kv.Key.Item1.Module,core));
                        if(operands.SourceField!=null)sourceSpectrumFieldSlots.Add((key+"_source",operands.SourceField));
                        if(operands.TargetField!=null)sourceSpectrumFieldSlots.Add((key+"_target",operands.TargetField));
                        sourceSpectrumWrappers.Add(key,SpectrumBlitResourceIdentity.Forward(operands.Call,core));
                        var origin=SpectrumProducerReturnFlow.Inspect(operands.SourceProducer,kv.Key.Item1.Module,core);
                        sourceSpectrumReturnRows.Add(key,origin.Summary);
                        if(origin.Definition!=null)sourceSpectrumProducerMethods.Add((key,origin.Definition));
                        foreach(var field in origin.Fields)sourceSpectrumReturnFields.Add((key+"_producer_return",field));
                    })))
                    throw new InvalidOperationException("duplicate_pass_texture_row");
            }
        }
        var spectrumAllocationCensus=SpectrumFieldStoreFlow.ScanWithAllocations(methods,sourceSpectrumFieldSlots.Concat(sourceSpectrumReturnFields),core);
        if(memberName!=null&&memberOutput!=null){
            if(sourceDynamicSpectrumMaterialField==null)throw new InvalidOperationException("member_source_material_field");
            var exactPasses=sourceSpectrumDefinitionHits.Select(k=>(k.Key.Item1,k.Key.Item2,k.Value.Category)).ToArray();
            var memberReport=SpectrumMemberProducer.Scan(methods,sourceDynamicSpectrumMaterialField,core,memberName,exactPasses,spectrumAllocationCensus.ExactSites);
            string safe=JsonSerializer.Serialize(memberReport);
            if(safe.Length>32768)throw new InvalidOperationException("member_safe_report_budget");
            File.WriteAllText(memberOutput,safe+"\n");
        }
        return new {
            status="SOURCE_AUTHENTIC_SPECTRUM_TYPED_SHADERFIND_RESULT_FLOW_CENSUS",
            original_Spectrum_Shader_mName_SHA_authenticated=true,
            original_Assembly_CSharp_DLL_SHA_authenticated=true,
            original_compiled_method_bodies_scanned=methods.Length,
            total_typed_UnityEngine_Shader_Find_calls=totalTypedFind,
            exact_original_name_literal_sites=sourceLiterals,
            exact_original_name_direct_typed_Shader_Find_calls=directFind,
            source_return_immediate_instance_shader_field=source.Kind=="instance_shader_field"?1:0,
            source_return_immediate_static_shader_field=source.Kind=="static_shader_field"?1:0,
            source_return_immediate_shader_local_unfollowed=source.Kind=="shader_local_unfollowed"?1:0,
            source_return_immediate_shader_return=source.Kind=="shader_return"?1:0,
            source_return_immediate_direct_material_constructor=source.Kind=="direct_material_constructor"?1:0,
            source_return_immediate_discarded=source.Kind=="discarded_pop"?1:0,
            source_return_immediate_unresolved=source.Kind=="unresolved"?1:0,
            original_Shader_field_definition_resolved=resolvedField,
            original_Shader_field_loads=fieldReads,
            original_Shader_field_reader_methods=fieldReadMethods,
            original_Shader_field_reader_methods_containing_Material_Shader_ctor=fieldReaderMethodsWithCtor,
            original_Shader_field_loads_directly_into_Material_ctor=fieldToMaterialCtor,
            original_source_Shader_local_resolved=sourceLocalResolved,
            source_local_linear_basic_block_loads=localLinearLoads,
            source_local_linear_shader_returns=localLinearReturns,
            source_local_linear_Material_Shader_ctor_candidates=localLinearMaterialCtors,
            source_local_linear_typed_Shader_field_store_candidates=localLinearShaderFieldStores,
            source_local_linear_typed_oneShader_argument_call_candidates=localLinearOneShaderCallArgs,
            source_local_linear_unclassified_uses=localLinearOtherConsumers,
            source_local_linear_control_flow_boundaries=localLinearBoundaries,
            source_local_linear_overwrites=localOverwrites,
            source_local_interprocedural_runtime_equivalence_proven=false,
            source_local_cfg_reached_instructions=localCfgReachedInstructionCount,
            source_local_cfg_branch_nodes=localCfgBranchNodes,
            source_local_cfg_loads_before_overwrite_on_some_path=localCfgLoadsWithNoOverwriteOnSomePath,
            source_local_cfg_shader_return_candidates=localCfgShaderReturnCandidates,
            source_local_cfg_Material_ctor_candidates=localCfgMaterialCtorCandidates,
            source_local_cfg_typed_Shader_field_store_candidates=localCfgFieldStoreCandidates,
            source_local_cfg_typed_Shader_argument_call_candidates=localCfgTypedShaderCallCandidates,
            source_local_cfg_unclassified_uses=localCfgUnclassifiedConsumers,
            source_local_cfg_actual_next_reference_branch_guard=localCfgBranchGuardConsumers,
            source_local_cfg_actual_next_Unity_Object_truthiness=localCfgUnityObjectTruthiness,
            source_local_cfg_actual_next_null_equality_check=localCfgNullEqualityConsumers,
            source_local_cfg_actual_next_Unity_Object_null_comparison=localCfgUnityObjectNullComparison,
            source_local_cfg_actual_next_Shader_instance_receiver=localCfgShaderInstanceReceivers,
            source_local_cfg_actual_next_local_alias_candidate=localCfgAliases,
            source_local_cfg_actual_next_discarded=localCfgDiscards,
            source_local_cfg_actual_next_additional_stack_operand_pending=localCfgExtraStackOperand,
            source_local_cfg_actual_next_field_read_candidate=localCfgFieldRead,
            source_local_cfg_actual_next_field_store_candidate=localCfgFieldStore,
            source_local_cfg_actual_next_constructor_candidate=localCfgConstructor,
            source_local_cfg_next_ctor_declaring_type_is_UnityEngine_Material=localCfgCtorExactMaterial,
            source_local_cfg_next_ctor_declaring_type_is_other_UnityEngine=localCfgCtorUnityEngineOther,
            source_local_cfg_next_ctor_declaring_type_is_own_managed_module=localCfgCtorGameOwned,
            source_local_cfg_next_ctor_declaring_type_other=localCfgCtorOther,
            source_local_cfg_next_ctor_parameter_count_sum=localCfgCtorParameterCount,
            source_local_cfg_next_ctor_has_exact_UnityEngine_Shader_parameter=localCfgCtorHasExactShader,
            source_local_cfg_next_ctor_last_parameter_exact_Shader=localCfgCtorLastExactShader,
            source_local_cfg_next_own_ctor_resolved_body=localCfgOwnCtorResolvedWithBody,
            source_local_cfg_next_own_ctor_body_instructions=localCfgOwnCtorBodyInstructions,
            source_local_cfg_next_own_ctor_shader_field_stores=localCfgOwnCtorShaderFieldStoreCandidates,
            source_local_cfg_next_own_ctor_direct_last_shader_arg_field_stores=localCfgOwnCtorDirectLastShaderArgFieldStores,
            source_local_cfg_next_own_ctor_Unity_Material_Shader_newobj=localCfgOwnCtorNewUnityMaterialShader,
            source_local_cfg_next_own_ctor_Unity_Material_immediate_original_last_Shader_argument=localCfgOwnCtorMaterialDirectLastShaderArgument,
            source_local_cfg_next_own_ctor_Unity_Material_direct_own_field_store=localCfgOwnCtorMaterialDirectFieldStore,
            source_local_cfg_next_own_ctor_Unity_Material_direct_local_store=localCfgOwnCtorMaterialLocalStore,
            source_local_cfg_own_ctor_Material_result_next_Renderer_candidate=localCfgOwnCtorMatNextRenderer,
            source_local_cfg_own_ctor_Material_result_next_Graphics_candidate=localCfgOwnCtorMatNextGraphics,
            source_local_cfg_own_ctor_Material_result_next_Material_method_candidate=localCfgOwnCtorMatNextMaterialMethod,
            source_local_cfg_own_ctor_Material_result_next_typed_collection_add_candidate=localCfgOwnCtorMatNextCollection,
            source_local_cfg_own_ctor_Material_result_next_own_game_method_handoff_candidate=localCfgOwnCtorMatNextOwnMethod,
            source_local_cfg_own_ctor_Material_result_next_other_method_handoff_candidate=localCfgOwnCtorMatNextOtherMethod,
            source_local_cfg_own_ctor_Material_result_next_field_store_candidate=localCfgOwnCtorMatNextField,
            source_local_cfg_own_ctor_Material_result_next_local_store_candidate=localCfgOwnCtorMatNextLocal,
            source_local_cfg_own_ctor_Material_result_next_array_element_store_candidate=localCfgOwnCtorMatNextArray,
            source_local_cfg_own_ctor_Material_result_next_stack_duplication=localCfgOwnCtorMatNextDup,
            source_local_cfg_own_ctor_Material_result_next_discarded=localCfgOwnCtorMatNextPop,
            source_local_cfg_own_ctor_Material_result_next_extra_stack_operand=localCfgOwnCtorMatNextExtraLoad,
            source_local_cfg_own_ctor_Material_result_next_unclassified=localCfgOwnCtorMatNextUnknown,
            source_local_cfg_own_ctor_Material_dupe_then_setter_then_own_Material_field=localCfgMatDupeSetterOwnField,
            source_local_cfg_own_ctor_Material_dupe_then_setter_then_local=localCfgMatDupeSetterLocal,
            source_local_cfg_own_ctor_Material_dupe_then_setter_other=localCfgMatDupeSetterOther,
            source_local_cfg_own_ctor_Material_dupe_then_other_method=localCfgMatDupePostCallOther,
            source_local_cfg_own_ctor_Material_dupe_then_integer_without_call=localCfgMatDupeIntNoCall,
            source_local_cfg_own_ctor_Material_dupe_then_literal_without_call=localCfgMatDupeLiteralNoCall,
            source_local_cfg_own_ctor_Material_dupe_then_immediate_call=localCfgMatDupeImmediateCall,
            source_local_cfg_own_ctor_Material_dupe_then_other=localCfgMatDupeOther,
            original_dynamic_Spectrum_Material_owned_field_identity_resolved=sourceDynamicSpectrumMaterialField is not null,
            original_dynamic_Spectrum_Material_owned_field_read_sites=sourceMaterialFieldReaderSites,
            original_dynamic_Spectrum_Material_owned_field_reader_methods=sourceMaterialFieldReaderMethods,
            original_dynamic_Spectrum_Material_field_read_immediate_Material_instance_calls=sourceMaterialFieldImmediateMaterialInstanceCalls,
            original_dynamic_Spectrum_Material_field_reader_methods_containing_Graphics_calls=sourceMaterialFieldReaderMethodsWithGraphics,
            original_dynamic_Spectrum_Material_field_reader_methods_containing_Renderer_calls=sourceMaterialFieldReaderMethodsWithRenderer,
            original_dynamic_Spectrum_Material_field_reader_methods_containing_RenderTexture_calls=sourceMaterialFieldReaderMethodsWithRenderTexture,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_Graphics_material_args=sourceMaterialSourceToGraphicsTypedArgs,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_Graphics_Blit_material_args=sourceMaterialSourceToGraphicsBlitTypedArgs,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_Graphics_other_material_args=sourceMaterialSourceToGraphicsOtherTypedArgs,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_RenderTexture_material_args=sourceMaterialSourceToRenderTextureTypedArgs,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_other_methods_material_args=sourceMaterialSourceToOtherMethodTypedArgs,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_Material_receiver_calls=sourceMaterialSourceToMaterialReceiverCalls,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_field_stores=sourceMaterialIntraBlockFieldStores,
            original_dynamic_Spectrum_Material_intra_block_exact_typed_local_stores=sourceMaterialIntraBlockLocalStores,
            original_dynamic_Spectrum_Material_intra_block_trace_branch_boundaries=sourceMaterialSourceTracesReachedBranch,
            original_dynamic_Spectrum_Material_intra_block_trace_unsupported=sourceMaterialSourceTracesStoppedUnsupported,
            original_dynamic_Spectrum_Material_intra_block_typed_argument_not_runtime_or_GPU_proof=true,
            original_spectrum_strict_blit_pass_distinct_calls=sourceSpectrumPassHits.Count,
            original_spectrum_strict_blit_pass_categories=sourceSpectrumPassHits.Values.GroupBy(x=>x).ToDictionary(x=>x.Key,x=>x.Count()),
            original_spectrum_strict_blit_pass_runtime_verified=false,
            original_spectrum_definition_join_distinct_calls=sourceSpectrumDefinitionHits.Count,
            original_spectrum_definition_join_same_calls=sourceSpectrumDefinitionHits.Keys.ToHashSet().SetEquals(sourceSpectrumPassHits.Keys),
            original_spectrum_definition_pass_categories=sourceSpectrumDefinitionHits.Values.GroupBy(x=>x.Category).ToDictionary(x=>x.Key,x=>x.Count()),
            original_spectrum_definition_public_parameter_shapes=sourceSpectrumDefinitionHits.Values.GroupBy(x=>x.Shape).ToDictionary(x=>x.Key,x=>x.Count()),
            original_spectrum_definition_previous_five_categories_preserved=sourceSpectrumPassHits.Where(kv=>kv.Value!="unrecognized_overload").All(kv=>sourceSpectrumDefinitionHits.TryGetValue(kv.Key,out var value)&&value.Category==kv.Value),
            original_spectrum_definition_runtime_verified=false,
            original_spectrum_blit_texture_operand_rows=sourceSpectrumTextureRows,
            original_spectrum_blit_texture_runtime_verified=false,
            original_spectrum_blit_source_producer_categories=sourceSpectrumProducerRows,
            original_spectrum_blit_field_declaration_groups=SpectrumBlitResourceIdentity.FieldGroups(sourceSpectrumFieldSlots),
            original_spectrum_blit_managed_wrapper_rows=sourceSpectrumWrappers,
            original_spectrum_blit_resource_runtime_verified=false,
            original_spectrum_producer_return_rows=sourceSpectrumReturnRows,
            original_spectrum_producer_definition_groups=SpectrumProducerReturnFlow.MethodGroups(sourceSpectrumProducerMethods),
            original_spectrum_producer_return_field_groups=SpectrumBlitResourceIdentity.FieldGroups(sourceSpectrumFieldSlots.Concat(sourceSpectrumReturnFields)),
            original_spectrum_producer_runtime_verified=false,
            original_spectrum_resource_field_store_groups=spectrumAllocationCensus.Groups,
            original_spectrum_exact_allocation_signature_rows=spectrumAllocationCensus.Allocations,
            original_spectrum_allocation_runtime_verified=false,
            original_spectrum_allocation_cfg_rows=spectrumAllocationCensus.CfgRows,
            original_spectrum_allocation_cfg_runtime_verified=false,
            original_spectrum_allocation_finite_rows=spectrumAllocationCensus.FiniteRows,
            original_spectrum_allocation_finite_runtime_verified=false,
            original_spectrum_resource_field_runtime_verified=false,
            original_dynamic_Spectrum_Material_field_reader_calls_not_auto_render_proof=true,
            source_local_cfg_original_Shader_material_constructor_direct_arg_source_identity_proven=localCfgOwnCtorMaterialDirectLastShaderArgument>0,
            source_local_cfg_next_own_ctor_Unity_Material_set_shader_calls=localCfgOwnCtorUnityMaterialShaderSetterCalls,
            source_local_cfg_next_own_ctor_Unity_Graphics_calls=localCfgOwnCtorGraphicsCalls,
            source_local_cfg_next_own_ctor_Unity_RenderTexture_calls=localCfgOwnCtorRenderTextureCalls,
            source_local_cfg_actual_next_duplicate_stack_reference=localCfgDuplicate,
            source_local_cfg_actual_next_comparison_consumer=localCfgComparison,
            source_local_cfg_actual_next_runtime_reference_type_check=localCfgRuntimeTypeCheck,
            source_local_cfg_actual_next_boxing_or_unboxing=localCfgBoxing,
            source_local_cfg_actual_next_unconditional_branch=localCfgUnconditionalBranch,
            source_local_cfg_actual_next_other_method_call=localCfgOtherMethodCall,
            source_local_cfg_actual_next_multi_parameter_Shader_call=localCfgMultiArgShaderCall,
            source_local_cfg_typed_consumer_only_not_Material_or_pixel_proof=true,
            source_local_cfg_local_overwrite_boundaries=localCfgOverwriteBoundaries,
            source_local_cfg_path_existence_only_not_runtime_proof=true,
            exact_original_Material_renderer_assignment_verified=false,
            original_CB0_sampler_RT_binding_verified=false,
            actual_Unity_Shader_Find_executed=false,
            Adreno_water_pixels_verified=false,
            original_identifier_and_IL_exported=false
        };
    }

    private static void SelfTest()
    {
        using var m=ModuleDefinition.CreateModule("synthetic-only",ModuleKind.Dll);
        var shader=new TypeReference("UnityEngine","Shader",m,m.TypeSystem.CoreLibrary);
        var material=new TypeReference("UnityEngine","Material",m,m.TypeSystem.CoreLibrary);
        var find=new MethodReference("Find",shader,shader){HasThis=false};
        find.Parameters.Add(new ParameterDefinition(m.TypeSystem.String));
        var ctor=new MethodReference(".ctor",m.TypeSystem.Void,material){HasThis=true};
        ctor.Parameters.Add(new ParameterDefinition(shader));
        var il=new List<Instruction>{
            Instruction.Create(OpCodes.Ldstr,"SYNTHETIC_ONLY"),
            Instruction.Create(OpCodes.Nop),Instruction.Create(OpCodes.Call,find),
            Instruction.Create(OpCodes.Nop),Instruction.Create(OpCodes.Newobj,ctor)
        };
        var demo=new MethodDefinition("SyntheticControl",
            Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Static,shader);
        demo.Body.Variables.Add(new VariableDefinition(shader));
        if(!TypedFind(il[2]) || !Direct(il,2,"SYNTHETIC_ONLY") ||
           Direct(il,2,"MISMATCH") || SkipNops(il,3)!=4 || !MaterialShaderCtor(il[4]) ||
           TypedShaderLocal(demo,Instruction.Create(OpCodes.Stloc_0),false) is null ||
           TypedShaderLocal(demo,Instruction.Create(OpCodes.Ldloc_0),true) is null ||
           TypedShaderLocal(demo,Instruction.Create(OpCodes.Ldloc_0),false) is not null ||
           !TypedSingleShaderCall(Instruction.Create(OpCodes.Call,
               new MethodReference("TakeShader",m.TypeSystem.Void,shader){HasThis=false,
                   Parameters={new ParameterDefinition(shader)}})))
            throw new InvalidOperationException("synthetic_dataflow_guard_failed");
        // Synthetic positive and negative source-local consumer controls:
        // same Source Shader local, no original symbol/Shader source output.
        var boolBranch=Instruction.Create(OpCodes.Brtrue_S,Instruction.Create(OpCodes.Ret));
        var nullEq=new List<Instruction>{
            Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ldnull),
            Instruction.Create(OpCodes.Ceq)};
        var implicitObject=new TypeReference("UnityEngine","Object",m,m.TypeSystem.CoreLibrary);
        var implicitCall=new MethodReference("op_Implicit",m.TypeSystem.Boolean,implicitObject){
            HasThis=false};
        implicitCall.Parameters.Add(new ParameterDefinition(implicitObject));
        var truthy=new List<Instruction>{
            Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Call,implicitCall)};
        var nonShader=new List<Instruction>{
            Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ldc_I4_1)};
        var syntheticExtraCtor=new MethodReference(".ctor",m.TypeSystem.Void,
            new TypeReference("Synthetic","NotMaterial",m,m.TypeSystem.CoreLibrary)){
            HasThis=true};
        syntheticExtraCtor.Parameters.Add(new ParameterDefinition(shader));
        if(SafeShaderLocalConsumer(new List<Instruction>{
            Instruction.Create(OpCodes.Ldloc_0),
            Instruction.Create(OpCodes.Newobj,syntheticExtraCtor)},0)!="constructor_candidate")
            throw new InvalidOperationException("synthetic_ctor_consumer_classification_failed");
        if(SafeShaderLocalConsumer(new List<Instruction>{
                Instruction.Create(OpCodes.Ldloc_0),boolBranch},0)!="reference_branch_guard" ||
           SafeShaderLocalConsumer(nullEq,0)!="null_equality_check" ||
           SafeShaderLocalConsumer(truthy,0)!="unity_object_truthiness" ||
           SafeShaderLocalConsumer(nonShader,0)!="additional_stack_operand_pending")
            throw new InvalidOperationException("synthetic_source_shader_consumer_guard_failed");
        OriginalMaterialCallFlow.SelfTest();
        SpectrumBlitPassFlow.SelfTest();
        SpectrumBlitDefinition.SelfTest();
        SpectrumBlitTextureFlow.SelfTest();
        SpectrumBlitResourceIdentity.SelfTest();
        SpectrumProducerReturnFlow.SelfTest();
        SpectrumFieldStoreFlow.SelfTest();
        SpectrumAllocationSignature.SelfTest();
        SpectrumAllocationCfg.SelfTest();
        SpectrumAllocationFinite.SelfTest();
        SpectrumMemberProducer.SelfTest();
        Console.WriteLine("GT_SPECTRUM_TYPED_RESULTFLOW_SYNTHETIC_PASS");
    }

    private static int Main(string[] args)
    {
        if(args.Length==1 && args[0]=="--selftest")
        {
            try {SelfTest();return 0;}
            catch {Console.WriteLine("GT_SPECTRUM_TYPED_RESULTFLOW_SYNTHETIC_FAIL");return 2;}
        }
        try
        {
            if(args.Length!=4&&args.Length!=6)throw new InvalidOperationException();
            var dll=new FileInfo(args[0]);
            var name=new FileInfo(args[1]);
            var output=new FileInfo(args[2]);
            var coreFile=new FileInfo(args[3]);
            if(!coreFile.Exists||coreFile.Length!=1275640)throw new InvalidOperationException();
            using(var stream=coreFile.OpenRead())
                if(Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(stream)).ToLowerInvariant()!="6305c82c17ffe111a016e8d8ca3e8b2d9203980b4f58cb6e90171e5629994290")throw new InvalidOperationException();
            using(var stream=dll.OpenRead())
                if(Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(stream)).ToLowerInvariant()!="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e")throw new InvalidOperationException();
            if(!dll.Exists || dll.Length!=3211776 || !name.Exists ||
               name.Length<1 || name.Length>1024 || output.Exists ||
               output.Directory is null || !output.Directory.Exists)
                throw new InvalidOperationException();
            string target=File.ReadAllText(name.FullName);
            if(string.IsNullOrEmpty(target) || target.Length>256 ||
               target.IndexOfAny(new[]{'\0','\r','\n'})>=0)
                throw new InvalidOperationException();
            using var asm=AssemblyDefinition.ReadAssembly(dll.FullName,
                new ReaderParameters{InMemory=true,ReadSymbols=false});
            using var core=AssemblyDefinition.ReadAssembly(coreFile.FullName,new ReaderParameters{InMemory=true,ReadSymbols=false});
            string? member=null,memberOutput=null;
            if(args.Length==6){
                var m=new FileInfo(args[4]);var o=new FileInfo(args[5]);
                if(!m.Exists||m.Length<1||m.Length>256||o.Exists||o.Directory==null||!o.Directory.Exists)
                    throw new InvalidOperationException("member_private_file_contract");
                member=File.ReadAllText(m.FullName);memberOutput=o.FullName;
                if(member.Length<1||member.Length>256||!System.Text.RegularExpressions.Regex.IsMatch(member,@"^[A-Za-z_][A-Za-z0-9_]*$"))
                    throw new InvalidOperationException("member_private_name_contract");
            }
            string report=JsonSerializer.Serialize(Scan(asm,target,core,member,memberOutput));
            if(report.Length>24576)throw new InvalidOperationException();
            File.WriteAllText(output.FullName,report+"\n");
            Console.WriteLine("GT_SPECTRUM_TYPED_RESULTFLOW_SAFE "+report);
            return 0;
        }
        catch
        {
            Console.WriteLine("GT_SPECTRUM_TYPED_RESULTFLOW_BLOCKED source_metadata_private=true");
            return 2;
        }
    }
}
