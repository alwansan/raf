// Structural original managed caller provenance, not runtime execution.
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    const string AssemblySha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    const string ComponentHash="cb4d4c048bb81a9c6260539769f50e73b91b44ae5d6ccc048038d342154ed687";
    const string FieldHash="44d311661c7a78efd13c90f0a556b21b538c0b223554eb1332cc29958c765f8b";
    const string AssetHash="60c1b5ee2352bd6e303aa5fc68c88f61031cf21234f524d54ec02334a8e142d1";
    const string DispatchHash="1e992daf939c618a35e2d9a90d8071ac6fc88dddbe74dec13ca94d5bb9b9144c";
    static string Hash(string s)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s))).ToLowerInvariant();
    static string FileHash(string s){using var f=File.OpenRead(s);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    static void Need(bool ok,string why){if(!ok)throw new InvalidDataException(why);}
    static bool Call(Instruction i)=>i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj;
    static bool Read(Instruction i)=>i.OpCode.Code is Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda;
    static bool SameSig(MethodReference a,MethodReference b)=>a.Name==b.Name&&a.ReturnType.FullName==b.ReturnType.FullName&&
        a.HasThis==b.HasThis&&a.GenericParameters.Count==b.GenericParameters.Count&&
        a.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(b.Parameters.Select(p=>p.ParameterType.FullName));
    static bool ExactRef(MethodReference a,MethodReference b)=>a.DeclaringType.GetElementType().FullName==b.DeclaringType.GetElementType().FullName&&SameSig(a,b);
    static bool FieldRef(FieldReference a,FieldDefinition b)=>a.DeclaringType.GetElementType().FullName==b.DeclaringType.FullName&&a.Name==b.Name&&a.FieldType.FullName==b.FieldType.FullName;
    static IEnumerable<TypeDefinition> All(TypeDefinition t){yield return t;foreach(var child in t.NestedTypes)foreach(var x in All(child))yield return x;}
    static MethodDefinition? ResolveLocal(MethodReference m,Dictionary<string,TypeDefinition> types)
    {
        if(!types.TryGetValue(m.DeclaringType.GetElementType().FullName,out var t))return null;
        // Exact signature/type join, no arbitrary external assembly resolution.
        var found=t.Methods.Where(x=>ExactRef(m,x)).ToArray();
        return found.Length==1?found[0]:null;
    }
    static string Id(MethodDefinition m)=>Hash(m.FullName);
    static object Site(MethodDefinition owner,Instruction ins,MethodReference target,string kind)=>new{
        caller_sha256=Id(owner),caller_type_sha256=Hash(owner.DeclaringType.FullName),
        target_sha256=Hash(target.FullName),target_owner_sha256=Hash(target.DeclaringType.FullName),
        il_offset=ins.Offset,opcode=ins.OpCode.Code.ToString(),kind};
    static IEnumerable<(MethodDefinition owner,Instruction ins,MethodReference target)> Sites(IEnumerable<MethodDefinition> methods)
    {
        foreach(var m in methods.Where(x=>x.HasBody))
        foreach(var i in m.Body.Instructions)
            if(Call(i)&&i.Operand is MethodReference target)yield return (m,i,target);
    }
    static bool Reaches(MethodDefinition from,HashSet<MethodDefinition> targets,Dictionary<string,TypeDefinition> types,
                        out string[] path)
    {
        var queue=new Queue<(MethodDefinition m,List<MethodDefinition> chain)>();
        var seen=new HashSet<MethodDefinition>{from};queue.Enqueue((from,new(){from}));
        while(queue.Count>0)
        {
            var (m,chain)=queue.Dequeue();
            if(targets.Contains(m)){path=chain.Select(Id).ToArray();return true;}
            if(chain.Count>=7||!m.HasBody)continue;
            foreach(var i in m.Body.Instructions)
            {
                if(!Call(i)||i.Operand is not MethodReference mr)continue;
                var next=ResolveLocal(mr,types);
                if(next is null||seen.Count>=1500||!seen.Add(next))continue;
                var copy=new List<MethodDefinition>(chain){next};queue.Enqueue((next,copy));
            }
        }
        path=Array.Empty<string>();return false;
    }
    static MethodDefinition[] BaseCandidates(MethodDefinition dispatch,Dictionary<string,TypeDefinition> types)
    {
        var result=new List<MethodDefinition>();
        if(!dispatch.IsVirtual||dispatch.IsNewSlot)return result.ToArray();
        var t=dispatch.DeclaringType;
        for(int i=0;i<8&&t.BaseType!=null;i++)
        {
            if(!types.TryGetValue(t.BaseType.GetElementType().FullName,out var parent))break;
            var matches=parent.Methods.Where(m=>m.IsVirtual&&SameSig(m,dispatch)).ToArray();
            Need(matches.Length<=1,"base_signature_ambiguous");
            if(matches.Length==1){result.Add(matches[0]);if(matches[0].IsNewSlot)break;}
            t=parent;
        }
        return result.ToArray();
    }
    static int SelfTest()
    {
        using var mod=ModuleDefinition.CreateModule("GTSynthetic",ModuleKind.Dll);
        TypeDefinition Make(string name,TypeReference parent){
            var t=new TypeDefinition("GT",name,Mono.Cecil.TypeAttributes.Public,parent);mod.Types.Add(t);return t;
        }
        MethodDefinition Meth(TypeDefinition t,string name,Mono.Cecil.MethodAttributes attrs=Mono.Cecil.MethodAttributes.Public){
            var m=new MethodDefinition(name,attrs,mod.TypeSystem.Void);t.Methods.Add(m);m.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));return m;
        }
        var b=Make("Base",mod.TypeSystem.Object);
        var d=Make("Derived",b);var wrong=Make("Wrong",mod.TypeSystem.Object);
        var bm=Meth(b,"Run",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Virtual|Mono.Cecil.MethodAttributes.NewSlot);
        var dm=Meth(d,"Run",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Virtual);
        var wm=Meth(wrong,"Run");
        var cm=Meth(wrong,"Caller");
        cm.Body.Instructions.Insert(0,Instruction.Create(OpCodes.Call,dm));
        var types=mod.Types.ToDictionary(x=>x.FullName);
        Need(BaseCandidates(dm,types).SequenceEqual(new[]{bm}),"selftest_base");
        Need(!ExactRef(wm,dm)&&ExactRef(dm,dm),"selftest_owner");
        Need(Reaches(cm,new(){dm},types,out var chain)&&chain.Length==2,"selftest_path");
        Need(!Reaches(cm,new(){bm},types,out _),"selftest_no_virtual_invention");
        Need(Sites(new[]{cm}).Count()==1,"selftest_call_count");
        Console.WriteLine("GT_FFT_CALLER_SELFTEST 5/5");return 0;
    }
    static int Scan(string path,string output,string run)
    {
        Need(new FileInfo(path).Length==3211776&&FileHash(path)==AssemblySha,"assembly_pin");
        using var asm=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false});
        var all=asm.MainModule.Types.SelectMany(All).ToArray();
        Need(all.Length>0&&all.Length<10000,"type_population");
        var types=all.ToDictionary(x=>x.FullName);
        var component=all.Single(t=>Hash(t.Namespace+"."+t.Name)==ComponentHash);
        var field=component.Fields.Single(f=>Hash(f.Name)==FieldHash&&f.FieldType.FullName=="UnityEngine.ComputeShader[]");
        var waves=all.Single(t=>t.Name=="WavesRendererFFT");
        var dx=all.Single(t=>t.Name=="Dx11FFT");
        var gpu=all.Single(t=>t.Name=="GpuFFT");
        Need(dx.BaseType.FullName==gpu.FullName,"fft_base_type");
        var ctor=dx.Methods.Single(m=>m.IsConstructor&&!m.IsStatic&&
            m.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(new[]{"UnityEngine.ComputeShader","System.Int32","System.Boolean","System.Boolean"}));
        var dispatch=dx.Methods.Single(m=>m.HasBody&&Hash(m.Name)==DispatchHash&&
            m.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(new[]{"UnityEngine.Texture","UnityEngine.RenderTexture"}));
        var nativeCalls=Sites(new[]{dispatch}).Where(x=>x.target.DeclaringType.FullName=="UnityEngine.ComputeShader").ToArray();
        var nativeSequence=nativeCalls.Where(x=>x.target.Name is "SetTexture" or "Dispatch").Select(x=>x.target.Name).ToArray();
        Need(nativeSequence.SequenceEqual(new[]{"SetTexture","SetTexture","SetTexture","Dispatch","SetTexture","SetTexture","SetTexture","Dispatch"}),"dispatch_sequence");
        var fieldMethods=component.Methods.Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>Read(i)&&i.Operand is FieldReference f&&FieldRef(f,field))).ToArray();
        var assetMethods=All(waves).SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&Hash(s)==AssetHash)).ToArray();
        var waveMethods=All(waves).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        var waveSites=Sites(waveMethods).ToArray();
        var ctors=waveSites.Where(x=>x.ins.OpCode.Code==Code.Newobj&&ExactRef(x.target,ctor)).ToArray();
        var bases=BaseCandidates(dispatch,types);
        var exact=waveSites.Where(x=>ExactRef(x.target,dispatch)).ToArray();
        var virtuals=waveSites.Where(x=>x.ins.OpCode.Code==Code.Callvirt&&bases.Any(b=>ExactRef(x.target,b))).ToArray();
        var targets=new HashSet<MethodDefinition>(fieldMethods);
        var assetPaths=new List<string[]>();var ctorPaths=new List<string[]>();
        foreach(var m in assetMethods)
        {
            if(Reaches(m,targets,types,out var p))assetPaths.Add(p);
            if(Reaches(m,new HashSet<MethodDefinition>(ctors.Select(x=>x.owner)),types,out var q))ctorPaths.Add(q);
        }
        var lookupCalls=waveSites.Where(x=>assetMethods.Contains(x.owner)&&
            x.target.ReturnType.FullName=="UnityEngine.ComputeShader").Select(x=>Site(x.owner,x.ins,x.target,"compute_return")).ToArray();
        var result=new{
            status=fieldMethods.Length>0&&assetMethods.Length>0&&ctors.Length>0&&(exact.Length+virtuals.Length)>0
                ?"OBSERVED_ORIGINAL_FFT_CALLER_IL":"INCONCLUSIVE",
            run_id=run,assembly_sha256=AssemblySha,component_type_identity_sha256=ComponentHash,
            serialized_array_field_sha256=FieldHash,original_component_array_field_type_matched=true,
            field_read_methods=fieldMethods.Select(m=>new{method_sha256=Id(m),returns_compute_shader=m.ReturnType.FullName=="UnityEngine.ComputeShader",
                array_element_loads=m.Body.Instructions.Count(i=>i.OpCode.Code==Code.Ldelem_Ref||i.OpCode.Code==Code.Ldelem_Any)}).ToArray(),
            asset_literal_methods=assetMethods.Select(Id).ToArray(),asset_literal_compute_return_calls=lookupCalls,
            component_field_reachability_paths=assetPaths,constructor_caller_reachability_paths=ctorPaths,
            exact_constructor_sites=ctors.Select(x=>Site(x.owner,x.ins,x.target,"newobj_exact")).ToArray(),
            exact_dispatch_sites=exact.Select(x=>Site(x.owner,x.ins,x.target,"direct_token_exact")).ToArray(),
            declared_base_dispatch_sites=virtuals.Select(x=>Site(x.owner,x.ins,x.target,"virtual_base_candidate")).ToArray(),
            base_dispatch_signature_candidates=bases.Select(Id).ToArray(),dispatch_method_sha256=Id(dispatch),
            compute_settexture_sites=nativeSequence.Count(x=>x=="SetTexture"),compute_dispatch_sites=nativeSequence.Count(x=>x=="Dispatch"),
            structural_component_to_caller_path_observed=assetPaths.Count>0,
            original_scene_loaded=false,receiver_runtime_type_verified=false,asset_argument_dataflow_verified=false,
            original_water_caller_executed=false,original_managed_half_dispatch_verified=false,
            all_four_format_runtime_selection_verified=false,water_rendering_verified=false,android_device=false,production=false,XAPK=false
        };
        string json=JsonSerializer.Serialize(result);Need(json.Length<120000,"receipt_extent");
        Need(!File.Exists(output),"output_exists");File.WriteAllText(output,json+"\n");
        Console.WriteLine("GT_FFT_CALLER_IL "+json);
        return result.status=="OBSERVED_ORIGINAL_FFT_CALLER_IL"?0:2;
    }
    static int Main(string[] args)
    {
        try{
            if(args.Length==1&&args[0]=="--self-test")return SelfTest();
            if(args.Length==1&&args[0]=="--flow-self-test")return FlowSelfTest();
            if(args.Length==4&&args[0]=="--flow")return FlowScan(args[1],args[2],args[3]);
            if(args.Length==4&&args[0]=="--factory-plan")return FactoryPlan(args[1],args[2],args[3]);
            if(args.Length==4&&args[0]=="--nested-factory-plan")return NestedFactoryPlan(args[1],args[2],args[3]);
            if(args.Length==1&&args[0]=="--dependency-self-test")return DependencySelfTest();
            if(args.Length==3&&args[0]=="--factory-dependencies")return FactoryDependencies(args[1],args[2]);
            if(args.Length==3)return Scan(args[0],args[1],args[2]);
            return 2;
        }catch(Exception ex){
            string reason=ex is InvalidDataException&&System.Text.RegularExpressions.Regex.IsMatch(ex.Message,@"^[a-z_]+$")?ex.Message:"";
            Console.WriteLine("GT_FFT_CALLER_IL_FAILURE "+JsonSerializer.Serialize(new{type=ex.GetType().Name,reason}));
            return 2;
        }
    }
}
