// Source-authenticated static member producer census. No original names, ID values,
// instructions or literal payloads leave the runner. Straight-line evidence only.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumMemberProducer
{
    private enum Kind { Unknown,Name,Id,OwnedMaterial }
    private sealed record Site(MethodDefinition Method,int Index,int Block,string Api,string Receiver);
    private sealed record Store(FieldDefinition Field,Kind Value,MethodDefinition Method,int Index);
    private sealed class TraceResult {
        internal readonly List<Site> Sites=new();
        internal readonly List<Store> Stores=new();
        internal readonly HashSet<(MethodDefinition,int)> IdCalls=new();
        internal int UnsupportedBlocks;
        internal readonly Dictionary<(MethodDefinition,int),int> Blocks=new();
    }
    private static readonly HashSet<string> MaterialApis=new(StringComparer.Ordinal){
        "SetVector","SetFloat","SetInt","SetInteger","SetColor","SetTexture","SetMatrix","SetVectorArray","SetFloatArray","SetBuffer","SetConstantBuffer"
    };
    private static readonly HashSet<string> GlobalApis=new(StringComparer.Ordinal){
        "SetGlobalVector","SetGlobalFloat","SetGlobalInt","SetGlobalInteger","SetGlobalColor","SetGlobalTexture","SetGlobalMatrix","SetGlobalVectorArray","SetGlobalFloatArray","SetGlobalBuffer","SetGlobalConstantBuffer"
    };
    private static bool CoreScope(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static bool SameType(TypeReference a,TypeReference b,AssemblyDefinition core){
        if(a.FullName!=b.FullName||a.MetadataType!=b.MetadataType)return false;
        if(a.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal))
            return CoreScope(a,core)&&CoreScope(b,core);
        return true;
    }
    internal static bool ExactApi(MethodReference c,AssemblyDefinition core){
        if(!CoreScope(c.DeclaringType,core)||c.HasGenericParameters)return false;
        var t=core.MainModule.GetType(c.DeclaringType.FullName);
        return t!=null&&t.Methods.Count(d=>d.IsPublic&&!d.HasGenericParameters&&d.Name==c.Name&&d.HasThis==c.HasThis
            &&SameType(d.ReturnType,c.ReturnType,core)&&d.Parameters.Count==c.Parameters.Count
            &&d.Parameters.Select((p,i)=>SameType(p.ParameterType,c.Parameters[i].ParameterType,core)).All(x=>x))==1;
    }
    private static bool PropertyId(MethodReference c,AssemblyDefinition core)=>c.DeclaringType.FullName=="UnityEngine.Shader"&&c.Name=="PropertyToID"
        &&!c.HasThis&&c.ReturnType.MetadataType==MetadataType.Int32&&c.Parameters.Count==1
        &&c.Parameters[0].ParameterType.MetadataType==MetadataType.String&&ExactApi(c,core);
    private static string? Setter(MethodReference c,AssemblyDefinition core){
        if(c.ReturnType.MetadataType!=MetadataType.Void||c.Parameters.Count<2||
           c.Parameters[0].ParameterType.MetadataType is not(MetadataType.String or MetadataType.Int32))return null;
        bool mat=c.HasThis&&c.DeclaringType.FullName=="UnityEngine.Material"&&MaterialApis.Contains(c.Name);
        bool global=!c.HasThis&&c.DeclaringType.FullName=="UnityEngine.Shader"&&GlobalApis.Contains(c.Name);
        bool command=c.HasThis&&c.DeclaringType.FullName=="UnityEngine.Rendering.CommandBuffer"&&GlobalApis.Contains(c.Name);
        return (mat||global||command)&&ExactApi(c,core)?c.Name:null;
    }
    private static FieldDefinition? Own(FieldReference f,ModuleDefinition m){
        // Do not resolve external assemblies or private dependencies for this same-module census.
        if(f.DeclaringType.Scope is not ModuleDefinition mod||mod!=m)return null;
        try{var d=f.Resolve();return d?.Module==m?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
        Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S when i.Operand is VariableDefinition v=>v.Index,_=>-1};
    private static bool IsLoad(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool IsStore(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static bool End(Instruction i)=>i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw
        ||i.OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally or Code.Endfilter;
    private static int Count(StackBehaviour behavior,string zero){
        string name=behavior.ToString();if(name==zero)return 0;
        if(name is "Varpop" or "Varpush" or "PopAll")return -1;
        int n=name.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return n<=3?n:-1;
    }
    private static Kind[] Take(List<Kind> s,int n){
        if(n<0||n>64)throw new InvalidOperationException("member_stack_budget");
        if(s.Count<n)s.InsertRange(0,Enumerable.Repeat(Kind.Unknown,n-s.Count));
        var result=s.GetRange(s.Count-n,n).ToArray();s.RemoveRange(s.Count-n,n);return result;
    }
    private static TraceResult Trace(MethodDefinition[] methods,FieldDefinition owned,AssemblyDefinition core,string name,HashSet<FieldDefinition> ids){
        var report=new TraceResult();
        foreach(var m in methods){
            var il=m.Body.Instructions;var starts=new HashSet<Instruction>();
            foreach(var i in il){
                if(i.Operand is Instruction t)starts.Add(t);
                else if(i.Operand is Instruction[] ts)foreach(var x in ts)starts.Add(x);
            }
            foreach(var e in m.Body.ExceptionHandlers)
                foreach(var x in new[]{e.TryStart,e.TryEnd,e.HandlerStart,e.HandlerEnd,e.FilterStart})if(x!=null)starts.Add(x);
            var stack=new List<Kind>();var locals=new Dictionary<int,Kind>();bool blocked=false;int block=0;
            for(int j=0;j<il.Count;j++){
                var i=il[j];
                if(j==0||starts.Contains(i)||End(il[j-1])){stack.Clear();locals.Clear();blocked=false;block=j;}
                report.Blocks[(m,j)]=block;
                if(blocked||End(i))continue;
                switch(i.OpCode.Code){
                    case Code.Nop:continue;
                    case Code.Dup:{var a=Take(stack,1)[0];stack.Add(a);stack.Add(a);continue;}
                    case Code.Ldstr:stack.Add(i.Operand is string s&&s==name?Kind.Name:Kind.Unknown);continue;
                    case Code.Ldfld:case Code.Ldsfld:{
                        if(i.OpCode.Code==Code.Ldfld)Take(stack,1);
                        var field=i.Operand is FieldReference f?Own(f,m.Module):null;
                        stack.Add(field==owned?Kind.OwnedMaterial:field!=null&&ids.Contains(field)?Kind.Id:Kind.Unknown);continue;
                    }
                    case Code.Stsfld:case Code.Stfld:{
                        var values=Take(stack,i.OpCode.Code==Code.Stfld?2:1);
                        var field=i.Operand is FieldReference f?Own(f,m.Module):null;
                        if(field!=null&&field.IsStatic&&field.FieldType.MetadataType==MetadataType.Int32)
                            report.Stores.Add(new(field,values[^1],m,j));
                        continue;
                    }
                    case Code.Call:case Code.Callvirt:case Code.Newobj:{
                        if(i.Operand is not MethodReference c||c.Parameters.Count>60){blocked=true;report.UnsupportedBlocks++;continue;}
                        bool ctor=i.OpCode.Code==Code.Newobj;
                        int prefix=c.HasThis&&!ctor?1:0;
                        var args=Take(stack,c.Parameters.Count+prefix);
                        Kind value=Kind.Unknown;
                        if(!ctor&&PropertyId(c,core)&&args.Length==1&&args[0]==Kind.Name){
                            report.IdCalls.Add((m,j));value=Kind.Id;
                        }
                        else if(!ctor&&Setter(c,core) is string api){
                            var key=args[prefix];var type=c.Parameters[0].ParameterType.MetadataType;
                            if((key==Kind.Name&&type==MetadataType.String)||(key==Kind.Id&&type==MetadataType.Int32)){
                                string receiver=c.DeclaringType.FullName=="UnityEngine.Shader"?"global":
                                    c.DeclaringType.FullName=="UnityEngine.Material"&&prefix==1&&args[0]==Kind.OwnedMaterial?
                                    "owned_material":"other_or_unknown";
                                report.Sites.Add(new(m,j,block,api,receiver));
                            }
                        }
                        if(ctor||c.ReturnType.MetadataType!=MetadataType.Void)stack.Add(value);
                        continue;
                    }
                }
                if(IsLoad(i)){stack.Add(locals.GetValueOrDefault(Local(i),Kind.Unknown));continue;}
                if(IsStore(i)){locals[Local(i)]=Take(stack,1)[0];continue;}
                // A byref local mutation can invalidate any local provenance.
                if(i.OpCode.Code is Code.Ldloca or Code.Ldloca_S){locals.Remove(LocalAddress(i));stack.Add(Kind.Unknown);continue;}
                int pop=Count(i.OpCode.StackBehaviourPop,"Pop0"),push=Count(i.OpCode.StackBehaviourPush,"Push0");
                if(pop<0||push<0){blocked=true;report.UnsupportedBlocks++;continue;}
                Take(stack,pop);for(int k=0;k<push;k++)stack.Add(Kind.Unknown);
                if(stack.Count>128){blocked=true;report.UnsupportedBlocks++;}
            }
        }
        return report;
    }
    private static int LocalAddress(Instruction i)=>i.Operand is VariableDefinition v?v.Index:-1;
    internal static object Scan(MethodDefinition[] methods,FieldDefinition owned,AssemblyDefinition core,string name,
        (MethodDefinition Method,int Index,string Pass)[] exactPasses,SpectrumFieldStoreFlow.AllocationSite[]? allocations=null){
        if(core.Name.Name!="UnityEngine.CoreModule"||owned.FieldType.FullName!="UnityEngine.Material"||
            exactPasses.Length!=7||exactPasses.Select(p=>p.Pass).Distinct().Count()!=7)throw new InvalidOperationException("member_scan_scope");
        var first=Trace(methods,owned,core,name,new());
        // A field-backed property ID is eligible only with exactly one actual store
        // in the scanned assembly, a direct proven ID result, and no byref address.
        var writes=new Dictionary<FieldDefinition,int>();var addressed=new HashSet<FieldDefinition>();
        int literals=0;
        foreach(var m in methods)foreach(var i in m.Body.Instructions){
            if(i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&s==name)literals++;
            if(i.Operand is not FieldReference f)continue;
            var field=Own(f,m.Module);
            if(field==null||!field.IsStatic||field.FieldType.MetadataType!=MetadataType.Int32)continue;
            if(i.OpCode.Code is Code.Stsfld or Code.Stfld)writes[field]=writes.GetValueOrDefault(field)+1;
            if(i.OpCode.Code is Code.Ldsflda or Code.Ldflda)addressed.Add(field);
        }
        var candidates=first.Stores.Where(s=>s.Value==Kind.Id).Select(s=>s.Field).Distinct().ToArray();
        var ids=candidates.Where(f=>f.IsInitOnly&&writes.GetValueOrDefault(f)==1&&!addressed.Contains(f)).ToHashSet();
        var second=Trace(methods,owned,core,name,ids);
        var sites=second.Sites;
        var apis=sites.GroupBy(s=>s.Api).ToDictionary(g=>g.Key,g=>g.Count());
        var exact=sites.Where(s=>s.Api=="SetVector"&&s.Receiver=="owned_material").ToArray();
        var valueFlow=exact.Length==1?SpectrumMemberValueFlow.Inspect(exact[0].Method,exact[0].Index,exact[0].Block,core,exactPasses):null;
        var callOrder=exact.Length==1?SpectrumMemberCallOrder.Inspect(methods,exact[0].Method,exactPasses):null;
        SpectrumMemberIntegerFlow.Report? integerFlow=null;
        var helper=exact.Length==1?SpectrumMemberValueFlow.InspectHelper(methods,exact[0].Method,exact[0].Index,exact[0].Block,core,
            (input,field,getter)=>integerFlow=SpectrumMemberIntegerFlow.Inspect(methods,input,field,getter,core,allocations)):null;
        var ancestry=exact.Length==1?SpectrumMemberCallOrder.Ancestors(methods,exact[0].Method,exactPasses):null;
        return new {
            status="SOURCE_MEMBER_PRODUCER_STATIC_CENSUS",source_material_field_resolved=true,
            selected_member_byte_offset=40,selected_member_lanes=2,exact_blit_sites=exactPasses.Length,
            matching_string_literal_sites=literals,exact_property_id_calls=first.IdCalls.Count,
            exact_id_static_fields=ids.Count,unresolved_id_static_fields=candidates.Length-ids.Count,
            exact_member_setter_sites=sites.Count,owned_material_setter_sites=sites.Count(s=>s.Receiver=="owned_material"),
            global_setter_sites=sites.Count(s=>s.Receiver=="global"),other_or_unknown_receiver_sites=sites.Count(s=>s.Receiver=="other_or_unknown"),
            setter_sites_same_method_as_exact_blit=sites.Count(s=>exactPasses.Any(p=>p.Method==s.Method)),
            setter_sites_preceding_blit_same_block=sites.Count(s=>exactPasses.Any(p=>p.Method==s.Method&&p.Index>s.Index&&
                second.Blocks.GetValueOrDefault((p.Method,p.Index),-1)==s.Block)),
            setter_api_counts=apis,unsupported_blocks=second.UnsupportedBlocks,methods_scanned=methods.Length,
            selected_setter_value_flow=valueFlow,selected_setter_direct_call_order=callOrder,
            selected_member_helper=helper,selected_member_ancestor_order=ancestry,
            selected_member_integer_writer=integerFlow,
            exact_id_static_field_requires_readonly_single_store_no_address=true,
            source_receiver_field_declaration_not_instance_identity=true,
            cross_block_and_dynamic_id_flow_not_proven=true,original_identifiers_exported=false,runtime_value_verified=false,
            original_runtime_mrt_binding_proven=false,original_game_runtime_verified=false,water_rendering_verified=false
        };
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"SyntheticCore",ModuleKind.Dll);
        var cm=core.MainModule;
        TypeDefinition Def(string n){var t=new TypeDefinition("UnityEngine",n,TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(t);return t;}
        var mat=Def("Material");var shader=Def("Shader");var vec=Def("Vector4");
        var id=new MethodDefinition("PropertyToID",MethodAttributes.Public|MethodAttributes.Static,cm.TypeSystem.Int32);
        id.Parameters.Add(new ParameterDefinition(cm.TypeSystem.String));shader.Methods.Add(id);
        MethodDefinition SetterDef(TypeDefinition t,string n,TypeReference key,bool stat){
            var d=new MethodDefinition(n,MethodAttributes.Public|(stat?MethodAttributes.Static:(MethodAttributes)0),cm.TypeSystem.Void);
            d.Parameters.Add(new ParameterDefinition(key));d.Parameters.Add(new ParameterDefinition(vec));t.Methods.Add(d);return d;
        }
        var set=SetterDef(mat,"SetVector",cm.TypeSystem.String,false);
        var setId=SetterDef(mat,"SetVector",cm.TypeSystem.Int32,false);
        var global=SetterDef(shader,"SetGlobalVector",cm.TypeSystem.String,true);
        using var caller=ModuleDefinition.CreateModule("SyntheticMemberCaller",ModuleKind.Dll);
        var owner=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,caller.TypeSystem.Object);caller.Types.Add(owner);
        var owned=new FieldDefinition("SyntheticOwned",FieldAttributes.Public|FieldAttributes.Static,caller.ImportReference(mat));owner.Fields.Add(owned);
        var other=new FieldDefinition("SyntheticOther",FieldAttributes.Public|FieldAttributes.Static,caller.ImportReference(mat));owner.Fields.Add(other);
        var field=new FieldDefinition("SyntheticId",FieldAttributes.Public|FieldAttributes.Static|FieldAttributes.InitOnly,caller.TypeSystem.Int32);owner.Fields.Add(field);
        MethodDefinition New(string n){var m=new MethodDefinition(n,MethodAttributes.Public|MethodAttributes.Static,caller.TypeSystem.Void);owner.Methods.Add(m);return m;}
        void Need(bool b){if(!b)throw new InvalidOperationException("member_producer_synthetic");}
        var m=New("Test");var il=m.Body.GetILProcessor();const string name="_SyntheticTarget";
        void Write(FieldDefinition receiver,string key){il.Emit(OpCodes.Ldsfld,receiver);il.Emit(OpCodes.Ldstr,key);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Callvirt,caller.ImportReference(set));}
        Write(owned,name);Write(owned,"_Wrong");Write(other,name);
        il.Emit(OpCodes.Ldstr,name);il.Emit(OpCodes.Call,caller.ImportReference(id));il.Emit(OpCodes.Stsfld,field);
        il.Emit(OpCodes.Ldsfld,owned);il.Emit(OpCodes.Ldsfld,field);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Callvirt,caller.ImportReference(setId));
        il.Emit(OpCodes.Ldstr,name);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Call,caller.ImportReference(global));il.Emit(OpCodes.Ret);
        var first=Trace(new[]{m},owned,core,name,new());
        Need(first.IdCalls.Count==1&&first.Stores.Count(s=>s.Value==Kind.Id)==1&&first.Sites.Count==3);
        var second=Trace(new[]{m},owned,core,name,new(){field});
        Need(second.Sites.Count==4&&second.Sites.Count(s=>s.Receiver=="owned_material")==2);
        Need(second.Sites.Count(s=>s.Receiver=="global")==1&&second.Sites.Count(s=>s.Receiver=="other_or_unknown")==1);
        var branch=New("Branch");var bp=branch.Body.GetILProcessor();var target=Instruction.Create(OpCodes.Ldnull);
        bp.Emit(OpCodes.Ldsfld,owned);bp.Emit(OpCodes.Ldstr,name);bp.Emit(OpCodes.Br_S,target);bp.Append(target);
        bp.Emit(OpCodes.Callvirt,caller.ImportReference(set));bp.Emit(OpCodes.Ret);
        Need(Trace(new[]{branch},owned,core,name,new()).Sites.Count==0);
        Need(!ExactApi(new MethodReference("SetVector",caller.TypeSystem.Void,caller.ImportReference(mat)){HasThis=true},core));
        SpectrumMemberValueFlow.SelfTest();
        SpectrumMemberCallOrder.SelfTest();
        SpectrumMemberIntegerFlow.SelfTest();
        Console.WriteLine("GT_MEMBER_PRODUCER_STATIC_CONTROLS_PASS");
    }
}
