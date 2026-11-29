// Build an executable fixture from the exact nested getter dependencies.
// The original object constructors and scene lifecycle are deliberately not run.
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    static int NestedFactoryPlan(string path,string privatePath,string safePath)
    {
        Need(new FileInfo(path).Length==3211776&&FileHash(path)==AssemblySha,"assembly_pin");
        using var asm=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false});
        var all=asm.MainModule.Types.SelectMany(All).ToArray();var types=all.ToDictionary(t=>t.FullName);
        var waves=all.Single(t=>t.Name=="WavesRendererFFT");
        var dx=all.Single(t=>t.Name=="Dx11FFT");
        var factory=waves.Methods.Single(m=>Id(m)==CtorCallerId);
        Need(TypeBoundary(waves,types)=="plain_managed"&&!waves.IsAbstract&&!factory.IsStatic&&
            factory.Parameters.Count==1&&factory.Parameters[0].ParameterType.FullName=="System.Boolean"&&factory.ReturnType.FullName==dx.BaseType.FullName,"factory_shape");
        var calls=Sites(new[]{factory}).ToArray();
        var rs=calls.Single(x=>Hash(x.target.FullName)==ResolutionGetter&&x.ins.Offset==6);
        var ps=calls.Where(x=>Hash(x.target.FullName)==PrecisionGetter).ToArray();
        Need(ps.Select(x=>x.ins.Offset).SequenceEqual(new[]{67,110}),"precision_sites");
        var rg=ResolveLocal(rs.target,types);var pg=ResolveLocal(ps[0].target,types);
        Need(rg!=null&&pg!=null&&rg.DeclaringType==pg.DeclaringType&&rg.ReturnType.FullName=="System.Int32"&&pg.ReturnType.FullName=="System.Boolean","getter_shape");
        Need(DirectBody(rs.ins,rg!)&&ps.All(x=>DirectBody(x.ins,pg!)),"getter_dispatch");
        var rroot=LinearReceiver(rs.ins,waves,types);
        Need(rroot.Length==1&&ps.All(x=>LinearReceiver(x.ins,waves,types).SequenceEqual(rroot))&&rroot[0].FieldType.FullName==rg!.DeclaringType.FullName,"getter_receiver");
        var rf=SimpleGetter(rg!,types);var pf=SimpleGetter(pg!,types);
        Need(rf.Length==1&&pf.Length==1&&rf[0].DeclaringType==rg!.DeclaringType&&pf[0].DeclaringType==pg!.DeclaringType,"getter_leaf");
        var force=factory.Body.Instructions.Single(i=>i.OpCode.Code==Code.Ldfld&&i.Operand is FieldReference f&&Hash(f.FullName)==ForceField);
        var froot=LinearReceiver(force,waves,types);var ff=ResolveFieldLocal((FieldReference)force.Operand,types);
        Need(froot.Length==1&&ff!=null&&froot[0].FieldType.FullName==ff.DeclaringType.FullName&&ff.FieldType.FullName=="System.Boolean","force_receiver");
        var sf=waves.Fields.Single(f=>Hash(f.FullName)==ShaderFieldId&&f.FieldType.FullName=="UnityEngine.ComputeShader");
        Need(TypeBoundary(rroot[0].FieldType,types)=="plain_managed"&&TypeBoundary(froot[0].FieldType,types)=="plain_managed","child_boundary");
        Need(rroot[0].IsInitOnly&&froot[0].IsInitOnly&&!rf[0].IsInitOnly&&!pf[0].IsInitOnly&&!ff!.IsInitOnly,"field_mutability");
        Need(factory.MetadataToken.ToInt32()==100681542&&rroot[0].MetadataToken.ToInt32()==67124051&&rf[0].MetadataToken.ToInt32()==67124118&&
             pf[0].MetadataToken.ToInt32()==67124119&&froot[0].MetadataToken.ToInt32()==67124052&&ff!.MetadataToken.ToInt32()==67124073&&sf.MetadataToken.ToInt32()==67124064,"prior_dependency_tokens");
        Need(calls.Count(x=>x.ins.OpCode.Code==Code.Newobj&&Hash(x.target.FullName)==CtorId&&x.ins.Offset==89)==1,"original_ctor_site");
        var cfg=new{assembly_sha256=AssemblySha,factory_token=factory.MetadataToken.ToInt32(),waves_type=waves.FullName,dx_type=dx.FullName,
            shader_token=sf.MetadataToken.ToInt32(),settings_token=rroot[0].MetadataToken.ToInt32(),resolution_token=rf[0].MetadataToken.ToInt32(),
            precision_token=pf[0].MetadataToken.ToInt32(),force_owner_token=froot[0].MetadataToken.ToInt32(),force_candidate_token=ff!.MetadataToken.ToInt32(),
            resolution_getter_token=rg!.MetadataToken.ToInt32(),precision_getter_token=pg!.MetadataToken.ToInt32()};
        File.WriteAllText(privatePath,JsonSerializer.Serialize(cfg)+"\n");
        var safe=new{status="STAGED_NESTED_FACTORY_INPUTS",assembly_sha256=AssemblySha,factory_token=cfg.factory_token,
            fields=new[]{Describe(sf,types),Describe(rroot[0],types),Describe(rf[0],types),Describe(pf[0],types),Describe(froot[0],types),Describe(ff!,types)},
            getter_count=3,original_getter_bodies_exact=true,previous_dependency_tokens_matched=true,three_plain_managed_fixture_types=true,
            authored_fixture_without_original_object_constructors=true,planned_compute_cases=20,
            original_factory_executed=false,original_scene_loaded=false,water_rendering_verified=false,android_device=false,production=false,XAPK=false};
        string json=JsonSerializer.Serialize(safe);File.WriteAllText(safePath,json+"\n");Console.WriteLine("GT_FFT_NESTED_FACTORY_PLAN "+json);return 0;
    }
}
