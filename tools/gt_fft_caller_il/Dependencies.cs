// Resolve factory nested getter and field dependencies from unchanged IL.
// A trivial getter path is exact only for its declared method body; virtual
// receiver choice, lifetime and values remain unproved.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Text.Json;

internal static partial class Program
{
    const string ResolutionGetter="08922745180cef1898f2df77cb2d0fbd5ee1afed6095c7345145415f7fbe4608";
    const string PrecisionGetter="96e78e9b33020e7e763dcbfe3ea71fe6d8be313a7403d321a7671918207f4e83";
    const string ForceField="c2a9563f5ed221863eb5a5fea600480141865c53dfde743222673fa27fd8a5ec";
    static string Kind(TypeReference t)=>t.FullName switch{
        "System.Int32"=>"int","System.Boolean"=>"bool","System.Void"=>"void","UnityEngine.ComputeShader"=>"compute_shader",
        "UnityEngine.Shader"=>"shader","UnityEngine.Material"=>"material",_=>t.IsValueType?"value":"reference"};
    static FieldDefinition? ResolveFieldLocal(FieldReference f,Dictionary<string,TypeDefinition> types)
    {
        if(!types.TryGetValue(f.DeclaringType.GetElementType().FullName,out var t))return null;
        var matches=t.Fields.Where(x=>FieldRef(f,x)).ToArray();return matches.Length==1?matches[0]:null;
    }
    static string TypeBoundary(TypeReference t,Dictionary<string,TypeDefinition> types)
    {
        if(t.IsValueType)return "value";
        var seen=new HashSet<string>();
        for(int i=0;i<16&&seen.Add(t.FullName);i++){
            if(t.FullName=="System.Object")return "plain_managed";
            if(t.FullName=="UnityEngine.MonoBehaviour")return "monobehaviour";
            if(t.FullName=="UnityEngine.ScriptableObject")return "scriptableobject";
            if(t.FullName=="UnityEngine.Object"||t.FullName=="UnityEngine.Component"||t.FullName=="UnityEngine.Behaviour")return "unity_object";
            if(!types.TryGetValue(t.GetElementType().FullName,out var def)||def.BaseType==null)return "external_or_unresolved";
            t=def.BaseType;
        }
        return "unresolved";
    }
    sealed record FieldShape(string field_sha256,string owner_sha256,int metadata_token,string kind,
        string declared_type_sha256,string type_boundary,bool readonly_field,bool static_field);
    static FieldShape Describe(FieldDefinition f,Dictionary<string,TypeDefinition> types)=>new(Hash(f.FullName),Hash(f.DeclaringType.FullName),
        f.MetadataToken.ToInt32(),Kind(f.FieldType),Hash(f.FieldType.FullName),TypeBoundary(f.FieldType,types),f.IsInitOnly,f.IsStatic);
    static FieldDefinition[] SimpleGetter(MethodDefinition m,Dictionary<string,TypeDefinition> types)
    {
        if(!m.HasBody||m.IsStatic||m.Parameters.Count!=0||m.Body.HasExceptionHandlers||m.Body.Variables.Count!=0)return Array.Empty<FieldDefinition>();
        var body=m.Body.Instructions.Where(i=>i.OpCode.Code!=Code.Nop).ToArray();
        if(body.Length<3||body.Length>7||body[0].OpCode.Code!=Code.Ldarg_0||body[^1].OpCode.Code!=Code.Ret)return Array.Empty<FieldDefinition>();
        TypeReference owner=m.DeclaringType;var path=new List<FieldDefinition>();
        foreach(var i in body.Skip(1).Take(body.Length-2)){
            if(i.OpCode.Code!=Code.Ldfld||i.Operand is not FieldReference fr||!types.TryGetValue(owner.GetElementType().FullName,out var type)||!InScope(fr,type,types))return Array.Empty<FieldDefinition>();
            var f=ResolveFieldLocal(fr,types);if(f==null||f.IsStatic)return Array.Empty<FieldDefinition>();
            path.Add(f);owner=f.FieldType;
        }
        return owner.FullName==m.ReturnType.FullName?path.ToArray():Array.Empty<FieldDefinition>();
    }
    static FieldDefinition[] LinearReceiver(Instruction call,TypeDefinition root,Dictionary<string,TypeDefinition> types)
    {
        // A no-arg getter's receiver may be a contiguous ldarg.0, ldfld+
        // sequence. Reject ambiguous control-flow entry into that sequence.
        var nodes=new List<Instruction>();var p=call.Previous;
        while(p!=null&&p.OpCode.Code==Code.Ldfld&&nodes.Count<6){nodes.Add(p);p=p.Previous;}
        if(nodes.Count==0||p==null||p.OpCode.Code!=Code.Ldarg_0)return Array.Empty<FieldDefinition>();
        nodes.Reverse();var path=new List<FieldDefinition>();TypeDefinition owner=root;
        foreach(var i in nodes){
            if(i.Operand is not FieldReference fr||!InScope(fr,owner,types))return Array.Empty<FieldDefinition>();
            var f=ResolveFieldLocal(fr,types);if(f==null||f.IsStatic)return Array.Empty<FieldDefinition>();
            path.Add(f);
            if(i!=nodes[^1]&&!types.TryGetValue(f.FieldType.GetElementType().FullName,out owner!))return Array.Empty<FieldDefinition>();
        }
        return path.ToArray();
    }
    static int DependencySelfTest()
    {
        using var mod=ModuleDefinition.CreateModule("GTDeps",ModuleKind.Dll);
        TypeDefinition T(string name){var x=new TypeDefinition("GT",name,Mono.Cecil.TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(x);return x;}
        var root=T("Root");var child=T("Child");
        var nested=new FieldDefinition("Nested",Mono.Cecil.FieldAttributes.Public,child);root.Fields.Add(nested);
        var n=new FieldDefinition("Number",Mono.Cecil.FieldAttributes.Public,mod.TypeSystem.Int32);child.Fields.Add(n);
        var getter=new MethodDefinition("Get",Mono.Cecil.MethodAttributes.Public,mod.TypeSystem.Int32);child.Methods.Add(getter);
        getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ldfld,n));getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var caller=new MethodDefinition("Caller",Mono.Cecil.MethodAttributes.Public,mod.TypeSystem.Int32);root.Methods.Add(caller);
        caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ldfld,nested));
        var call=Instruction.Create(OpCodes.Callvirt,getter);caller.Body.Instructions.Add(call);caller.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var types=mod.Types.ToDictionary(t=>t.FullName);
        Need(SimpleGetter(getter,types).SequenceEqual(new[]{n}),"test_simple_getter");
        Need(LinearReceiver(call,root,types).SequenceEqual(new[]{nested}),"test_nested_receiver");
        Need(TypeBoundary(child,types)=="plain_managed","test_plain_child");
        Need(LinearReceiver(call,child,types).Length==0,"test_wrong_owner");
        getter.Body.Instructions.Insert(2,Instruction.Create(OpCodes.Ldc_I4_1));getter.Body.Instructions.Insert(3,Instruction.Create(OpCodes.Add));
        Need(SimpleGetter(getter,types).Length==0,"test_computed_getter_reject");
        Console.WriteLine("GT_FFT_FACTORY_DEPENDENCIES_SELFTEST 5/5");return 0;
    }
    static int FactoryDependencies(string path,string output)
    {
        Need(new FileInfo(path).Length==3211776&&FileHash(path)==AssemblySha,"assembly_pin");
        using var asm=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false});
        var all=asm.MainModule.Types.SelectMany(All).ToArray();var types=all.ToDictionary(t=>t.FullName);
        var waves=all.Single(t=>t.Name=="WavesRendererFFT");
        var factory=waves.Methods.Single(m=>Id(m)==CtorCallerId);
        var sites=Sites(new[]{factory}).ToArray();
        var targets=sites.Where(x=>Hash(x.target.FullName)==ResolutionGetter||Hash(x.target.FullName)==PrecisionGetter).ToArray();
        Need(targets.Length==3,"getter_site_population");
        var getterRows=new List<object>();var getterTargets=new HashSet<MethodDefinition>();
        int simple=0,rootPaths=0,exact=0;
        foreach(var x in targets){
            var def=ResolveLocal(x.target,types);Need(def!=null&&def.HasBody&&def.Parameters.Count==0,"getter_resolution");
            var d=def!;getterTargets.Add(d);
            var receiver=LinearReceiver(x.ins,waves,types);
            // Refuse a branch entering any middle instruction in the recovered
            // sequence (including the call itself).
            var segment=new HashSet<Instruction>{x.ins};var prev=x.ins.Previous;
            for(int k=0;k<receiver.Length&&prev!=null;k++){segment.Add(prev);prev=prev.Previous;}
            bool midEntry=factory.Body.Instructions.Any(i=>i.Operand is Instruction t&&segment.Contains(t)||i.Operand is Instruction[] ts&&ts.Any(segment.Contains));
            if(midEntry)receiver=Array.Empty<FieldDefinition>();
            var leaf=SimpleGetter(d,types);if(leaf.Length>0)simple++;
            bool resolved=receiver.Length>0&&receiver[^1].FieldType.FullName==d.DeclaringType.FullName;
            if(resolved)rootPaths++;
            bool direct=DirectBody(x.ins,d);if(direct)exact++;
            getterRows.Add(new{
                role=Id(d)==ResolutionGetter?"resolution":"high_precision",site_offset=x.ins.Offset,method_sha256=Id(d),
                receiver_path=receiver.Select(f=>Describe(f,types)).ToArray(),receiver_declared_type_join=resolved,
                receiver_boundary=receiver.Length==0?"unresolved":TypeBoundary(receiver[^1].FieldType,types),
                getter_return_kind=Kind(d.ReturnType),declared_body_trivial_field_path=leaf.Select(f=>Describe(f,types)).ToArray(),
                getter_instructions=d.Body.Instructions.Count,declared_body_dispatch_exact=direct,
                getter_fields=d.Body.Instructions.Where(i=>i.Operand is FieldReference).Select(i=>(FieldReference)i.Operand).DistinctBy(f=>f.FullName).Select(f=>new{
                    field_sha256=Hash(f.FullName),owner_sha256=Hash(f.DeclaringType.FullName),kind=Kind(f.FieldType)}).ToArray(),
                getter_calls=Sites(new[]{d}).Select(s=>new{target_sha256=Hash(s.target.FullName),owner_sha256=Hash(s.target.DeclaringType.FullName),return_kind=Kind(s.target.ReturnType)}).ToArray()});
        }
        var force=factory.Body.Instructions.Single(i=>i.OpCode.Code==Code.Ldfld&&i.Operand is FieldReference f&&Hash(f.FullName)==ForceField);
        var forceDef=ResolveFieldLocal((FieldReference)force.Operand,types);Need(forceDef!=null&&Kind(forceDef.FieldType)=="bool","force_field_identity");
        var forcePath=LinearReceiver(force,waves,types);
        var directFields=factory.Body.Instructions.Where(i=>i.Operand is FieldReference).Select(i=>(FieldReference)i.Operand)
            .DistinctBy(f=>f.FullName).Select(f=>ResolveFieldLocal(f,types)).Where(f=>f!=null).Cast<FieldDefinition>()
            .Select(f=>Describe(f,types)).ToArray();
        // Include the declared owner's actual constructors and lifecycle
        // candidates by counts only, so the next runtime harness cannot
        // silently treat a Unity component as a plain managed object.
        var depTypes=directFields.Select(f=>all.FirstOrDefault(t=>Hash(t.FullName)==f.declared_type_sha256)).Where(t=>t!=null).Cast<TypeDefinition>()
            .Concat(getterTargets.Select(d=>d.DeclaringType)).Distinct().ToArray();
        var result=new{
            status="OBSERVED_FACTORY_NESTED_DEPENDENCIES",assembly_sha256=AssemblySha,factory_sha256=CtorCallerId,
            factory_token=factory.MetadataToken.ToInt32(),getter_sites= getterRows, getter_site_count=targets.Length,
            getter_exact_declared_dispatch_sites=exact,receiver_path_resolved_sites=rootPaths,trivial_getter_sites=simple,
            force_field=Describe(forceDef!,types),force_field_site_offset=force.Offset,
            force_receiver_path=forcePath.Select(f=>Describe(f,types)).ToArray(),direct_factory_fields=directFields,
            dependency_types=depTypes.Select(t=>new{type_sha256=Hash(t.FullName),metadata_token=t.MetadataToken.ToInt32(),boundary=TypeBoundary(t,types),
                constructors=t.Methods.Where(m=>m.IsConstructor&&!m.IsStatic).Select(m=>new{token=m.MetadataToken.ToInt32(),argument_count=m.Parameters.Count,
                    instruction_count=m.HasBody?m.Body.Instructions.Count:0}).ToArray(),
                unity_lifecycle_declared=t.Methods.Count(m=>new[]{"Awake","OnEnable","OnValidate","Start"}.Contains(m.Name))}).ToArray(),
            original_factory_executed=false,original_scene_loaded=false,water_rendering_verified=false,android_device=false,production=false,XAPK=false
        };
        string json=JsonSerializer.Serialize(result);Need(json.Length<60000,"receipt_bound");File.WriteAllText(output,json+"\n");Console.WriteLine("GT_FFT_FACTORY_DEPENDENCIES "+json);return 0;
    }
}
