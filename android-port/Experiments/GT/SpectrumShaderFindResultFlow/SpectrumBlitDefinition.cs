// Exact original Unity API definition join. No runtime dispatch or engine
// implementation is inferred from public parameter metadata.
using Mono.Cecil;

internal static class SpectrumBlitDefinition
{
    internal sealed record Result(string Category,string Shape);
    private static bool InAssembly(TypeReference t,AssemblyDefinition asm) =>
        t.Scope is AssemblyNameReference a ? a.FullName==asm.Name.FullName :
        t.Scope is ModuleDefinition m && m.Assembly==asm;
    private static bool SameType(TypeReference use,TypeReference def,AssemblyDefinition asm) {
        if(use.FullName!=def.FullName||use.MetadataType!=def.MetadataType)return false;
        if(use.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal))
            return InAssembly(use,asm)&&InAssembly(def,asm);
        return use.MetadataType is MetadataType.Void or MetadataType.Int32 or MetadataType.Boolean
            or MetadataType.Single or MetadataType.Double or MetadataType.UInt32;
    }
    internal static Result Match(MethodReference call,AssemblyDefinition core,int?[] values) {
        if(core.Name.Name!="UnityEngine.CoreModule"||call.DeclaringType.FullName!="UnityEngine.Graphics"||
           call.Name!="Blit"||!InAssembly(call.DeclaringType,core)||call.HasThis||call.HasGenericParameters||
           call.ReturnType.FullName!="System.Void"||call.Parameters.Count!=values.Length)
            return new("definition_unresolved","unresolved");
        var graphics=core.MainModule.GetType("UnityEngine.Graphics");
        if(graphics==null)return new("definition_unresolved","unresolved");
        var matches=graphics.Methods.Where(d=>d.Name=="Blit"&&d.IsPublic&&d.IsStatic&&!d.HasGenericParameters&&
            SameType(call.ReturnType,d.ReturnType,core)&&d.Parameters.Count==values.Length&&
            d.Parameters.Select((p,i)=>SameType(call.Parameters[i].ParameterType,p.ParameterType,core)).All(x=>x)).ToArray();
        if(matches.Length!=1)
            return matches.Length==0?new("definition_unresolved","unresolved"):new("definition_ambiguous","ambiguous");
        var parameters=matches[0].Parameters;
        var named=parameters.Select((p,i)=>(p,i)).Where(x=>x.p.Name=="pass").ToArray();
        var integerCount=parameters.Count(x=>x.ParameterType.MetadataType==MetadataType.Int32);
        string arity="arity_"+parameters.Count+"_ints_"+integerCount;
        if(named.Length==0)return new("definition_no_named_pass",arity+"_no_pass");
        if(named.Length!=1||named[0].p.ParameterType.MetadataType!=MetadataType.Int32)
            return new("definition_invalid_named_pass",arity+"_invalid_pass");
        int index=named[0].i;
        string shape=arity+"_pass_index_"+index;
        int? v=values[index];
        string category=v==null?"explicit_unknown":v==-1?"explicit_all_passes":
            v>=0&&v<=6?"pass_"+v.Value.ToString(System.Globalization.CultureInfo.InvariantCulture):"explicit_out_of_range";
        return new(category,shape);
    }

    internal static void SelfTest() {
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,2,3,4)),
            "UnityEngine.CoreModule",ModuleKind.Dll);
        var cm=core.MainModule;
        TypeDefinition Def(string n) {
            var t=new TypeDefinition("UnityEngine",n,TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(t);return t;
        }
        var graphics=Def("Graphics");var texture=Def("Texture");var target=Def("RenderTexture");var material=Def("Material");
        MethodDefinition Api(string[] names,TypeReference[] types) {
            var d=new MethodDefinition("Blit",MethodAttributes.Public|MethodAttributes.Static,cm.TypeSystem.Void);
            for(int i=0;i<names.Length;i++)d.Parameters.Add(new ParameterDefinition(names[i],ParameterAttributes.None,types[i]));
            graphics.Methods.Add(d);return d;
        }
        var api=Api(new[]{"source","dest","mat","pass","destDepthSlice"},new TypeReference[]{texture,target,material,cm.TypeSystem.Int32,cm.TypeSystem.Int32});
        Api(new[]{"source","dest","mat"},new TypeReference[]{texture,target,material});
        Api(new[]{"source","dest","mat","pass"},new TypeReference[]{texture,target,material,cm.TypeSystem.Boolean});
        using var caller=ModuleDefinition.CreateModule("SpectrumDefinitionSynthetic",ModuleKind.Dll);
        var ar=new AssemblyNameReference(core.Name.Name,core.Name.Version);
        TypeReference Ref(TypeReference t)=>t.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal)?
            new TypeReference(t.Namespace,t.Name,caller,ar):t.MetadataType==MetadataType.Int32?caller.TypeSystem.Int32:caller.TypeSystem.Boolean;
        MethodReference Call(MethodDefinition d,AssemblyNameReference? scope=null) {
            var c=new MethodReference("Blit",caller.TypeSystem.Void,new TypeReference("UnityEngine","Graphics",caller,scope??ar)){HasThis=false};
            foreach(var p in d.Parameters)c.Parameters.Add(new ParameterDefinition(Ref(p.ParameterType)));return c;
        }
        void Need(bool b){if(!b)throw new InvalidOperationException("spectrum_definition_control");}
        var call=Call(api);
        int?[] v={null,null,null,2,5};
        Need(Match(call,core,v)==new Result("pass_2","arity_5_ints_2_pass_index_3"));
        v[3]=null;Need(Match(call,core,v).Category=="explicit_unknown");
        v[3]=-1;Need(Match(call,core,v).Category=="explicit_all_passes");
        v[3]=9;Need(Match(call,core,v).Category=="explicit_out_of_range");
        Need(Match(Call(graphics.Methods[1]),core,new int?[3]).Category=="definition_no_named_pass");
        Need(Match(Call(graphics.Methods[2]),core,new int?[4]).Category=="definition_invalid_named_pass");
        Need(Match(Call(api,new AssemblyNameReference(core.Name.Name,new Version(9,9,9,9))),core,v).Category=="definition_unresolved");
        Api(new[]{"source","dest","mat","destDepthSlice","pass"},new TypeReference[]{texture,target,material,cm.TypeSystem.Int32,cm.TypeSystem.Int32});
        Need(Match(call,core,v).Category=="definition_ambiguous");
        Console.WriteLine("GT_SPECTRUM_BLIT_DEFINITION_8_CONTROLS_PASS");
    }
}
