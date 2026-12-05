// Static, count-only original game assembly direct-call candidate census.
// Exact metadata-signature candidate matching for the 11 focus sites; no execution or dataflow claim.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const int N=10;
    private static readonly HashSet<string> EngineAssemblies=new(StringComparer.Ordinal)
        {"UnityEngine","UnityEngine.CoreModule","UnityEngine.UnityEngineModule","UnityEngine.RenderingModule","UnityEngine.GIModule"};
    private static readonly HashSet<string> Types=new(StringComparer.Ordinal)
        {"UnityEngine.RenderSettings","UnityEngine.DynamicGI","UnityEngine.Light","UnityEngine.GameObject","UnityEngine.LightProbes",
         "UnityEngine.Rendering.SphericalHarmonicsL2","UnityEngine.Shader","UnityEngine.MaterialPropertyBlock"};
    private static void Need(bool value){if(!value)throw new InvalidOperationException("census_contract");}
    private static bool Bound(TypeReference t,Dictionary<string,HashSet<string>> owners)
    {
        return t is not TypeSpecification&&t.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name)&&
            owners.TryGetValue(t.FullName,out var identities)&&identities.Count==1&&identities.Contains(a.FullName);
    }
    private static int Category(MethodReference m)
    {
        var t=m.DeclaringType.FullName;var n=m.Name;
        if(t=="UnityEngine.RenderSettings")
        {
            if(n=="set_ambientProbe")return 0;
            if(n is "set_ambientMode" or "set_ambientIntensity" or "set_ambientLight" or "set_ambientSkyColor" or "set_ambientEquatorColor" or "set_ambientGroundColor")return 1;
            if(n is "set_sun" or "set_skybox" or "set_reflectionIntensity" or "set_customReflection")return 2;
        }
        if(t=="UnityEngine.DynamicGI"&&n is "UpdateEnvironment" or "SetEmissive" or "UpdateMaterials")return 3;
        if(t=="UnityEngine.Light"&&n.StartsWith("set_",StringComparison.Ordinal))return 4;
        if(t=="UnityEngine.GameObject"&&n=="AddComponent"&&m is GenericInstanceMethod g&&g.GenericArguments.Count==1&&g.GenericArguments[0].FullName=="UnityEngine.Light")return 5;
        if(t=="UnityEngine.LightProbes"&&(n=="set_bakedProbes"||n is "Tetrahedralize" or "TetrahedralizeAsync"))return 6;
        if(t=="UnityEngine.Rendering.SphericalHarmonicsL2"&&n is "set_Item" or "AddAmbientLight" or "AddDirectionalLight" or "Clear")return 7;
        if(t=="UnityEngine.Shader"&&n.StartsWith("SetGlobal",StringComparison.Ordinal))return 8;
        if(t=="UnityEngine.MaterialPropertyBlock"&&n.StartsWith("Set",StringComparison.Ordinal))return 9;
        return -1;
    }
    private static (int category,bool exact) Classify(Instruction i,Dictionary<string,HashSet<string>> owners)
    {
        if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference m)return (-1,false);
        int c=Category(m);if(c<0)return (-1,false);
        bool exact=Bound(m.DeclaringType,owners);
        if(c==5)exact=exact&&m is GenericInstanceMethod g&&Bound(g.GenericArguments[0],owners);
        return(c,exact);
    }

    // Match simple exact type identities, never names alone, forwarded types or guessed equivalence.
    private static string? TypeKey(TypeReference t)
    {
        if(t is TypeSpecification or GenericParameter || t.HasGenericParameters)return null;
        string? scope=t.Scope switch
        {
            AssemblyNameReference a=>a.FullName,
            ModuleDefinition m when m.Assembly is not null=>m.Assembly.Name.FullName,
            _=>null
        };
        return scope is null?null:JsonSerializer.Serialize(new[]{scope,t.FullName});
    }
    private static string? MethodKey(MethodReference m)
    {
        if(m is MethodSpecification || m.GenericParameters.Count!=0)return null;
        var owner=TypeKey(m.DeclaringType);var ret=TypeKey(m.ReturnType);
        if(owner is null||ret is null)return null;
        var keys=new List<string>{owner,m.Name,ret,m.HasThis?"instance":"static",m.ExplicitThis?"explicit":"implicit",((int)m.CallingConvention).ToString(System.Globalization.CultureInfo.InvariantCulture)};
        foreach(var p in m.Parameters){var k=TypeKey(p.ParameterType);if(k is null)return null;keys.Add(k);}
        return JsonSerializer.Serialize(keys);
    }
    private static bool PropertySetter(MethodDefinition m)
    {
        if(!m.IsStatic||m.HasThis||m.Parameters.Count!=1||m.ReturnType.MetadataType!=MetadataType.Void||!m.IsSetter)return false;
        var pk=TypeKey(m.Parameters[0].ParameterType);
        if(pk is null)return false;
        var props=m.DeclaringType.Properties.Where(p=>p.SetMethod==m).ToArray();
        return props.Length==1&&props[0].Parameters.Count==0&&m.Name=="set_"+props[0].Name&&TypeKey(props[0].PropertyType)==pk;
    }
    private static int ResolveFocus(MethodReference m,List<(string? key,bool property)> definitions)
    {
        var key=MethodKey(m);
        if(key is null)return 0; // unsupported signature
        var matches=definitions.Where(x=>x.key==key).ToArray();
        if(matches.Length==0)return 1;
        if(matches.Length!=1)return 2;
        return matches[0].property?4:3; // not a unique verified property / unique exact property
    }
    private static readonly string[] FocusNames={
        "set_ambientMode","set_ambientIntensity","set_ambientLight","set_ambientSkyColor","set_ambientEquatorColor","set_ambientGroundColor",
        "set_sun","set_skybox","set_reflectionIntensity","set_customReflection"};
    // Immediate previous opcode only. No claim that it pushes the actual argument.
    private static int PreviousKind(Instruction? p)
    {
        if(p is null)return 0;
        return p.OpCode.Code switch
        {
            Code.Ldnull=>1,
            Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_M1 or Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8=>2,
            Code.Ldstr=>3,
            Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloca or Code.Ldloca_S=>4,
            Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarga or Code.Ldarga_S=>5,
            Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda=>6,
            Code.Call or Code.Callvirt or Code.Newobj=>7,
            _=>8
        };
    }
    private static void FocusSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticFocus",new Version(1,0)),"SyntheticFocus",ModuleKind.Dll);
        var mod=a.MainModule;
        var t=new TypeDefinition("UnityEngine","RenderSettings",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        var d=new MethodDefinition("set_ambientIntensity",MethodAttributes.Public|MethodAttributes.Static|MethodAttributes.SpecialName,mod.TypeSystem.Void);
        d.HasThis=false;d.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));t.Methods.Add(d);
        d.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var prop=new PropertyDefinition("ambientIntensity",PropertyAttributes.None,mod.TypeSystem.Single){SetMethod=d};t.Properties.Add(prop);d.SemanticsAttributes=MethodSemanticsAttributes.Setter;
        using var image=new MemoryStream();a.Write(image);image.Position=0;
        using var persisted=AssemblyDefinition.ReadAssembly(image,new ReaderParameters{InMemory=true});
        var persistedType=persisted.MainModule.GetType("UnityEngine.RenderSettings");
        var persistedMethod=persistedType.Methods.Single(m=>m.Name==d.Name);
        var tr=new TypeReference(t.Namespace,t.Name,mod,AssemblyNameReference.Parse(persisted.Name.FullName));
        MethodReference Ref(TypeReference arg,TypeReference ret,bool instance=false)
        {var m=new MethodReference(d.Name,ret,tr){HasThis=instance};m.Parameters.Add(new ParameterDefinition(arg));return m;}
        var good=Ref(mod.TypeSystem.Single,mod.TypeSystem.Void);
        var defs=new List<(string? key,bool property)>{(MethodKey(persistedMethod),PropertySetter(persistedMethod))};
        int control=0;
        void Check(bool pass){control++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_FOCUS_SELFTEST_FAILED="+control);throw new InvalidOperationException("focus_selftest");}}
        Check(defs[0].key is not null);
        Check(defs[0].property);
        Check(ResolveFocus(good,defs)==4);
        Check(ResolveFocus(Ref(mod.TypeSystem.Int32,mod.TypeSystem.Void),defs)==1);
        Check(ResolveFocus(Ref(mod.TypeSystem.Single,mod.TypeSystem.Int32),defs)==1);
        Check(ResolveFocus(Ref(mod.TypeSystem.Single,mod.TypeSystem.Void,true),defs)==1);
        Check(ResolveFocus(Ref(new ByReferenceType(mod.TypeSystem.Single),mod.TypeSystem.Void),defs)==0);
        var wrong=Ref(mod.TypeSystem.Single,mod.TypeSystem.Void);
        wrong.DeclaringType=new TypeReference(t.Namespace,t.Name,mod,new AssemblyNameReference(a.Name.Name,new Version(2,0)));
        Check(ResolveFocus(wrong,defs)==1);
        Check(ResolveFocus(good,new(){defs[0],defs[0]})==2);
        Check(ResolveFocus(good,new(){(defs[0].key,false)})==3);
        Check(PreviousKind(null)==0&&PreviousKind(Instruction.Create(OpCodes.Ldnull))==1);
        Check(PreviousKind(Instruction.Create(OpCodes.Ldc_R4,1f))==2&&PreviousKind(Instruction.Create(OpCodes.Ldstr,"synthetic"))==3);
        Check(PreviousKind(Instruction.Create(OpCodes.Ldloc_0))==4&&PreviousKind(Instruction.Create(OpCodes.Ldarg_0))==5);
        var field=new FieldReference("synthetic",mod.TypeSystem.Single,tr);
        Check(PreviousKind(Instruction.Create(OpCodes.Ldsfld,field))==6&&PreviousKind(Instruction.Create(OpCodes.Call,good))==7&&PreviousKind(Instruction.Create(OpCodes.Nop))==8);
        Console.WriteLine("GT_MANAGED_LIGHT_FOCUS_SELFTEST_PASS="+control);
    }

    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var engine=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>{engine.FullName});
        TypeReference T(string full,AssemblyNameReference scope)
        {int i=full.LastIndexOf('.');return new TypeReference(full[..i],full[(i+1)..],m,scope);}
        MethodReference M(string t,string n,AssemblyNameReference? scope=null)=>new MethodReference(n,m.TypeSystem.Void,T(t,scope??engine));
        var rows=new (string type,string name,int index)[]{
            ("UnityEngine.RenderSettings","set_ambientProbe",0),("UnityEngine.RenderSettings","set_ambientSkyColor",1),
            ("UnityEngine.RenderSettings","set_sun",2),("UnityEngine.DynamicGI","UpdateEnvironment",3),
            ("UnityEngine.Light","set_color",4),("UnityEngine.LightProbes","Tetrahedralize",6),
            ("UnityEngine.Rendering.SphericalHarmonicsL2","AddDirectionalLight",7),
            ("UnityEngine.Shader","SetGlobalVector",8),("UnityEngine.MaterialPropertyBlock","SetVector",9)};
        foreach(var r in rows)Need(Classify(Instruction.Create(OpCodes.Call,M(r.type,r.name)),owners)==(r.index,true));
        var add=M("UnityEngine.GameObject","AddComponent");add.GenericParameters.Add(new GenericParameter("T",add));
        var gi=new GenericInstanceMethod(add);gi.GenericArguments.Add(T("UnityEngine.Light",engine));
        Need(Classify(Instruction.Create(OpCodes.Callvirt,gi),owners)==(5,true));
        var wrong=new AssemblyNameReference("UnityEngine.CoreModule",new Version(2,0));
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.RenderSettings","set_ambientProbe",wrong)),owners)==(0,false));
        gi.GenericArguments[0]=T("UnityEngine.Light",wrong);
        Need(Classify(Instruction.Create(OpCodes.Callvirt,gi),owners)==(5,false));
        Need(Classify(Instruction.Create(OpCodes.Ldftn,M("UnityEngine.RenderSettings","set_ambientProbe")),owners)==(-1,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.RenderSettings","get_ambientProbe")),owners)==(-1,false));
        owners["UnityEngine.Shader"].Add(wrong.FullName);
        Need(Classify(Instruction.Create(OpCodes.Call,M("UnityEngine.Shader","SetGlobalVector")),owners)==(8,false));
        Need(Classify(Instruction.Create(OpCodes.Call,M("Other.Light","set_color")),owners)==(-1,false));
        Console.WriteLine("GT_MANAGED_LIGHT_PROVIDER_SELFTEST_PASS=16");
    }
    private static object Census(string root)
    {
        var paths=Directory.GetFiles(root,"*.dll",SearchOption.TopDirectoryOnly);
        Need(paths.Length==151);
        var owners=Types.ToDictionary(t=>t,t=>new HashSet<string>());
        int providers=0;
        var definitions=new List<(string? key,bool property)>();
        foreach(var path in paths.OrderBy(x=>x,StringComparer.Ordinal))
        {
            using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});
            Need(a.Modules.Count==1);providers++;
            if(!EngineAssemblies.Contains(a.Name.Name))continue;
            foreach(var t in a.MainModule.GetTypes())
                if(owners.TryGetValue(t.FullName,out var identities))
                {
                    Need(identities.Add(a.Name.FullName));
                    if(t.FullName=="UnityEngine.RenderSettings")
                        foreach(var m in t.Methods.Where(m=>FocusNames.Contains(m.Name,StringComparer.Ordinal)))
                            definitions.Add((MethodKey(m),PropertySetter(m)));
                }
        }
        using var game=AssemblyDefinition.ReadAssembly(Path.Combine(root,"Assembly-CSharp.dll"),new ReaderParameters{ReadSymbols=false,InMemory=true});
        Need(game.Name.Name=="Assembly-CSharp"&&game.Modules.Count==1);
        int methods=0,bodies=0;long instructions=0;
        var exact=new int[N];var unresolved=new int[N];var containing=new int[N];
        var focusNames=new int[10];var focusResolution=new[]{new int[5],new int[5]};var previous=new[]{new int[9],new int[9]};
        foreach(var t in game.MainModule.GetTypes())
            foreach(var method in t.Methods)
            {
                Need(++methods<=200000);
                if(!method.HasBody)continue;
                bodies++;var seen=new HashSet<int>();
                foreach(var i in method.Body.Instructions)
                {
                    Need(++instructions<=10000000);
                    var (category,bound)=Classify(i,owners);
                    if(category<0)continue;
                    if(bound)
                    {
                        exact[category]++;seen.Add(category);
                        if(category is 1 or 2)
                        {
                            Need(i.Operand is MethodReference);
                            var mr=(MethodReference)i.Operand;
                            int index=Array.IndexOf(FocusNames,mr.Name);Need(index>=0);
                            focusNames[index]++;focusResolution[category-1][ResolveFocus(mr,definitions)]++;
                            previous[category-1][PreviousKind(i.Previous)]++;
                        }
                    }else unresolved[category]++;
                }
                foreach(var c in seen)containing[c]++;
            }
        return new {status="OBSERVED_STATIC_MANAGED_LIGHT_FOCUS_SIGNATURE_CANDIDATES",providers_read=providers,game_assemblies_scanned=1,
            target_type_definition_counts=Types.OrderBy(x=>x,StringComparer.Ordinal).Select(t=>owners[t].Count).ToArray(),
            methods,bodies,instructions,exact_declaring_type_call_sites=exact,unresolved_declaring_type_call_sites=unresolved,
            methods_with_exact_declaring_type_call_sites=containing,focus_name_counts=focusNames,focus_signature_partition=focusResolution,focus_previous_opcode_partition=previous,method_signature_resolution_verified=false,
            runtime_reachability_verified=false,scene_association_verified=false,actual_sh_values_verified=false,
            production=false,device=false,XAPK=false};
    }
    public static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();FocusSelftest();return 0;}
            Need(args.Length==2);var report=Census(args[0]);File.WriteAllText(args[1],JsonSerializer.Serialize(report));return 0;
        }
        catch{Console.Error.WriteLine("GT_MANAGED_LIGHT_PROVIDER_INCONCLUSIVE");return 2;}
    }
}
