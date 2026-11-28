// Exact metadata preflight for a deliberately isolated original factory call.
// No guess of object graph, no original Unity scene instantiated.
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    const string ShaderFieldId="8f6e7aad9c05b1fee141517d70d84ed342ffea6c27e115e0d0c1e40c888fe943";
    static int FactoryPlan(string path,string privatePath,string safePath)
    {
        Need(new FileInfo(path).Length==3211776&&FileHash(path)==AssemblySha,"assembly_pin");
        using var asm=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false});
        var all=asm.MainModule.Types.SelectMany(All).ToArray();
        var types=all.ToDictionary(t=>t.FullName);
        var waves=all.Single(t=>t.Name=="WavesRendererFFT");
        var factory=waves.Methods.Single(m=>Id(m)==CtorCallerId);
        var originalCtor=factory.Body.Instructions.Single(i=>i.OpCode.Code==Code.Newobj&&i.Operand is MethodReference mr&&Hash(mr.FullName)==CtorId);
        var allFieldRefs=factory.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ldfld&&i.Operand is FieldReference)
            .Select(i=>(FieldReference)i.Operand).GroupBy(f=>f.FullName).Select(g=>g.First()).ToArray();
        var fields=allFieldRefs.Select(f=>types.TryGetValue(f.DeclaringType.FullName,out var owner)?
            owner.Fields.SingleOrDefault(x=>FieldRef(f,x)):null).Where(f=>f!=null).Cast<FieldDefinition>().ToArray();
        var shader=fields.Where(f=>Hash(f.FullName)==ShaderFieldId&&f.FieldType.FullName=="UnityEngine.ComputeShader"&&InScope(f,waves,types)).ToArray();
        var ints=fields.Where(f=>f.FieldType.FullName=="System.Int32"&&InScope(f,waves,types)).ToArray();
        var bools=fields.Where(f=>f.FieldType.FullName=="System.Boolean"&&InScope(f,waves,types)).ToArray();
        bool plain=true;var p=waves;
        for(int k=0;k<12;k++){
            if(p.BaseType==null||p.BaseType.FullName=="System.Object")break;
            if(!types.TryGetValue(p.BaseType.FullName,out var b)){plain=false;break;}
            p=b;if(k==11)plain=false;
        }
        bool shape=plain&&!factory.IsStatic&&!factory.HasGenericParameters&&factory.Parameters.Count==1&&factory.Parameters[0].ParameterType.FullName=="System.Boolean"
            &&factory.ReturnType.Name=="GpuFFT"&&shader.Length==1&&ints.Length==1&&bools.Length<=1;
        var report=new{
            status=shape?"STAGED_DIRECT_FACTORY_INPUTS":"INCONCLUSIVE_FACTORY_INPUT_SHAPE",
            assembly_sha256=AssemblySha,factory_sha256=CtorCallerId,factory_token=factory.MetadataToken.ToInt32(),
            plain_managed_type=plain,original_constructor_il_offset=originalCtor.Offset,
            shader_field_candidates=shader.Length,resolution_field_candidates=ints.Length,boolean_field_candidates=bools.Length,
            direct_fields=allFieldRefs.Select(f=>new{field_sha256=Hash(f.FullName),owner_sha256=Hash(f.DeclaringType.FullName),
                type_kind=f.FieldType.FullName=="System.Int32"?"int":f.FieldType.FullName=="System.Boolean"?"bool":
                    f.FieldType.FullName=="UnityEngine.ComputeShader"?"compute_shader":"other",
                same_this_type_candidate=InScope(f,waves,types)}).ToArray(),
            calls=Sites(new[]{factory}).Select(x=>new{il_offset=x.ins.Offset,target_sha256=Hash(x.target.FullName),owner_sha256=Hash(x.target.DeclaringType.FullName),
                return_kind=x.target.ReturnType.FullName=="System.Int32"?"int":x.target.ReturnType.FullName=="System.Boolean"?"bool":"other",
                unity_system_info=x.target.DeclaringType.FullName=="UnityEngine.SystemInfo",opcode=x.ins.OpCode.Code.ToString()}).ToArray(),
            original_factory_executed=false,original_scene_loaded=false,water_rendering_verified=false,android_device=false,production=false,XAPK=false
        };
        string safe=JsonSerializer.Serialize(report);File.WriteAllText(safePath,safe+"\n");Console.WriteLine("GT_FFT_FACTORY_PLAN "+safe);
        if(!shape)return 2;
        var dx=all.Single(t=>t.Name=="Dx11FFT");
        var config=new{factory_token=factory.MetadataToken.ToInt32(),waves_type=waves.FullName,dx_type=dx.FullName,
            shader_token=shader[0].MetadataToken.ToInt32(),resolution_token=ints[0].MetadataToken.ToInt32(),
            force_candidate_token=bools.Length==1?bools[0].MetadataToken.ToInt32():0,assembly_sha256=AssemblySha};
        File.WriteAllText(privatePath,JsonSerializer.Serialize(config)+"\n");return 0;
    }
}
